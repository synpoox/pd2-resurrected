"""install.ps1 finds slots and backups through the testing config, not a path pattern (#2523). Synthetic temp dirs only."""
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import install_target as it  # noqa: E402
from pd2_table import toolkit  # noqa: E402

KIT = str(toolkit(TOOLS.parent))
DAY = datetime.date(2026, 11, 30)


class Slots(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.source = self.game(self.tmp / "source")
        self.slot2 = self.game(self.tmp / "anywhere" / "two")
        self.config = self.tmp / "cfg" / "testing.toml"
        self.write_config()

    def game(self, d):
        d.mkdir(parents=True)
        (d / "D2R.exe").write_bytes(b"")
        return d

    def write_config(self, extra=""):
        self.config.parent.mkdir(exist_ok=True)
        self.config.write_text(
            f'[game]\ninstall_dir = "{self.source.as_posix()}"\nslots_dir = "{(self.tmp / "slots").as_posix()}"\n'
            f'slot_dirs = {{ "2" = "{self.slot2.as_posix()}" }}\nslot_count = 3\n'
            f'[mod]\nfolder = "PD2Resurrected"\n[saves]\nroot = "{(self.tmp / "saves").as_posix()}"\n{extra}'
            f'[runs]\ndir = "{(self.tmp / "runs").as_posix()}"\n', encoding="utf-8")

    def lock(self, n, owner):
        d = self.tmp / "runs" / f"game.lock.{n}"
        d.mkdir(parents=True)
        (d / "owner.txt").write_text(owner, encoding="utf-8")

    def resolve(self, game, run=None, **kw):
        env = {"MODKIT_TESTING_CONFIG": str(self.config)}
        if run:
            env["MODKIT_RUN"] = run
        return it.resolve(str(game), KIT, env=env, cwd=str(self.tmp), today=DAY, **kw)


class Gate(Slots):
    def test_arbitrary_path_slot_needs_its_lock(self):
        with self.assertRaisesRegex(it.Refused, "not locked"):
            self.resolve(self.slot2, run="lane")
        self.lock(2, "other")
        with self.assertRaisesRegex(it.Refused, "not locked"):
            self.resolve(self.slot2, run="lane")
        shutil.rmtree(self.tmp / "runs")
        self.lock(2, "lane")
        slot, backup = self.resolve(self.slot2, run="lane")
        self.assertEqual(slot, 2)
        # owner layout kept: <config folder>/backups/stray-plugins-<date>/<slot folder name>
        self.assertEqual(Path(backup), self.config.parent / "backups" / "stray-plugins-2026-11-30" / "two")

    def test_manual_development_install(self):
        dev = self.game(self.tmp / "dev")
        self.assertEqual(self.resolve(dev)[0], None)
        self.assertEqual(it.resolve(str(dev), KIT, env={}, cwd=str(self.tmp), today=DAY)[0], None)  # no config at all

    def test_source_game_is_refused(self):
        for game in (self.source, self.source / "mods"):
            with self.assertRaisesRegex(it.Refused, "source game"):
                self.resolve(game, run="lane")

    def test_slot_of_another_config_is_refused(self):
        other = self.game(self.tmp / "Slot7")
        (other / "D2RLoader-s7.exe").write_bytes(b"")
        with self.assertRaisesRegex(it.Refused, "no testing config names it"):
            self.resolve(other, run="lane")

    def test_config_without_install_dir_is_refused(self):
        self.config.write_text('[game]\nslots_dir = "x"\n', encoding="utf-8")
        with self.assertRaisesRegex(it.Refused, "install_dir"):
            self.resolve(self.tmp, run="lane")

    def test_shared_save_folder_config_is_refused(self):  # toolkit #367: one slot's run must not touch another's saves
        self.write_config('slot_name = "same"\nslot1_name = "same"\n')
        with self.assertRaisesRegex(it.Refused, "does not load"):
            self.resolve(self.slot2, run="lane")

    def test_backup_inside_the_game_is_refused(self):
        self.lock(2, "lane")
        with self.assertRaisesRegex(it.Refused, "inside"):
            self.resolve(self.slot2, run="lane", backup_dir=str(self.slot2 / "bak"))
        slot, backup = self.resolve(self.slot2, run="lane", backup_dir=str(self.tmp / "bak"))
        self.assertTrue(backup.startswith(str(self.tmp / "bak")))

    @unittest.skipUnless(os.name == "nt", "junctions are Windows")
    def test_slot_through_a_junction(self):  # the owner's slots are junctions to another drive
        link = self.tmp / "link-two"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(self.slot2)], check=True, capture_output=True)
        self.addCleanup(os.rmdir, link)  # the junction only, never its target
        self.lock(2, "lane")
        self.assertEqual(self.resolve(link, run="lane")[0], 2)
        src_link = self.tmp / "link-source"
        subprocess.run(["cmd", "/c", "mklink", "/J", str(src_link), str(self.source)], check=True, capture_output=True)
        self.addCleanup(os.rmdir, src_link)
        with self.assertRaisesRegex(it.Refused, "source game"):
            self.resolve(src_link, run="lane")


@unittest.skipUnless(shutil.which("powershell"), "install.ps1 needs Windows PowerShell")
class DryRun(Slots):
    """install.ps1 -DryRun lists what it would copy and move and leaves every file where it was."""

    def run_install(self, game, run=None):
        env = dict(os.environ, MODKIT_TESTING_CONFIG=str(self.config), MODKIT_RUN=run or "")
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS / "install.ps1"),
                               "-Game", str(game), "-Toolkit", KIT, "-DryRun"], env=env, capture_output=True, text=True)

    def strays(self, game):
        g = game / "d2rloader" / "plugins"
        g.mkdir(parents=True)
        for n in ("core-rules.dll", "pyre-lootfilter.dll", "third-party.dll", "test-harness.dll"):
            (g / n).write_bytes(b"x")
        return sorted(p.name for p in g.iterdir())

    def test_manual_install_keeps_unrelated_plugins(self):
        dev = self.game(self.tmp / "dev")
        before = self.strays(dev)
        r = self.run_install(dev)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("manual development install", r.stdout)
        self.assertIn("core-rules.dll ->", r.stdout.split("would move", 1)[1])
        self.assertIn("pyre-lootfilter.dll ->", r.stdout)  # a pre-#1180 game-wide companion would load twice
        self.assertNotIn("third-party.dll ->", r.stdout)
        self.assertIn("dry run: nothing written", r.stdout)
        self.assertEqual(sorted(p.name for p in (dev / "d2rloader" / "plugins").iterdir()), before)
        self.assertFalse((dev / "mods").exists())

    def test_slot_moves_strays_and_writes_nothing(self):
        before = self.strays(self.slot2)
        self.lock(2, "lane")
        r = self.run_install(self.slot2, run="lane")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("third-party.dll ->", r.stdout)
        self.assertNotIn("test-harness.dll ->", r.stdout)
        self.assertEqual(sorted(p.name for p in (self.slot2 / "d2rloader" / "plugins").iterdir()), before)
        self.assertFalse((self.config.parent / "backups").exists())

    def test_unlocked_slot_refused(self):
        r = self.run_install(self.slot2, run="lane")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("nothing written", r.stdout + r.stderr)
        self.assertFalse((self.slot2 / "mods").exists())


if __name__ == "__main__":
    unittest.main()

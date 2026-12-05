"""install.ps1 installs our plugins mod-scoped and moves our old game-wide copies out (#1017, #1180)."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
SCRIPT = (TOOLS / "install.ps1").read_text(encoding="utf-8")
MOD = json.loads((TOOLS.parent / "mod.json").read_text(encoding="utf-8"))["name"]

# Stands in for `py` on PATH: logs each call, a base install resets both modinfo savepaths as modkit install does,
# and FAKE_FAIL makes the companions install or the 2.5D map link fail, or `modkit build` report a validation error or crash.
FAKE_PY = r"""
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
a = a[1:] if a[:1] == ["-3"] else a
head = a[0] if a else ""
fail = os.environ.get("FAKE_FAIL", "")
def base_install():
    game = Path(a[a.index("--game") + 1])
    with open(os.environ["FAKE_LOG"], "a") as f:
        f.write("base install\n")
    root = game / "mods" / os.environ["FAKE_MOD"]
    for m in (root / "modinfo.json", root / (os.environ["FAKE_MOD"] + ".mpq") / "modinfo.json"):
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps({"name": os.environ["FAKE_MOD"], "savepath": os.environ["FAKE_MOD"] + "/"}))
if head.endswith("install_target.py"):
    print("backup=" + os.environ["FAKE_BACKUP"])
elif head == "-m" and "install" in a:
    base_install()
elif a[:3] == ["-m", "modkit", "build"]:
    with open(os.environ["FAKE_LOG"], "a") as f:
        print("modkit", *a[2:3], *a[4:], file=f)  # the command without the data path
    if fail == "validate":
        print("validation: 1 errors, 0 need a plugin, 0 warnings")
        sys.exit(1)
    if fail == "crash":
        raise RuntimeError("validator crashed")
elif head.endswith("companions.py") and "install" in a:
    base_install()
    sys.exit(1 if fail == "companions" else 0)
elif head.endswith("pd2_25d_install.py"):
    if "--unlink" in a:   # as the real one: MOD_DATA's image folder and files/data's
        import shutil
        for root in (Path(a[a.index("--unlink") + 1]), Path(a[a.index("--data") + 1]) / "files" / "data"):
            shutil.rmtree(root / "hd" / "env" / "model" / "pd2r25d", ignore_errors=True)
    with open(os.environ["FAKE_LOG"], "a") as f:
        print("2.5D", "--link" if "--link" in a else "--unlink", file=f)
    sys.exit(1 if fail == "maps" and "--link" in a else 0)
"""


class KnownPlugins(unittest.TestCase):
    def test_plugins_install_in_the_mod_folder(self):  # #1180: file-name order puts core-rules before Cast Triggers
        self.assertIn(r'$plugins = Join-Path $Game "mods\$repoMod\d2rloader\plugins"', SCRIPT)

    def test_old_game_wide_copies_always_move(self):  # a second copy would load
        ours = re.search(r"^\$isOurs = \{(.*)\}", SCRIPT, re.M).group(1)
        for name in ('"core-*.dll"', '"cartographer.dll"', '"d2rl-charm-inv.*"'):
            self.assertIn(name, ours)
        self.assertIn("(& $isOurs $_.Name) -or -not $keepOthers", SCRIPT)
        self.assertIn("$keepOthers = $KeepExtras -or -not $slot", SCRIPT)  # #2523: a manual install keeps unrelated plugins

    def test_companions_reach_a_test_slot(self):  # through overlay()
        self.assertIn(r"generated\data would override", SCRIPT)
        self.assertIn("release.companions import overlay", SCRIPT)

    def test_cartographer_is_retired(self):  # #2367: no override, an old copy in the mod folder always moves out
        self.assertNotIn("[string]$Cartographer", SCRIPT)
        self.assertIn('$_.Name -eq "cartographer.dll"', SCRIPT)
        self.assertNotIn("if ($NoCartographer)", SCRIPT)


@unittest.skipUnless(shutil.which("powershell"), "install.ps1 needs Windows PowerShell")
class ManualInstallSavepaths(unittest.TestCase):
    """#2617: a manual -Data install runs the base install once and puts both custom savepaths back, even when a later
    step fails. Scratch folders and a fake py only: no game, slot, save or cache is touched."""

    SAVES = {"modinfo.json": "Custom A/", f"{MOD}.mpq/modinfo.json": "Custom B/"}

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        repo = self.tmp / "repo"
        (repo / "tools").mkdir(parents=True)
        for name in ("install.ps1", "stray_companions.ps1"):
            shutil.copy(TOOLS / name, repo / "tools" / name)
        (repo / "tools" / "pd2_25d_install.py").write_text("", encoding="utf-8")
        (repo / "mod.json").write_text(json.dumps({"name": MOD}), encoding="utf-8")
        (repo / "companions").mkdir()
        (repo / "companions" / "manifest.json").write_text('{"companions": []}', encoding="utf-8")
        release = repo / "plugin" / "build" / "Release"
        release.mkdir(parents=True)
        for name in ("core-rules", "core-events", "core-ui", "aa-settings-host"):
            (release / f"{name}.dll").write_bytes(b"x")
        self.game = self.tmp / "game"
        self.game.mkdir()
        (self.game / "D2R.exe").write_bytes(b"")
        for rel, save in self.SAVES.items():
            f = self.game / "mods" / MOD / rel
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"name": MOD, "savepath": save}), encoding="utf-8")
        (self.tmp / "kit").mkdir()
        bin_ = self.tmp / "bin"
        bin_.mkdir()
        (bin_ / "fake_py.py").write_text(FAKE_PY, encoding="utf-8")
        (bin_ / "py.cmd").write_text(f'@"{sys.executable}" "{bin_ / "fake_py.py"}" %*\r\n', encoding="utf-8")
        self.repo, self.log = repo, self.tmp / "calls.log"
        self.env = dict(os.environ, PATH=f"{bin_}{os.pathsep}{os.environ['PATH']}", FAKE_LOG=str(self.log), FAKE_MOD=MOD,
                        FAKE_BACKUP=str(self.tmp / "backup"))
        for k in ("MODKIT_TESTING_CONFIG", "MODKIT_RUN", "D2R_TOOLKIT"):
            self.env.pop(k, None)

    def run_install(self, fail="", *extra):
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(self.repo / "tools" / "install.ps1"),
                               "-Game", str(self.game), "-Data", str(self.repo), "-Toolkit", str(self.tmp / "kit"), *extra],
                              env=dict(self.env, FAKE_FAIL=fail), capture_output=True, text=True)

    def install(self, fail=""):
        r = self.run_install(fail)
        self.assertEqual(self.log.read_text().count("base install"), 1, r.stdout + r.stderr)
        for rel, save in self.SAVES.items():
            info = json.loads((self.game / "mods" / MOD / rel).read_text(encoding="utf-8"))
            self.assertEqual(info["savepath"], save, rel)
        return r.returncode

    def test_success(self):
        self.assertEqual(self.install(), 0)

    def test_companion_failure(self):
        self.assertNotEqual(self.install("companions"), 0)

    def test_map_link_failure(self):
        self.assertNotEqual(self.install("maps"), 0)

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_validation_error_stops_the_install(self):  # #171: no install of data the validator rejects
        images = "hd/env/model/pd2r25d/m.model"
        old_dll = self.game / "mods" / MOD / "d2rloader" / "plugins" / "core-rules.dll"
        game_image = self.game / "mods" / MOD / f"{MOD}.mpq" / "data" / images
        project_image = self.repo / "files" / "data" / images
        for fail in ("validate", "crash"):
            with self.subTest(fail=fail):
                self.log.unlink(missing_ok=True)
                for f in (old_dll, game_image, project_image):  # an existing install and a stale project copy
                    f.parent.mkdir(parents=True, exist_ok=True)
                    f.write_bytes(b"old")
                r = self.run_install(fail)
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("modkit build or validation failed", r.stdout + r.stderr)
                # validation runs before any write to the game: its DLLs and 2.5D images stay; files/data's copy goes
                self.assertEqual(self.calls(), ["2.5D --unlink", "modkit build"])
                self.assertEqual(old_dll.read_bytes(), b"old")
                self.assertEqual(game_image.read_bytes(), b"old")
                self.assertFalse(project_image.exists())

    def test_build_always_validates(self):  # #171: -NoValidate is a warned no-op, never --no-validate
        r = self.run_install("", "-NoValidate")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("-NoValidate is ignored", r.stdout + r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("modkit")], ["modkit build"])
        self.assertNotEqual(self.run_install("validate", "-NoValidate").returncode, 0)


@unittest.skipUnless(shutil.which("powershell"), "stray_companions.ps1 needs Windows PowerShell")
class DroppedCompanionCleanup(unittest.TestCase):
    """#2687: the companions 1.4 dropped or replaced leave with their configs, whether or not the toolkit's prune
    already deleted the DLL; retained companions and unrelated configs stay."""

    DROPPED_DLLS = ("Item Roll Ranges.dll", "d2rl-mercenary-drop-on-hire.dll",
                    "d2rl-celestialrayone-left-click-auras.dll", "BindAndSummon.dll")
    DROPPED_CONFIGS = ("item-roll-ranges.toml", "celestialrayone.left-click-auras.toml")
    KEPT = ("plugins/left-click-auras.dll", "plugins/bind-and-summon.dll", "plugins/pyre-lootfilter.dll",
            "config/pyre-lootfilter.toml", "config/d2rloader.toml",
            "config/bindandsummon.toml")  # still read by the retained Bind And Summon

    def sweep(self, dlls):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        loader = tmp / "d2rloader"
        files = [f"plugins/{n}" for n in dlls] + [f"config/{n}" for n in self.DROPPED_CONFIGS] + list(self.KEPT)
        for rel in files:
            (loader / rel).parent.mkdir(parents=True, exist_ok=True)
            (loader / rel).write_text(rel, encoding="utf-8")
        run = (f". '{TOOLS / 'stray_companions.ps1'}'; Move-UnlistedCompanions -Plugins '{loader / 'plugins'}' "
               f"-Manifest '{TOOLS.parent / 'companions' / 'manifest.json'}' -Backup '{tmp / 'backup'}'")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", run], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for rel in self.KEPT:
            self.assertTrue((loader / rel).is_file(), rel)
        for rel in files:
            if rel not in self.KEPT:
                self.assertFalse((loader / rel).exists(), rel)
                self.assertEqual((tmp / "backup" / Path(rel).name).read_text(encoding="utf-8"), rel)

    def test_dlls_and_configs_move(self):
        self.sweep(self.DROPPED_DLLS)

    def test_configs_move_after_the_dlls_were_pruned(self):
        self.sweep(())


if __name__ == "__main__":
    unittest.main()

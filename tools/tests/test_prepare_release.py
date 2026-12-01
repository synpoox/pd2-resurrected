import importlib.util
import json
import shutil
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from prepare_release import prepare


class PrepareRelease(unittest.TestCase):
    def test_packaging_uses_a_seed_copy_and_keeps_sources_and_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "mod.json").write_text(json.dumps({"version": "0.2.5-alpha"}))
            original = "# Changelog\n\n### 0.2.4-alpha (2026-11-22)\n\n- Previous fix.\n"
            (root / "CHANGELOG.md").write_text(original)
            (root / "release.toml").write_text('[repos]\nchangelog = "CHANGELOG.md"\nfragments = "changelog.d"\n[stage]\nnotes = "release/notes/{version}.md"\n')
            (root / "changelog.d").mkdir()
            fragment = root / "changelog.d/1-fix.md"
            fragment.write_text("- New fix (#1).\n")
            config = tomllib.loads(prepare(root).read_text())
            seed = (root / config["repos"]["changelog"]).read_text()
            self.assertIn("### 0.2.5-alpha (", seed)
            self.assertIn(original[original.index("### "):], seed)
            self.assertEqual((root / "CHANGELOG.md").read_text(), original)
            self.assertEqual(fragment.read_text(), "- New fix (#1).\n")
            self.assertEqual((root / config["repos"]["fragments"] / fragment.name).read_text(), fragment.read_text())
            self.assertNotEqual(config["repos"]["fragments"], "changelog.d")
            self.assertEqual(config["stage"]["notes"], "release/notes/{version}.md")

    def test_both_modes_load_in_the_pinned_toolkit(self):
        repo = Path(__file__).resolve().parents[2]
        # uncached and by path: other tests leave a different toolkit or release_config behind
        spec = importlib.util.spec_from_file_location(
            "pinned_release_config", __import__("pd2_table").toolkit.__wrapped__(repo) / "release" / "release_config.py")
        release_config = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(release_config)
        if "packs" not in release_config.DEFAULTS:
            self.skipTest("no toolkit: toolkit older than the pin (no [packs]): set D2R_TOOLKIT to the pinned checkout")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("mod.json", "CHANGELOG.md", "release.toml"):
                shutil.copy2(repo / name, root / name)
            (root / "changelog.d").mkdir()
            (root / "changelog.d/2427-content-packs.md").write_text("- Packs.\n")
            (root / "changelog.d/1-fix.md").write_text("- Fix.\n")
            packs = release_config.load(prepare(root))
            self.assertEqual((packs["packs"]["fallback"], packs["catalog"]["min_launcher_version"]), ("core", "0.2.0"))
            self.assertIs(packs["packs"]["complete_archive"], True)   # the README's manual install
            self.assertIn("2427-content-packs.md", [f.name for f in (root / packs["repos"]["fragments"]).iterdir()])
            legacy = release_config.load(prepare(root, packs=False))
            self.assertEqual((legacy["packs"]["fallback"], legacy["packs"]["groups"]), ("", []))
            self.assertEqual(legacy["catalog"]["min_launcher_version"], "0.1.9")
            self.assertEqual([f.name for f in (root / legacy["repos"]["fragments"]).iterdir()], ["1-fix.md"])
            self.assertEqual({k: v for k, v in legacy.items() if k != "repos"},
                             {k: v for k, v in packs.items() if k not in ("repos", "packs", "catalog")}
                             | {"packs": legacy["packs"], "catalog": {**packs["catalog"], "min_launcher_version": "0.1.9"}})


if __name__ == "__main__":
    unittest.main()
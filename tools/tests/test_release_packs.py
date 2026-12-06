from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release_precheck import launcher_problem


class LauncherGate(unittest.TestCase):
    cfg = {"catalog": {"feed_repo": "o/launcher", "min_launcher_version": "0.2.0"}, "packs": {"fallback": "core"}}

    def test_packs_wait_for_the_launcher_that_reads_them(self):
        self.assertIn("0.2.0", launcher_problem(self.cfg, lambda repo: "launcher-v0.1.9"))
        self.assertIn("0.2.0", launcher_problem(self.cfg, lambda repo: "launcher-v0.1.10"))
        self.assertEqual(launcher_problem(self.cfg, lambda repo: "launcher-v0.2.0"), "")
        self.assertEqual(launcher_problem(self.cfg, lambda repo: "launcher-v0.2.1"), "")

    def test_a_lowered_min_launcher_still_waits_for_the_first_reader(self):
        cfg = {**self.cfg, "catalog": {**self.cfg["catalog"], "min_launcher_version": "0.1.9"}}
        self.assertIn("0.2.0", launcher_problem(cfg, lambda repo: "launcher-v0.1.9"))

    def test_schema_3_never_asks(self):
        cfg = {**self.cfg, "packs": {"fallback": ""}}
        self.assertEqual(launcher_problem(cfg, lambda repo: self.fail("no lookup without packs")), "")

    def test_loader_series_waits_for_its_reader_with_or_without_packs(self):
        for packs in ("core", ""):
            cfg = {"catalog": {**self.cfg["catalog"], "loader_series": ["1.4"]}, "packs": {"fallback": packs}}
            with self.subTest(packs=packs):
                self.assertIn("0.2.1", launcher_problem(cfg, lambda repo: "launcher-v0.2.0"))
                self.assertNotIn("--no-packs", launcher_problem(cfg, lambda repo: "launcher-v0.2.0"))
                self.assertEqual(launcher_problem(cfg, lambda repo: "launcher-v0.2.1"), "")


if __name__ == "__main__":
    unittest.main()

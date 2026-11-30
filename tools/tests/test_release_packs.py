import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release_precheck import launcher_problem
from release_validate import OLD_LAUNCHER_MANIFEST, main, validator_args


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


class ValidatorArgs(unittest.TestCase):
    def dist(self, tmp, packs, sums):
        d = Path(tmp)
        (d / "release-manifest.json").write_text(json.dumps({"schema_version": 4 if packs else 3, "packs": packs}))
        (d / "SHA256SUMS").write_text("".join(f"{'0' * 64}  {n}\n" for n in sums))
        return d

    def test_new_packs_are_given_and_the_rest_declared_reused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.dist(tmp, [{"content_id": "aa"}, {"content_id": "bb"}, {"content_id": "cc"}],
                          ["pack-bb.7z", "release-manifest.json"])
            args = validator_args(d)
            self.assertEqual([Path(a).name for a in args[:3]], ["release-manifest.json", "feed.json", "pack-bb.7z"])
            self.assertEqual(args[3:], ["--reused", "aa", "cc"])

    def test_the_complete_archive_is_given_beside_the_packs(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.dist(tmp, [{"content_id": "aa"}], ["PD2Resurrected-alpha.7z", "pack-aa.7z", "release-manifest.json"])
            self.assertEqual([Path(a).name for a in validator_args(d)[2:]], ["PD2Resurrected-alpha.7z", "pack-aa.7z"])

    def test_a_manifest_over_8_mib_only_warns(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.dist(tmp, [{"content_id": "aa"}], ["pack-aa.7z"])
            with open(d / "release-manifest.json", "ab") as f:
                f.write(b" " * OLD_LAUNCHER_MANIFEST)
            with mock.patch.dict(os.environ, {"RESURRECTED_VALIDATE_RELEASE": "validate.exe"}), \
                    mock.patch("subprocess.run", return_value=mock.Mock(returncode=0)) as run, \
                    contextlib.redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(d)]), 0)
            run.assert_called_once()
            self.assertIn("0.1.9 and older", err.getvalue())

    def test_schema_3_gives_its_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = self.dist(tmp, [], ["PD2Resurrected-alpha.7z", "release-manifest.json"])
            self.assertEqual([Path(a).name for a in validator_args(d)[2:]], ["PD2Resurrected-alpha.7z"])


if __name__ == "__main__":
    unittest.main()

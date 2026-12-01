"""Unit tests on synthetic fixtures: no PD2 install or data needed (ADR 0002). The extract and the merge driver are
d2rAI-toolkit's (shared/classic_import, tested there); these test pd2's own part: its baseline, rules and wiring."""
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_extract  # noqa: E402
import pd2_merge  # noqa: E402
import pd2_table  # noqa: E402  (first of the toolkit's imports: puts it on sys.path)
from shared.classic_import import cache, extract  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def toolkit_or_skip(test: unittest.TestCase):
    try:
        return extract
    except ValueError as e:  # no d2rAI-toolkit found (a machine without the private toolkit)
        test.skipTest(f"no toolkit: {e}")


class BaselineTests(unittest.TestCase):
    def test_extract_patterns_name_only_pinned_archives(self):
        baseline = json.loads((ROOT / "pd2-baseline.json").read_text("utf-8"))
        self.assertEqual(set(baseline["extract"]) - set(baseline["archives"]), set())
        self.assertEqual(baseline["extract"]["pd2data.mpq"], ["*"])

    def test_baseline_names_no_machine_path(self):
        # its bytes are the extract's stamp and the gate's cache key: a path in it would key them by machine (#2521)
        raw = (ROOT / "pd2-baseline.json").read_text("utf-8", newline="")
        self.assertNotIn("\r", raw)  # -text in .gitattributes: no checkout turns it into CRLF, which would rekey it
        self.assertNotIn("install", json.loads(raw))
        self.assertIsNone(re.search(r"[A-Za-z]:[\\/]|\\\\|/Users/|/home/", raw))


class ExtractInstallTests(unittest.TestCase):
    """pd2_extract finds the install from --install or PD2R_PD2_INSTALL, and the shared extract it fills is keyed by
    the baseline alone, so installs on other drives or paths share one cache key (#2521). No archive is read."""

    def run_extract(self, cache_root: Path, argv: list[str], env: dict) -> list:
        toolkit_or_skip(self)
        calls = []
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(extract, "extract", lambda install, out, _b: calls.append((install, out)) or 0), \
                mock.patch.object(cache, "point", lambda *_: None), mock.patch.object(cache, "root", lambda: cache_root), \
                redirect_stdout(io.StringIO()):
            if not env.get("PD2R_PD2_INSTALL"):
                os.environ.pop("PD2R_PD2_INSTALL", None)
            self.assertEqual(pd2_extract.main(argv), 0)
        return calls

    def test_installs_on_other_drives_share_one_extract_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_extract(Path(tmp), ["--install", "Q:/PD2"], {})
            b = self.run_extract(Path(tmp), [], {"PD2R_PD2_INSTALL": r"Z:\games\ProjectD2"})
        self.assertEqual([i for i, _ in a + b], [Path("Q:/PD2"), Path(r"Z:\games\ProjectD2")])
        self.assertEqual(a[0][1], b[0][1])
        self.assertEqual(a[0][1].parent, Path(tmp) / "extract")

    def test_install_flag_beats_the_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls = self.run_extract(Path(tmp), ["--install", "Q:/a"], {"PD2R_PD2_INSTALL": "Z:/b"})
        self.assertEqual(calls[0][0], Path("Q:/a"))

    def test_no_install_is_an_error_that_names_both_ways(self):
        toolkit_or_skip(self)
        err = io.StringIO()
        with mock.patch.dict(os.environ), redirect_stderr(err), self.assertRaises(SystemExit):
            os.environ.pop("PD2R_PD2_INSTALL", None)
            pd2_extract.main([])
        self.assertIn("PD2R_PD2_INSTALL", err.getvalue())


class MergeTests(unittest.TestCase):
    def setUp(self):
        # these fixtures' rules write no D2R table set (#745's output check)
        for n, v in (('REQUIRED_TABLES', ()), ('MIN_TABLES', 0)):
            p = mock.patch.object(pd2_merge, n, v)
            p.start()
            self.addCleanup(p.stop)

    def project(self, tmp: Path, stamp: bytes | None) -> Path:
        (tmp / "pd2-baseline.json").write_text("B")
        if stamp is not None:
            (tmp / "pd2-data").mkdir()
            (tmp / "pd2-data" / "baseline.json").write_bytes(stamp)
        (tmp / "merge").mkdir()
        (tmp / "merge" / "README.md").write_text("notes")
        (tmp / "d2r" / "global" / "excel").mkdir(parents=True)
        return tmp

    def test_every_committed_rule_file_has_a_rule_kind(self):
        files = {p.name for p in (ROOT / "merge").glob("*") if p.is_file() and p.suffix != ".md"}
        self.assertEqual(files - set(pd2_merge.RULES), set())

    def test_refuses_a_stale_extract_and_names_pd2_extract(self):
        ex = toolkit_or_skip(self)
        for stamp, msg in [(None, "no baseline stamp"), (ex.stamp(b"A"), "another baseline")]:
            with self.subTest(msg), tempfile.TemporaryDirectory() as tmp:
                root = self.project(Path(tmp), stamp)
                with self.assertRaisesRegex(pd2_merge.MergeError, f"{msg}.*tools/pd2_extract.py"):
                    pd2_merge.merge(root, root / "d2r")
                self.assertFalse((root / "generated").exists())

    def test_runs_pd2_rules_and_reports_an_id_error(self):
        ex = toolkit_or_skip(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(Path(tmp), ex.stamp(b"B"))
            (root / "merge" / "ids.json").write_text("{}")
            seen = []
            pd2_merge.RULES["ids.json"] = lambda rule, pd2, d2r, out: seen.append((rule.name, pd2.name, out.name))
            try:
                self.assertEqual(pd2_merge.merge(root, root / "d2r"), ["ids.json"])
                self.assertEqual(seen, [("ids.json", "data", "data")])

                def bad_id(rule, pd2, d2r, out):
                    raise pd2_table.IdError("skills: id 400 taken twice")
                pd2_merge.RULES["ids.json"] = bad_id
                with self.assertRaisesRegex(pd2_merge.MergeError, "^skills: id 400 taken twice$"):
                    pd2_merge.merge(root, root / "d2r")
                self.assertFalse((root / "generated").exists())
            finally:
                del pd2_merge.RULES["ids.json"]

    def test_a_second_run_in_the_project_waits_for_the_first(self):
        ex = toolkit_or_skip(self)
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(Path(tmp), ex.stamp(b"B"))
            (root / "merge" / "ids.json").write_text("{}")
            got = threading.Event()

            def other():
                with redirect_stdout(io.StringIO()), cache.lock(root / "merge.lock", poll=0.05):
                    got.set()
            t = threading.Thread(target=other)

            def rule(rule, pd2, d2r, out):
                t.start()
                self.assertFalse(got.wait(0.5))  # the run holds the lock while its rules write generated/
            pd2_merge.RULES["ids.json"] = rule
            try:
                pd2_merge.merge(root, root / "d2r")
            finally:
                del pd2_merge.RULES["ids.json"]
            self.assertTrue(got.wait(5))  # released once the run is done
            t.join()

    def test_main_reports_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.project(Path(tmp), None)
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                self.assertEqual(pd2_merge.main(["--root", str(root), "--d2r", str(root / "d2r")]), 1)


if __name__ == "__main__":
    unittest.main()

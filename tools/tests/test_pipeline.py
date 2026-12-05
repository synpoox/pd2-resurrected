"""Unit tests on synthetic fixtures: no PD2 install or data needed (ADR 0002). The extract and the merge driver are
d2rAI-toolkit's (shared/classic_import, tested there); these test pd2's own part: its baseline, rules and wiring."""
import hashlib
import io
import json
import os
import re
import shutil
import stat
import subprocess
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
        repo = cache_root / "repo"  # never the real checkout: main() unlinks a legacy pd2-data junction there
        repo.mkdir(exist_ok=True)
        (repo / "pd2-baseline.json").write_bytes((ROOT / "pd2-baseline.json").read_bytes())
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(extract, "extract", lambda install, out, _b: calls.append((install, out))
                                  or out.mkdir(parents=True) or 0), \
                mock.patch.object(cache, "root", lambda: cache_root), mock.patch.object(pd2_extract, "ROOT", repo), \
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


class SharedExtractTests(unittest.TestCase):
    """#2858: readers find the shared extract from the stamp, never through a pd2-data junction a worktree delete
    follows; an emptied extract fails loudly; the shared extract is write-once and delete-protected; an --out folder
    is swapped, so an interrupted extract leaves the previous one in place."""

    def setUp(self):
        toolkit_or_skip(self)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo, self.kit = self.tmp / "repo", self.tmp / "cache"
        self.repo.mkdir()
        self.kit.mkdir()
        self.baseline = self.repo / "pd2-baseline.json"
        self.baseline.write_text("B")
        for p in (mock.patch.object(cache, "root", lambda: self.kit), mock.patch.dict(os.environ)):
            p.start()
            self.addCleanup(p.stop)
        self.ci = os.environ.pop("GITHUB_ACTIONS", None)
        self.shared = self.kit / "extract" / hashlib.sha256(extract.stamp(b"B")).hexdigest()[:16]
        self.out = self.repo / "pd2-data"  # an --out folder its checkout owns: replaced on a new baseline
        os.environ.pop("PD2R_PD2_DATA", None)
        if os.name == "nt":  # runs before tmp.cleanup: lift protect()'s deny-delete entries
            self.addCleanup(subprocess.run, ["icacls", str(self.tmp), "/remove:d", "*S-1-1-0", "/t"], capture_output=True)

    def fill(self, folder: Path, stamp: bytes = b"B") -> None:
        (folder / "data" / "global" / "excel").mkdir(parents=True)
        (folder / "data" / "global" / "excel" / "skills.txt").write_text("x")
        (folder / "baseline.json").write_bytes(stamp)

    def run_atomic(self, fake) -> int:
        with mock.patch.object(extract, "extract", fake), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return pd2_extract.extract_atomic(Path("Q:/PD2"), self.out, self.baseline)

    def run_shared(self, fake) -> int:
        with mock.patch.object(extract, "extract", fake), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return pd2_extract.extract_atomic(Path("Q:/PD2"), self.shared, self.baseline, shared=True)

    def test_a_shared_extract_is_written_once_and_read_only(self):
        self.assertEqual(self.run_shared(lambda _i, out, _b: self.fill(out) or 0), 0)
        files = [f for f in self.shared.rglob("*") if f.is_file()]
        self.assertTrue(files)
        self.assertTrue(all(not os.access(f, os.W_OK) for f in files))
        self.assertEqual(pd2_table.pd2_excel(self.repo).joinpath("skills.txt").read_text(), "x")  # readers still read
        self.assertEqual(self.run_shared(lambda *_: self.fail("current: never rewritten")), 0)

    def test_a_finished_writable_shared_extract_is_protected_on_the_next_run(self):
        self.fill(self.shared)  # as an older run left it
        self.assertEqual(self.run_shared(lambda *_: self.fail("current: never rewritten")), 0)
        self.assertFalse(os.access(self.shared / "data" / "global" / "excel" / "skills.txt", os.W_OK))

    def test_two_baseline_files_publish_to_two_keys_from_the_cli(self):
        alt = self.tmp / "alt-baseline.json"
        alt.write_text("C")

        def fake(_install, out, b):
            self.fill(out, b.read_bytes())
            return 0
        with mock.patch.object(pd2_extract, "ROOT", self.repo), mock.patch.object(extract, "extract", fake),                 redirect_stdout(io.StringIO()):
            for b in (self.baseline, alt):
                self.assertEqual(pd2_extract.main(["--install", "Q:/PD2", "--baseline", str(b)]), 0)
        other = self.kit / "extract" / hashlib.sha256(extract.stamp(b"C")).hexdigest()[:16]
        self.assertNotEqual(other, self.shared)
        self.assertEqual((other / "baseline.json").read_bytes(), b"C")
        self.assertEqual((self.shared / "baseline.json").read_bytes(), b"B")  # the checkout baseline's, untouched

    def test_a_shared_folder_from_another_extract_is_never_replaced(self):
        self.fill(self.shared, b"A")
        self.assertEqual(self.run_shared(lambda *_: self.fail("never replaced")), 1)
        self.assertEqual((self.shared / "baseline.json").read_bytes(), b"A")

    def test_an_unfinished_protected_new_folder_is_cleared(self):
        new = self.shared.with_name(self.shared.name + ".new")
        self.fill(new)
        pd2_extract.protect(new)
        self.assertEqual(self.run_shared(lambda _i, out, _b: self.fill(out) or 0), 0)
        self.assertFalse(new.exists())

    def test_a_shared_run_never_recovers_or_deletes_an_old_folder(self):
        old = self.shared.with_name(self.shared.name + ".old")  # what the earlier swap implementation could leave
        self.fill(old)
        self.assertEqual(self.run_shared(lambda _i, out, _b: self.fill(out) or 0), 0)  # absent: a fresh extract
        self.assertTrue((old / "data" / "global" / "excel" / "skills.txt").is_file())
        self.assertEqual(self.run_shared(lambda *_: self.fail("current: never rewritten")), 0)  # present: still kept
        self.assertTrue((old / "baseline.json").is_file())

    def test_another_spelling_of_the_shared_folder_is_still_write_once(self):
        self.fill(self.shared, b"A")  # a legacy writable extract at this key
        name = self.shared.name.upper() if os.name == "nt" else self.shared.name  # case folds only on Windows
        spelt = self.kit / "extract" / ".." / "extract" / name

        def fake(_install, out, _b):
            self.fill(out)
            return 0
        with mock.patch.object(pd2_extract, "ROOT", self.repo), mock.patch.object(extract, "extract", fake),                 redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(pd2_extract.main(["--install", "Q:/PD2", "--baseline", str(self.baseline),
                                               "--out", str(spelt)]), 1)
        self.assertEqual((self.shared / "baseline.json").read_bytes(), b"A")

    def test_a_protection_failure_leaves_the_final_folder_absent(self):
        with mock.patch.object(pd2_extract, "protect", mock.Mock(side_effect=OSError("icacls failed"))),                 self.assertRaises(OSError):
            self.run_shared(lambda _i, out, _b: self.fill(out) or 0)
        self.assertFalse(self.shared.exists())
        self.assertEqual(self.run_shared(lambda _i, out, _b: self.fill(out) or 0), 0)  # the next run publishes
        self.assertFalse(os.access(self.shared / "data" / "global" / "excel" / "skills.txt", os.W_OK))

    @unittest.skipUnless(os.name == "nt", "the read-only attribute blocks deletes on Windows; POSIX checks the folder")
    def test_a_recursive_delete_through_a_link_leaves_the_shared_extract(self):
        self.assertEqual(self.run_shared(lambda _i, out, _b: self.fill(out) or 0), 0)
        link = self.repo / "pd2-data"
        cache.point(link, self.shared)  # what an older run left in a worktree
        with self.assertRaises(PermissionError):
            shutil.rmtree(link / "data")  # a plain recursive delete that reaches the extract through the link
        f = link / "data" / "global" / "excel" / "skills.txt"
        if not self.ci:  # hosted Windows runners do not enforce the deny entry (#2860 CI)
            os.chmod(f, stat.S_IWRITE)  # what Git Bash rm -r and git worktree remove do first: the deny entry holds
            with self.assertRaises(PermissionError):
                os.remove(f)
        os.rmdir(link)  # the link only
        self.assertEqual((self.shared / "data" / "global" / "excel" / "skills.txt").read_text(), "x")
        self.assertEqual((self.shared / "baseline.json").read_bytes(), b"B")

    def test_readers_find_the_stamped_cache_folder_and_a_real_pd2_data_wins(self):
        self.assertEqual(pd2_table.pd2_extract(self.repo), self.shared)
        (self.repo / "pd2-data").mkdir()
        self.assertEqual(pd2_table.pd2_extract(self.repo), self.repo / "pd2-data")
        with mock.patch.object(cache, "root", lambda: None):
            self.assertEqual(pd2_table.pd2_extract(self.repo), self.repo / "pd2-data")

    def test_a_legacy_junction_is_refused_with_or_without_a_cache(self):
        target = self.tmp / "elsewhere"
        target.mkdir()
        cache.point(self.repo / "pd2-data", target)
        with self.assertRaisesRegex(ValueError, "is a link"):
            pd2_table.pd2_extract(self.repo)
        with mock.patch.object(cache, "root", lambda: None), self.assertRaisesRegex(ValueError, "is a link"):
            pd2_table.pd2_excel(self.repo)

    def test_pd2r_pd2_data_overrides_and_a_missing_one_fails_even_on_ci(self):
        os.environ["PD2R_PD2_DATA"] = str(self.tmp / "configured")
        self.assertEqual(pd2_table.pd2_extract(self.repo), self.tmp / "configured")
        os.environ["GITHUB_ACTIONS"] = "true"
        with self.assertRaisesRegex(ValueError, "no PD2 tables"):
            pd2_table.pd2_excel(self.repo)
        self.fill(self.tmp / "configured")
        self.assertEqual(pd2_table.pd2_excel(self.repo), self.tmp / "configured" / "data" / "global" / "excel")

    def test_an_empty_extract_fails_loudly_but_ci_and_unset_machines_skip(self):
        self.shared.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, "pd2_extract"):
            pd2_table.pd2_excel(self.repo)
        os.environ["GITHUB_ACTIONS"] = "true"
        self.assertIsNone(pd2_table.pd2_excel(self.repo))
        del os.environ["GITHUB_ACTIONS"]
        with mock.patch.object(cache, "root", lambda: None):
            self.assertIsNone(pd2_table.pd2_excel(self.repo))
        self.fill(self.shared)
        self.assertEqual(pd2_table.pd2_excel(self.repo), self.shared / "data" / "global" / "excel")

    def test_an_interrupted_extract_leaves_the_previous_one(self):
        self.fill(self.out, b"A")  # last baseline's extract

        def dies(_install, out, _b):
            (out / "data").mkdir(parents=True)  # the toolkit's extract stops part way
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.run_atomic(dies)
        self.assertEqual((self.out / "baseline.json").read_bytes(), b"A")
        self.assertTrue((self.out / "data" / "global" / "excel" / "skills.txt").is_file())
        self.assertEqual(self.run_atomic(lambda _i, out, _b: self.fill(out) or 0), 0)
        self.assertEqual((self.out / "baseline.json").read_bytes(), b"B")
        self.assertFalse(any(self.repo.glob("pd2-data.*")))

    def test_a_run_stopped_mid_swap_restores_the_old_extract(self):
        old = self.out.with_name(self.out.name + ".old")
        self.fill(old)
        self.assertEqual(self.run_atomic(lambda *_: self.fail("current: no extract")), 0)
        self.assertEqual((self.out / "baseline.json").read_bytes(), b"B")
        self.assertFalse(old.exists())

    def test_a_current_extract_or_a_folder_that_is_no_extract_is_left_alone(self):
        self.fill(self.out)
        self.assertEqual(self.run_atomic(lambda *_: self.fail("current: no extract")), 0)
        (self.out / "baseline.json").unlink()
        self.assertEqual(self.run_atomic(lambda *_: self.fail("not an extract: never replaced")), 1)
        self.assertTrue((self.out / "data" / "global" / "excel" / "skills.txt").is_file())

    def test_main_unlinks_a_legacy_junction_and_keeps_its_target(self):
        target = self.tmp / "elsewhere"
        self.fill(target)
        cache.point(self.repo / "pd2-data", target)
        with mock.patch.object(pd2_extract, "ROOT", self.repo), mock.patch.object(extract, "extract", lambda *_: 1), \
                redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            pd2_extract.main(["--install", "Q:/PD2", "--baseline", str(self.baseline)])
        self.assertFalse(os.path.lexists(self.repo / "pd2-data"))
        self.assertTrue((target / "data" / "global" / "excel" / "skills.txt").is_file())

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

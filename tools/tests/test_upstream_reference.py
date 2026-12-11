"""The upstream fixture validators compare committed data and fail on real regressions without game access."""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pd2_diff  # noqa: E402
import pd2_diff_reference as parity  # noqa: E402
import pd2_table  # noqa: E402
import pd2_validate  # noqa: E402
import reference_data as ref  # noqa: E402
import upstream_reference  # noqa: E402

ROOT = ref.ROOT


def change(path, first, column, new):
    data = pd2_table.Table(path)
    ii = data.header.index(column)
    row = next(r for r in data.rows if r[0] == first)
    assert row[ii] != new
    row[ii] = new
    path.write_bytes(data.text().encode("latin-1"))


class UpstreamReferenceTests(unittest.TestCase):
    def test_fixture_checksums_and_independent_table_inventory(self):
        self.assertEqual(upstream_reference.main(["verify"]), 0)
        names = ref.manifest()["pd2_tables"]
        self.assertEqual(len(names), 93)
        self.assertEqual(sorted(ref.load("parity")["tables"]), names)

    def test_parity_passes_committed_tables_and_fails_changed_cell(self):
        with mock.patch.object(pd2_table, "pd2_extract", side_effect=AssertionError("read a game extract")):
            baseline = parity.reference_gate(ROOT, "alpha")
            self.assertTrue(baseline.ok)
            self.assertEqual(len(baseline.results), 93)
            self.assertGreater(sum(r.covered for r in baseline.results), 15000)
            with tempfile.TemporaryDirectory() as tmp:
                candidate = Path(tmp)
                for rel in ("pd2-import.txt", *[x for x in parity.input_digests(ROOT) if not x.startswith("toolkit/")],
                            "merge/tables.json"):
                    (candidate / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(ROOT / rel, candidate / rel)
                for rel in ("docs/deviations", "files/data/global/excel", ref.DIRECTORY):
                    shutil.copytree(ROOT / rel, candidate / rel)
                change(candidate / "files/data/global/excel/skills.txt", "Fire Bolt", "mana", "937")
                with contextlib.redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(pd2_diff.main(["--root", str(candidate), "--scope", "alpha"]), 1)
                self.assertIn("skills.Fire Bolt.mana", stdout.getvalue())

    def test_validate_reports_invalid_string_reference(self):
        from modkit.base import Base

        with (mock.patch.object(Base, "storage", side_effect=AssertionError("read a game install")),
              tempfile.TemporaryDirectory() as tmp):
            actual = ROOT / "files/data"
            baseline = pd2_validate.validate(actual, ROOT)
            self.assertTrue(baseline.ok)
            self.assertGreaterEqual(len(baseline.tables), 79)
            candidate = Path(tmp)
            for path in ("global/excel", "local/lng/strings"):
                shutil.copytree(actual / path, candidate / path)
            change(candidate / "global/excel/monstats.txt", "zombie1", "NameStr", "CHECKOUT_MISSING_STRING_3244")
            report = pd2_validate.validate(candidate, ROOT)
            self.assertFalse(report.ok)
            self.assertTrue(any(f.table == "monstats" and f.column == "NameStr" and "CHECKOUT_MISSING_STRING_3244" in f.message
                                for f in report.errors), report.errors[:10])

    def test_missing_and_changed_fixtures_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp)
            directory = candidate / ref.DIRECTORY
            directory.mkdir(parents=True)
            shutil.copyfile(ROOT / ref.DIRECTORY / "manifest.json", directory / "manifest.json")
            with self.assertRaises(FileNotFoundError):
                ref.load("parity", candidate)
            (directory / "parity.json.gz").write_bytes(b"bad data")
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                ref.load("parity", candidate)


if __name__ == "__main__":
    unittest.main()

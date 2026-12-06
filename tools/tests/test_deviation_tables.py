"""docs/deviations/ (#2870): every table row has as many cells as its header (no hand-kept row counts, they collided across PRs)."""
import fnmatch
import re
import unittest
from pathlib import Path

DOC = Path(__file__).resolve().parents[2] / "docs" / "deviations"


def list_text() -> str:
    """The folder's sections but README.md joined in file-name order, as the gate reads them (toolkit diff.list_text)."""
    return "\n".join(f.read_text(encoding="utf-8") for f in sorted(DOC.glob("*.md")) if f.name != "README.md")


def bad_rows(text: str) -> list[str]:
    """Table rows whose cell count differs from their table's header row."""
    bad, width = [], None
    for line in text.splitlines():
        if not line.startswith("|"):
            width = None
            continue
        cells = len(line.strip().strip("|").replace("\\|", "").split("|"))
        if width is None:
            width = cells
        elif cells != width:
            bad.append(line)
    return bad


class DeviationTables(unittest.TestCase):
    def test_parser(self):
        self.assertEqual(bad_rows("| a | b |\n|---|---|\n| 1 | 2 |\n| 3 |\n"), ["| 3 |"])

    def test_rows_match_header(self):
        self.assertEqual(bad_rows(list_text()), [])

    def test_automap_patterns_name_cells_not_level_types(self):
        # #2341: the automap patterns name PD2's differing cells, so an edit to any other automap.txt cell trips the gate
        pats = [p.lower() for p in re.findall(r"`(automap\.[^`]+)`", list_text())]
        def covered(k):
            return any(fnmatch.fnmatchcase(k, p) for p in pats)
        for key in ("automap.36#5.*", "automap.1 catacombs#95.*", "automap.2 sewer#43.cel1"):  # PD2's, kept
            self.assertTrue(covered(key), key)
        for key in ("automap.1 town.cel1", "automap.1 barracks#3.style", "automap.1 catacombs#2.cel1",
                    "automap.36.cel1", "automap.4 town#5.cel1", "automap.5 baal#10.tilename"):
            self.assertFalse(covered(key), key)


if __name__ == "__main__":
    unittest.main()

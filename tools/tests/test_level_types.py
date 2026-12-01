"""PD2's map level types (#2370): lvltypes 36-47 hold PD2's 12 map types, levels name only those, and core-ui's automap
table answers each of them with cels D2R's atlas holds (a higher cel hangs the next save, #212). automap.txt keeps each
level type's rows in one block (#2561)."""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCEL = ROOT / "files" / "data" / "global" / "excel"
CEL_MAX = 1498


def rows(path):
    with path.open(encoding="latin-1", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


class LevelTypes(unittest.TestCase):
    def test_types_run_on_to_47_and_levels_name_one(self):
        ids = [int(r["Id"]) for r in rows(EXCEL / "lvltypes.txt") if r["Id"].strip().isdigit()]
        self.assertEqual(ids[-12:], list(range(36, 48)))
        used = {int(r["LevelType"] or 0) for r in rows(EXCEL / "levels.txt") if r["Id"].isdigit()}
        self.assertEqual(used - set(ids), set())
        self.assertLessEqual(set(range(36, 48)), used)

    def test_automap_table_covers_each_type_with_atlas_cels(self):
        table = rows(EXCEL / "d2rloader" / "core-ui" / "automap.txt")
        self.assertEqual({int(r["LevelType"]) for r in table}, set(range(36, 48)))
        for r in table:
            n = int(r["CelCount"])
            self.assertIn(n, range(5), r)
            self.assertTrue(all(0 <= int(r[f"Cel{i}"]) <= CEL_MAX for i in range(1, n + 1)), r)

    def test_automap_rows_of_a_level_type_are_contiguous(self):
        # D2R's loader keeps only a type's last run of rows (#2561): a second block cuts the first off.
        names = [r["LevelName"] for r in rows(EXCEL / "automap.txt")]
        runs = [n for i, n in enumerate(names) if i == 0 or names[i - 1] != n]
        self.assertEqual(len(runs), len(set(runs)), [n for n in set(runs) if runs.count(n) > 1])

    def test_core_events_gates_exactly_the_map_type_levels(self):
        # native_open.h's MapTypeLevels stay closed without core-ui's automap hook: it must list every map level on 36+.
        # The uber levels (224 up, #2369) open from their key (uber_entry.cpp), never through native_open
        on_types = {int(r["Id"]) for r in rows(EXCEL / "levels.txt")
                    if r["Id"].isdigit() and int(r["LevelType"] or 0) >= 36 and int(r["Id"]) < 224}
        header = (ROOT / "plugin" / "core-events" / "maps" / "native_open.h").read_text()
        listed = re.search(r"MapTypeLevels\[\] = \{([^}]*)\}", header).group(1)
        self.assertEqual({int(x) for x in listed.split(",")}, on_types)


if __name__ == "__main__":
    unittest.main()

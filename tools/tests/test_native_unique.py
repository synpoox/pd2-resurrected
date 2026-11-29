"""plugin/core-events/maps/native_unique.h's ids (#2364): each `// <table> <name>` constant is that row of the port's
tables. A row id counts the data rows without the `Expansion` divider, as the game loads them."""
import re
import unittest
from pathlib import Path

import data_tables

HEADER = (Path(__file__).resolve().parents[2] / "plugin/core-events/maps/native_unique.h").read_text("utf-8")
NAME_COLUMN = {"monstats": "Id", "objects": "Name", "levels": "Name"}


def ids(table):
    if table == "levels":
        return {int(r["Id"]): r["Name"] for r in data_tables.rows("levels") if r.get("Id", "").isdigit()}
    # the divider row names itself in its first column (`Class` in objects)
    rows = [r[NAME_COLUMN[table]] for r in data_tables.rows(table) if next(iter(r.values())) != "Expansion"]
    return dict(enumerate(rows))


class NativeUniqueIds(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)

    def test_every_named_constant_is_its_row(self):
        found = re.findall(r"constexpr int32_t (\w+) = (\d+);\s*// (monstats|objects|levels) ([^;(\n]+?)(?: \(|;|$)",
                           HEADER, re.M)
        self.assertGreaterEqual(len(found), 25)
        tables = {t: ids(t) for t in NAME_COLUMN}
        for const, row, table, name in found:
            with self.subTest(const):
                self.assertEqual(tables[table].get(int(row)), name.strip())

    def test_followers(self):
        mon, obj = ids("monstats"), ids("objects")
        self.assertEqual([mon[755 + i] for i in range(3)], ["lesserhydra1", "lesserhydra2", "lesserhydra3"])
        self.assertEqual([obj[604 + i] for i in range(3)],
                         ["preset_placeholder_A", "preset_placeholder_B", "preset_placeholder_C"])


if __name__ == "__main__":
    unittest.main()

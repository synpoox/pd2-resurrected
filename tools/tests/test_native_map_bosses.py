"""plugin/core-events/maps/native_area.h's map bosses (#2421): each swap's monstats row is the monster its comment names.
A row id counts the data rows without the `Expansion` divider, as the game loads them (baalcrab's *hcIdx 544)."""
import re
import unittest
from pathlib import Path

import data_tables

HEADER = (Path(__file__).resolve().parents[2] / "plugin/core-events/maps/native_area.h").read_text("utf-8")


def monstats_ids():
    return [r["Id"] for r in data_tables.rows("monstats") if r["Id"] != "Expansion"]


class NativeMapBosses(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.ids = monstats_ids()

    def test_row_ids_skip_the_expansion_divider(self):
        self.assertEqual(self.ids.index("baalcrab"), 544)

    def test_every_swap_boss_is_its_named_monster(self):
        swaps = re.findall(r"\{\w+, \w+, (\d+)\},\s*//.*?(\w+)\s*$", HEADER, re.M)
        self.assertGreater(len(swaps), 50)
        for row, name in swaps:
            with self.subTest(name):
                self.assertEqual(self.ids[int(row)], name)

    def test_placeholders_and_hydra(self):
        consts = dict(re.findall(r"\b(Placeholder\w|PlaceholderMon|LernaeanHydra1) = (\d+)", HEADER))
        want = {"PlaceholderA": "lesserhydra1", "PlaceholderB": "lesserhydra2", "PlaceholderC": "lesserhydra3",
                "PlaceholderMon": "monhydra1", "LernaeanHydra1": "lernaeanhydra1"}
        self.assertEqual(set(consts), set(want))
        for k, name in want.items():
            with self.subTest(k):
                self.assertEqual(self.ids[int(consts[k])], name)


if __name__ == "__main__":
    unittest.main()

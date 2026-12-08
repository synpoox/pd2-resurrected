"""Urzael's AI port (#3080, plugin/core-events/maps/megademon_ai.cpp): the merged row it registers for is PD2's
westmarchMapBoss with the skills and aip columns PD2 0x10358110 reads, and monai 141 swaps for him alone."""
import re
import unittest
from pathlib import Path

import data_tables

SOURCE = (Path(__file__).resolve().parents[2] / "plugin/core-events/maps/megademon_ai.cpp").read_text("utf-8")


class UrzaelAi(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.rows = [r for r in data_tables.rows("monstats") if r["Id"] != "Expansion"]

    def test_class_is_westmarch_boss(self):
        cls = int(re.search(r"constexpr int32_t Urzael = (\d+);", SOURCE).group(1))
        row = self.rows[cls]
        self.assertEqual(row["Id"], "westmarchMapBoss")
        self.assertEqual(row["AI"], "BaalMinion")
        self.assertEqual([row[f"Skill{i}"] for i in range(1, 5)],
                         ["BruteFireSlam", "BruteMoltenBoulder", "BruteVigor", "BruteShockWave"])
        self.assertTrue(row["aip6(H)"] and row["aip7(H)"])

    def test_row_141_swaps_for_urzael_only(self):
        self.assertEqual(re.findall(r"on\(AiBaalMinion, (\w+), (\w+),", SOURCE), [("BaalMinionRow", "Urzael")])
        self.assertIn("constexpr int32_t BaalMinionRow = 141;", SOURCE)
        self.assertEqual(SOURCE.count("BaalMinionRow,"), 2)  # the registration and the report


if __name__ == "__main__":
    unittest.main()

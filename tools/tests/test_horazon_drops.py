"""Horazon drops six maps from PD2's Map Tier pools by tier and opens a native or Cartographer portal (#959, #2362)."""
import unittest
from pathlib import Path

TEXT = (Path(__file__).resolve().parents[2] / "plugin" / "core-events" / "horazon.cpp").read_text(encoding="utf-8")


class HorazonDrops(unittest.TestCase):
    def test_six_rolls_from_the_tier_pools(self):  # PD2 0x377ca0: T1 3/2/1, T2 1/3/2, T3 1/2/3
        self.assertIn('MapPools[] = {"Map Tier 1", "Map Tier 2", "Map Tier 3"}', TEXT)
        self.assertIn("PoolPicks[3][3] = {{3, 2, 1}, {1, 3, 2}, {1, 2, 3}};", TEXT)
        self.assertNotIn("Cartographer Maps", TEXT)

    def test_no_old_paths(self):
        for old in ("DropUniqueMap", "map_stats.h"):
            self.assertNotIn(old, TEXT)

    def test_native_portal_on_native_levels(self):
        self.assertIn("native_map::IsNativeMapLevel(level)", TEXT)
        self.assertIn("native_open::HorazonLevel(", TEXT)
        self.assertIn("native_open::LevelBuilt(to)", TEXT)
        self.assertIn("OpenEventPortal(", TEXT)

    def test_cartographer_portal_uses_open_extra_service(self):
        self.assertIn('#include "cartographer_open_extra_v1.h"', TEXT)
        self.assertIn("carto::OpenExtraServiceName", TEXT)
        self.assertIn("openExtra(", TEXT)
        self.assertIn("result.structSize = sizeof(result);", TEXT)


if __name__ == "__main__":
    unittest.main()

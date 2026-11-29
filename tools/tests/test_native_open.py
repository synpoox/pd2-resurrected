"""Native maps B1 (#2360): native_open.h's tier table matches the native level rows.

A map item opens only a level whose tier is not 0. A reserved row (LevelType 0, #2372) has no layout yet, and the
event level 220 (PD2 207) opens from no item, so both read 0; every other native level reads its PD2 tier.
"""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEADER = ROOT / "plugin" / "core-events" / "maps" / "native_open.h"
LEVELS = ROOT / "files" / "data" / "global" / "excel" / "levels.txt"
EVENT_LEVEL = 220


def tiers():
    text = HEADER.read_text(encoding="utf-8")
    first = int(re.search(r"FirstTierLevel = (\d+);", text).group(1))
    body = re.search(r"Tiers\[\] = \{(.*?)\n\};", text, re.S).group(1)
    values = [int(v) for line in body.splitlines() for v in re.findall(r"\b(\d)\b,", line.split("//")[0])]
    return {first + i: v for i, v in enumerate(values)}


def level_types():
    with LEVELS.open(encoding="latin-1", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    return {int(r["Id"]): int(r["LevelType"] or 0) for r in rows if r["Id"].isdigit()}


class NativeOpenTiers(unittest.TestCase):
    def test_tiers_follow_the_level_rows(self):
        table, types = tiers(), level_types()
        self.assertEqual(sorted(table), list(range(171, 224)))
        for level, tier in table.items():
            closed = types[level] == 0 or level == EVENT_LEVEL
            self.assertEqual(tier == 0, closed, f"level {level}: tier {tier}, LevelType {types[level]}")
            self.assertIn(tier, range(6), level)

    def test_each_legacy_map_opens_its_level_at_its_tier(self):
        """B7 (#2365): m01-m25 (saved Cartographer maps) open their len level through spell 16, at the misc tier."""
        table = tiers()
        with (ROOT / "files" / "data" / "global" / "excel" / "misc.txt").open(encoding="latin-1", newline="") as f:
            misc = {r["code"]: r for r in csv.DictReader(f, delimiter="	")}
        opened = set()
        for n in range(1, 26):
            code = f"m{n:02d}"
            r = misc[code]
            level, tier = int(r["len"]), int(r["type"][1])
            self.assertEqual(r["pSpell"], "16", code)
            # a reserved level (C3) reads 0: the open refuses it by name and keeps the map
            self.assertIn(table[level], (tier, 0), f"{code} -> level {level}")
            opened.add(level)
        self.assertEqual(len(opened), 25)  # no two legacy maps share a level
        self.assertEqual(table[int(misc["m21"]["len"])], 2)  # the Cistern opens (171)


if __name__ == "__main__":
    unittest.main()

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
TABLES = ROOT / "docs" / "research" / "pd2-native-maps" / "phase0-tables.md"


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


def legacy_pairs():
    """m code -> PD2R level, read from phase0-tables.md: section 2's legacy table (m -> tNN), its catalogue (tNN -> the PD2
    level id) and section 3's allocation (PD2 174 -> 171; the listed PD2 ids in order from 172)."""
    text = TABLES.read_text(encoding="utf-8")
    pd2 = {m.group(1): int(m.group(2)) for m in re.finditer(r"^\| (t\w\w) \| [^|]+ \| T\d \| (\d+)", text, re.M)}
    alloc = re.search(r"The other 52 map and event levels append at \*\*172-223\*\* in PD2 id order: ([\d, -]+)", text).group(1)
    order = [i for part in alloc.split(",") for a, _, b in [part.strip().partition("-")] for i in range(int(a), int(b or a) + 1)]
    ours = {p: 172 + i for i, p in enumerate(order)} | {174: 171}
    legacy = re.findall(r"^\| (m\d\d) \| [^|]+ \| (t\w\w)\b", text, re.M)
    return {m: ours[pd2[t]] for m, t in legacy}


class NativeOpenTiers(unittest.TestCase):
    def test_tiers_follow_the_level_rows(self):
        table, types = tiers(), level_types()
        self.assertEqual(sorted(table), list(range(171, 224)))
        for level, tier in table.items():
            closed = types[level] == 0 or level == EVENT_LEVEL
            self.assertEqual(tier == 0, closed, f"level {level}: tier {tier}, LevelType {types[level]}")
            self.assertIn(tier, range(6), level)

    def test_each_legacy_map_opens_its_paired_level(self):
        """B7 (#2365): m01-m25 (saved Cartographer maps) open, through spell 16, the PD2R id of the PD2 map paired in
        phase0-tables.md section 2, at the misc tier; tier 0 only on a reserved level (LevelType 0, C3)."""
        table, types, expected = tiers(), level_types(), legacy_pairs()
        with (ROOT / "files" / "data" / "global" / "excel" / "misc.txt").open(encoding="latin-1", newline="") as f:
            misc = {r["code"]: r for r in csv.DictReader(f, delimiter="	")}
        self.assertEqual(sorted(expected), [f"m{n:02d}" for n in range(1, 26)])
        self.assertEqual(expected["m21"], 171)
        for code, level in expected.items():
            r = misc[code]
            self.assertEqual((r["pSpell"], int(r["len"])), ("16", level), code)
            tier = int(r["type"][1])
            self.assertEqual(table[level], 0 if types[level] == 0 else tier, f"{code} -> level {level}")


if __name__ == "__main__":
    unittest.main()

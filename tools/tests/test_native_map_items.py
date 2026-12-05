"""Every original PD2 map has one mXX item (#2373): its PD2 tier, its native level in len, its icon and name; maps on a reserved level wait."""
import json
import sys
import unittest
from pathlib import Path

import data_tables

# code: (PD2 tier type, PD2R level id of the map's first level, from docs/research/pd2-native-maps/phase0-tables.md section 2)
MAPS = {
    "m01": ("t1m", "185"),
    "m02": ("t2m", "182"),
    "m03": ("t1m", "178"),
    "m04": ("t1m", "180"),
    "m05": ("t2m", "188"),
    "m06": ("t1m", "177"),
    "m07": ("t3m", "176"),
    "m08": ("t2m", "174"),
    "m09": ("t3m", "172"),
    "m10": ("t2m", "196"),
    "m11": ("t3m", "179"),
    "m12": ("t3m", "184"),
    "m13": ("t1m", "175"),
    "m14": ("t3m", "208"),
    "m15": ("t2m", "186"),
    "m16": ("t1m", "192"),
    "m17": ("t2m", "173"),
    "m18": ("t3m", "181"),
    "m19": ("t3m", "219"),
    "m20": ("t1m", "191"),
    "m21": ("t2m", "171"),
    "m22": ("t3m", "193"),
    "m23": ("t1m", "183"),
    "m24": ("t1m", "187"),
    "m25": ("t2m", "211"),
    "m26": ("t1m", "221"),
    "m27": ("t3m", "209"),
    "m28": ("t2m", "222"),
    "m29": ("t2m", "223"),
    "m30": ("t4m", "189"),
    "m31": ("t4m", "194"),
    "m32": ("t4m", "206"),
    "m33": ("t5m", "197"),
    "m34": ("t5m", "202"),
    "m35": ("t5m", "204"),
    "m36": ("t5m", "210"),
    "m37": ("t5m", "201"),
    "m38": ("t5m", "213"),
    "m39": ("t5m", "215"),
    "m40": ("t5m", "218"),
}
RESERVED: set[int] = set()  # none since #2370 (the 16 levels on PD2-only level types open)

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pd2_table  # noqa: E402
PD2 = pd2_table.pd2_excel()  # None only where no PD2 data is set up; an emptied extract fails (#2858)


class NativeMapItems(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.misc = {r["code"]: r for r in data_tables.rows("misc")}
        self.levels = {r["Id"]: r for r in data_tables.rows("levels")}

    def test_each_map_has_its_row_tier_level_and_icon(self):
        hd = {k: v["asset"] for e in json.loads(data_tables.text("hd/items/items.json")) for k, v in e.items()}
        icons = []
        for code, (typ, level) in MAPS.items():
            r = self.misc[code]
            self.assertEqual((r["type"], r["len"], r["pSpell"], r["namestr"]), (typ, level, "16", code), code)
            self.assertIn(level, self.levels, code)
            self.assertEqual(hd[code], "pd2/" + r["invfile"], code)
            icons.append(r["invfile"])
        self.assertEqual(len(set(icons)), len(icons))
        self.assertEqual(len([c for c in self.misc if c[:1] == "m" and c[1:].isdigit()]), len(MAPS))

    def test_each_map_carries_its_exc_tier_in_type2(self):
        itypes = {r["Code"] for r in data_tables.rows("itemtypes")}
        for code, (typ, _) in MAPS.items():
            self.assertEqual(self.misc[code]["type2"], typ + "e", code)
            self.assertIn(typ + "e", itypes, code)

    @unittest.skipUnless(PD2, "trusted-tier: needs the PD2 data")
    def test_type2_matches_the_paired_pd2_map_per_tier(self):
        misc = next(p for p in PD2.iterdir() if p.name.lower() == "misc.txt")  # PD2 extracts differ in case
        with open(misc, encoding="latin-1") as f:
            head, *rows = [ln.split(chr(9)) for ln in f.read().splitlines()]
        pd2 = {r[head.index("code")]: r[head.index("type2")] for r in rows}
        # one pair per tier (phase0-tables.md section 2): m04/t22 T1, m21/t16 T2, m09/t23 T3, m30/t42 T4, m33/t51 T5
        for ours, theirs in {"m04": "t22", "m21": "t16", "m09": "t23", "m30": "t42", "m33": "t51"}.items():
            self.assertEqual(self.misc[ours]["type2"], pd2[theirs], ours)

    def test_a_map_on_a_reserved_level_neither_drops_nor_opens(self):
        for code, (_, level) in MAPS.items():
            r = self.misc[code]
            if int(level) in RESERVED and int(code[1:]) > 25:  # m01-m25 stay as Cartographer serves them; the native runtime refuses a reserved level itself
                self.assertEqual((r["spawnable"], r["useable"]), ("0", "0"), code)
            else:
                self.assertEqual(r["useable"], "1", code)

    def test_item_names_exist_in_both_string_sets(self):
        for sub in ("strings", "strings-legacy"):
            s = {e["Key"] for e in json.loads(data_tables.text(f"local/lng/{sub}/item-names.json").encode("latin-1").decode("utf-8-sig"))}
            self.assertLessEqual(set(MAPS), s, sub)


if __name__ == "__main__":
    unittest.main()

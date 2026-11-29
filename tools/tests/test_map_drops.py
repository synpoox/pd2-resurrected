"""Map drops (#1307, #2376): PD2's Map Tier / T1-T3 Map Drop treasure classes over the native mXX maps of each misc tier; maps stack to 50 (a core-rules hook merges only normal maps with equal stats, #1326)."""
import unittest

import data_tables

TIERS = {"t1m": "Map Tier 1", "t2m": "Map Tier 2", "t3m": "Map Tier 3"}
RESERVED = ()  # none since #2370: every map level has its PD2 level type
DROPS = ("T1 Map Drop", "T2 Map Drop", "T3 Map Drop")


def cart_maps():
    lines = [ln.split("	") for ln in data_tables.text("global/excel/d2rloader/cartographer/maps.txt").splitlines() if ln.strip()]
    return [dict(zip(lines[0], ln)) for ln in lines[1:]]


class MapDrops(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.tc = {r["Treasure Class"]: r for r in data_tables.rows("treasureclassex")}

    def items(self, name):
        return [(r, r[f"Prob{n}"]) for r in [self.tc[name]] for n in range(1, 11) if r[f"Item{n}"]]

    def test_map_tier_classes_list_each_native_map_of_the_tier_once(self):
        levels = {r["Id"]: r for r in data_tables.rows("levels")}
        for typ, name in TIERS.items():
            want = sorted(r["code"] for r in data_tables.rows("misc")
                          if r["type"] == typ and r["code"] not in RESERVED and levels[r["len"]]["LevelType"] != "0")
            got = sorted(self.tc[name][f"Item{n}"] for n in range(1, 11) if self.tc[name][f"Item{n}"])
            assert want and got == want, name
            assert all(self.tc[name][f"Prob{n}"] == "1" for n in range(1, 11) if self.tc[name][f"Item{n}"]), name

    def test_t4_t5_maps_drop_from_no_class_but_open_by_cube(self):
        # PD2 s14's treasureclassex names no T4/T5 map; T4 dungeons roll from the t4me cube outputs (spawnable maps) and T5 maps are cube-made uniques (#2402)
        levels = {r["Id"]: r for r in data_tables.rows("levels")}
        maps = [r for r in data_tables.rows("misc") if r["type"] in ("t4m", "t5m") and r["code"] not in RESERVED and levels[r["len"]]["LevelType"] != "0"]
        assert {r["type"] for r in maps} == {"t4m", "t5m"}
        listed = {self.tc[n][f"Item{i}"] for n in self.tc for i in range(1, 11)}
        outs = {r["output"].strip(chr(34)) for r in data_tables.rows("cubemain")}
        for r in maps:
            assert r["code"] not in listed, r["code"]
            if r["type"] == "t4m":
                assert r["spawnable"] == "1" and "t4me,rar" in outs, r["code"]
            else:
                assert f"{r['code']},uni" in outs, r["code"]

    def test_odds_only_classes_are_back(self):
        for name in ("Unique Map Monsters", "Unique Map MapBoss", "Map Miniboss t3", "Corrupted Zone T1 Maps"):
            assert name in self.tc, name
        assert not self.items("Map Miniboss t3")  # its PD2 entries named classes PD2 never defines

    def test_drop_classes_use_pd2_weights(self):
        def w(name):
            r = self.tc[name]
            return [(r[f"Item{n}"], int(r[f"Prob{n}"])) for n in range(1, 11) if r[f"Item{n}"]]
        assert w("T1 Map Drop") == [("Map Tier 1", 66), ("Map Tier 2", 33)]
        assert w("T2 Map Drop") == [("Map Tier 1", 39), ("Map Tier 2", 40), ("Map Tier 3", 20)]
        assert w("T3 Map Drop") == [("Map Tier 1", 32), ("Map Tier 2", 33), ("Map Tier 3", 33)]

    def test_in_map_classes_call_the_tier_drop(self):
        for t, d in enumerate(DROPS, 1):
            r = self.tc[f"Map Good t{t}"]
            assert d in [r[f"Item{n}"] for n in range(1, 11)], r["Treasure Class"]
        for name, d in (("Map Boss T1", DROPS[0]), ("Map Boss T2", DROPS[1]), ("Map Boss T3", DROPS[2]), ("Map Boss T4", DROPS[2])):
            assert d in [self.tc[name][f"Item{n}"] for n in range(1, 11)], name

    def test_maps_stack_to_50(self):
        codes = {m["Item"] for m in cart_maps()}
        maps = [r for r in data_tables.rows("misc") if r["type"] in TIERS and r["code"] in codes]
        assert len(maps) == 25
        for r in maps:
            assert (r["stackable"], r["minstack"], r["maxstack"], r["spawnstack"]) == ("1", "1", "50", "1"), r["code"]

    def test_no_class_names_a_reserved_map(self):
        # #2362: a map item whose level is a reserved row (LevelType 0) opens nowhere natively, so no class may drop it
        levels = {r["Id"]: r for r in data_tables.rows("levels")}
        reserved = {r["code"] for r in data_tables.rows("misc")
                    if r["pSpell"] == "16" and (r["code"] in RESERVED or levels.get(r["len"], {}).get("LevelType", "0") == "0")}
        assert not reserved, sorted(reserved)  # #2370 gave the last 16 reserved levels their PD2 level types
        named = {(n, self.tc[n][f"Item{i}"]) for n in self.tc for i in range(1, 11) if self.tc[n][f"Item{i}"] in reserved}
        assert not named, sorted(named)


if __name__ == "__main__":
    unittest.main()

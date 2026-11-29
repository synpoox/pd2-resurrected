"""Map affixes (#1305): every cmap-family affix row names only properties that exist and only the map item types."""
import json
import re
import unittest
from pathlib import Path

import data_tables

MAP_TYPES = {"cmap", "t1m", "t2m", "t3m", "t4m"}
TABLES = ("magicprefix", "magicsuffix", "rareprefix", "raresuffix")

EXPECTED_ROLLING = {("magicprefix", n) for n in (
    "LargeMap Huge Colossal Strong Mighty Formidable Unhealthy Sickly Diseased".split())} | {
    ("magicsuffix", "of " + n) for n in (
        "Swiftness Quickness Velocity Health Vitality Vim Imbalance Inequality Uneveness "
        "Hindrance Aversion Permeability Cracking Crumbling Disintegration "
        "Fumbling Bumbling Blundering".split())}


def map_rows(table):
    """Rows with a map item type among itype1-7 (cmap, or a PD2 tier type t<n>m)."""
    for r in data_tables.rows(table):
        types = {r[f"itype{n}"] for n in range(1, 8) if r.get(f"itype{n}")}
        if types & MAP_TYPES or any(re.fullmatch(r"t\dm", t) for t in types):
            yield r, types


class MapAffixes(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)

    def test_rows_use_real_properties_and_map_types_only(self):
        props = {r["code"].lower() for r in data_tables.rows("properties")}
        seen = 0
        for table in TABLES:
            for r, types in map_rows(table):
                seen += 1
                name = f"{table}.{r.get('Name') or r.get('name')}"
                self.assertLessEqual(types, MAP_TYPES, name)
                for n in (1, 2, 3):
                    code = r.get(f"mod{n}code", "")
                    if code:
                        self.assertIn(code.lower(), props, f"{name} mod{n}code")
        self.assertGreater(seen, 50)

    def test_ported_affix_is_in_its_band(self):
        suffix = [(r, t) for r, t in map_rows("magicsuffix") if r["Name"] == "of Vim"]
        self.assertTrue(suffix)
        for _, types in suffix:
            self.assertEqual(types, {"t3m", "t4m"})  # PD2's third band (#2374)

    def test_rolling_set_is_the_expected_103(self):
        """spawnable 1, rare 1, frequency > 0: a dead pool (e.g. a lost `rare` flag) fails here."""
        rolling = {
            (t, r["Name"])
            for t in ("magicprefix", "magicsuffix")
            for r, types in map_rows(t)
            if types != {"cmap"}  # the tierless Cartographer placeholders roll too
            if r["spawnable"] == "1" and r["rare"] == "1" and int(r.get("frequency") or 0) > 0
        }
        self.assertEqual(len(rolling), 103)  # 27 from #1305 + 75 from #1309-#1313 + Splashing (#1310)
        self.assertLessEqual(EXPECTED_ROLLING, rolling)

    def test_splashing_rows_use_the_splash_mods(self):
        """#2374: the six Splashing rows carry PD2's map-mon-splash: param is proc_SplashDamage's skill id, max the splash level."""
        skill = next(r for r in data_tables.rows("skills") if r["skill"] == "proc_SplashDamage")
        rows = [r for t in ("magicprefix", "magicsuffix") for r in data_tables.rows(t) if r["Name"] == "Splashing"]
        got = sorted(
            (r["mod1code"], r["mod1param"], r["mod1min"], r["mod1max"], r["mod2code"], r["mod2min"], r["mod2max"],
             r["mod3code"], r["mod3min"], r["mod3max"], r["itype1"], r["itype2"], r["itype3"], r["spawnable"], r["rare"], r["frequency"])
            for r in rows
        )
        s = skill["*Id"]
        want = sorted([
            ("map-mon-splash", s, "100", "1", "map-glob-density", "8", "13", "map-play-mag-gold%", "5", "10", "t1m", "t2m", "", "1", "1", "20"),
            ("map-mon-splash", s, "100", "1", "map-glob-density", "18", "23", "map-play-mag-gold%", "20", "25", "t2m", "t3m", "", "1", "1", "20"),
            ("map-mon-splash", s, "100", "1", "map-glob-density", "23", "25", "map-play-mag-gold%", "35", "40", "t3m", "t4m", "", "1", "1", "20"),
            ("map-mon-splash", s, "150", "2", "map-glob-density", "16", "26", "map-play-mag-gold%", "10", "20", "t1m", "t2m", "", "1", "", "120"),
            ("map-mon-splash", s, "150", "2", "map-glob-density", "36", "46", "map-play-mag-gold%", "40", "50", "t2m", "t3m", "", "1", "", "120"),
            ("map-mon-splash", s, "150", "2", "map-glob-density", "46", "50", "map-play-mag-gold%", "70", "80", "t3m", "t4m", "", "1", "", "120"),
        ])
        self.assertEqual(got, want)

    def test_pd2_map_properties_and_unique_maps(self):
        """#2374: PD2's map mods are back on the affix and unique rows, and every code is a property on a real stat."""
        props = {r["code"]: r for r in data_tables.rows("properties")}
        stats = {r["Stat"] for r in data_tables.rows("itemstatcost")}
        for code, r in props.items():
            if code.startswith("map-"):
                self.assertLessEqual({r[f"stat{n}"] for n in range(1, 8) if r[f"stat{n}"]}, stats, code)
        for code in ("map-glob-density", "map-mon-hp%", "map-glob-add-mon-doll", "map-play-res-all", "map-force-event-l"):
            self.assertIn(code, props)
        mons = {r["Id"] for r in data_tables.rows("monstats")}
        self.assertIn("bonefetish6", mons)
        names = ["Zhar the Mad Map", "Warlord of Blood Map", "Fallen Gardens Map", "Imperial Palace Map",
                 "Outer Void Map", "Ureh City Map", "Djinns Domain Map", "Na-Krul's Abyss Map"]
        uniques = {r["index"]: r for r in data_tables.rows("uniqueitems")}
        for n, name in enumerate(names):
            r = uniques[name]
            reserved = name in ("Warlord of Blood Map", "Djinns Domain Map", "Na-Krul's Abyss Map")  # reserved level types (#2370)
            self.assertEqual((r["code"], r["spawnable"], r["disabled"]), (f"m{33 + n}", "0", "1") if reserved else (f"m{33 + n}", "1", ""), name)
            used = [r[f"prop{k}"] for k in range(1, 13) if r[f"prop{k}"]]
            self.assertGreaterEqual(len(used), 9, name)
            self.assertLessEqual(set(used), set(props), name)

    def test_statroutes_name_real_stats_tcs_and_monsters(self):
        """Each Param-needing mod stat (#1309-#1313) has one route naming a real stat and a real TC or monstats Id."""
        stats = {r["Stat"]: int(r["*ID"]) for r in data_tables.rows("itemstatcost")}
        tcs = {r["Treasure Class"] for r in data_tables.rows("treasureclassex")}
        mons = {r["Id"] for r in data_tables.rows("monstats")}
        routes = [r for r in data_tables.rows("d2rloader/cartographer/statroutes") if r["Target"] == "Behaviour"]
        fixed = [r for r in routes if r["Apply"] == "fixed_layout"]  # #2326: Param is a preset levels Id
        presets = {r["Id"] for r in data_tables.rows("levels") if r["DrlgType"] == "2"}
        self.assertEqual([(r["Stat"], r["Param"] in presets) for r in fixed], [("cartographer_map_fixed_layout", True)])
        routes = [r for r in routes if r not in fixed]
        self.assertEqual(len({r["Stat"] for r in routes}), 13)
        for r in routes:
            self.assertIn(r["Stat"], stats)
            if r["Apply"] == "drop_tc":
                self.assertIn(r["Param"], tcs)
            else:
                self.assertEqual(r["Apply"], "extra_groups")
                self.assertIn(r["Param"], mons)
        self.assertEqual(sorted(stats[r["Stat"]] for r in routes), list(range(637, 650)))

    def test_corruption_stats_hidden_from_panel(self):
        """The corrupted and corruptor marks route to None so the map panel's Players have list skips them (#1349)."""
        none = {r["Stat"] for r in data_tables.rows("d2rloader/cartographer/statroutes") if r["Target"] == "None"}
        self.assertEqual(none, {"corrupted", "corruptor"})
        self.assertLessEqual(none, {r["Stat"] for r in data_tables.rows("itemstatcost")})

    def test_spawnable_affix_names_have_text_in_hd_and_legacy(self):
        """A magic affix that can spawn (spawnable 1) needs its Name key with text in both string sets (#1384, #1395), or its name shows empty."""
        lng = Path(__file__).resolve().parents[2] / "files" / "data" / "local" / "lng"
        keys = {d: {e["Key"] for f in (lng / d).glob("*.json") for e in json.loads(f.read_text("utf-8-sig")) if e["enUS"]}
                for d in ("strings", "strings-legacy")}
        missing = sorted({f"{table}.{r['Name']} in {d}" for table in ("magicprefix", "magicsuffix")
                          for r in data_tables.rows(table) if r["Name"] and r["spawnable"] == "1"
                          for d, k in keys.items() if r["Name"] not in k})
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()

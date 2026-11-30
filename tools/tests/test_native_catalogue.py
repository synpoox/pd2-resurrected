"""#948 (lane A): the small verified native catalogue, its one pool and its deterministic table generation."""
import unittest
import csv
import json
from pathlib import Path

import data_tables

ROOT = Path(__file__).resolve().parents[2]
STRINGS = json.loads((ROOT / "merge/strings.json").read_text("utf-8"))


# maps whose native level is not built yet: none since #2370 (C3)
WAIT = set()


class NativeCatalogueTests(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)

    def test_every_map_item_is_complete_and_unique(self):
        codes = [f"m{n:02d}" for n in range(1, 26)]  # the legacy m01-m25; PD2's other maps (m26 up, #2373) are not these
        misc = {r["code"]: r for r in data_tables.rows("misc") if r["code"] in codes}
        names = {k for k, (_, f) in STRINGS["ids"].items() if f == "item-names.json" and k in STRINGS["texts"]}
        hd = {k for e in json.loads(data_tables.text("hd/items/items.json")) for k in e}
        assert len(set(codes)) == len(codes) == len(misc)
        for c in codes:  # the contracts' frozen consumer item: a cmap child (t1m-t3m), pSpell 16, useable, no belt
            s = misc[c]
            assert s["type"] in ("t1m", "t2m", "t3m") and (s["pSpell"], s["useable"], s["belt"], s["compactsave"]) == ("16", "0" if c in WAIT else "1", "0", "0")
            assert c in names and c in hd


    def test_native_properties_exist(self):
        props = {r["code"] for r in data_tables.rows("properties")}
        assert {"map-level", "mon-life", "mon-damage", "mon-speed", "map-density"} <= props

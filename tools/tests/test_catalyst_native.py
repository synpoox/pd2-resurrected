"""#953, #2375: the Catalyst Shard recipes are PD2's, one per tier (normal maps refused, then the layer-1 force-event marker)."""
import unittest

import data_tables


class CatalystNativeTests(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.ROWS = [r for r in data_tables.rows("cubemain") if r["description"].startswith(("T1 map + iwss", "T2 map + iwss", "T3 map + iwss"))]

    def test_each_tier_has_a_refusal_row_first_for_normal_maps(self):
        assert len(self.ROWS) == 6
        for n in (1, 2, 3):
            r = next(r for r in self.ROWS if r["input 1"] == f'"t{n}me,nor"')
            assert r["op"] == "30" and r["input 2"] == '"iwss,qty=1"'
            assert self.ROWS.index(r) + 3 == self.ROWS.index(next(x for x in self.ROWS if x["input 1"] == f'"t{n}me"'))

    def test_recipe_takes_one_map_of_the_tier_and_one_shard(self):
        for n in (1, 2, 3):
            r = next(r for r in self.ROWS if r["input 1"] == f'"t{n}me"')
            assert (r["input 2"], r["numinputs"], r["output"], r["op"]) == ('"iwss,qty=1"', "2", "useitem", "")
            # PD2 has map-force-event 63; the port needs the layer-1 marker that map_events.cpp reads (event_link.h)
            assert (r["mod 1"], r["mod 1 param"], r["mod 1 min"], r["mod 1 max"]) == ("map-force-event-l", "1", "63", "63")

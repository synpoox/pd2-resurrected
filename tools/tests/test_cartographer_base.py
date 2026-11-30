"""The port's added ids stay gapless (docs/cartographer/contracts.md); Cartographer's maps.txt and slots.txt are gone (#2377)."""
import unittest
from pathlib import Path

import data_tables

ROOT = Path(__file__).resolve().parents[2]

def ids(table_name, plus=None):
    """Ids of the list's lines: all, or only the port's `+` lines (plus=True) or only PD2/D2R rows (plus=False)."""
    out = []
    for line in (ROOT / "merge" / f"ids-{table_name}.tsv").read_text().splitlines():
        if line and not line.startswith("# ") and (plus is None or line.startswith("+") == plus):
            n = line.split("	")[1]
            if n != "-":
                out.append(int(n))
    return out


class CartographerBaseTests(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)

    def test_ids_are_gapless(self):
        for t in ("levels", "itemstatcost", "itemtypes", "magicprefix", "magicsuffix", "rareprefix", "raresuffix"):
            added = ids(t, plus=True)
            first = 138 if t == "levels" else max(ids(t, plus=False)) + 1  # levels: D2R's own rows end at 137, which the list does not name (#1231)
            assert added == list(range(first, first + len(added))), t



    def test_hell_good_pool_is_t1_maps(self):  # #1307: Hell drops are PD2's T1 pool; Horazon drops from the Map Tier pools too (#2362)
        sets = [r for r in data_tables.rows("treasureclassex") if r["Item9"] in ("m01", "Map Tier 1")]
        assert [r["Treasure Class"] for r in sets] == [f"Act {a} (H) Good" for a in range(1, 6)] and all(r["Item9"] == "Map Tier 1" for r in sets)

"""Act 5 monpreset (#2491): the 2.5D map DS1s keep PD2's monster preset ids, so each act-5 id must name PD2's row.
The engine reads a DS1 monster through the monpreset rows of the DS1's own act (its header), so acts 1-4 keep theirs."""
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import data_tables

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_levels  # noqa: E402
import pd2_table  # noqa: E402
from test_native_unique import ROOT

# PD2 s14-alliance's raw MonPreset, act 5 rows 51-70: the rows D2R lacks (its own 51-56 now sit at 71-76)
PD2_ACT5_TAIL = ["BastionBoss", "ThroneBoss", "SiegeBoss", "IceBoss", "CanyonBoss", "westmarchMapBoss", "AshenBoss",
                 "DemonRoadBoss", "place_nothing", "lesserhydra1", "lesserhydra2", "lesserhydra3", "monhydra1", "monhydra2",
                 "monhydra3", "dcloneskmage_fire", "dcloneskmage_ltng", "dcloneskmage_cold", "dcloneskmage_pois",
                 "place_nothing"]
D2R_ACT5_OWN = ["place_nothing"] * 5 + ["horse"]   # D2R's act 5 rows 51-56; no stock DS1 places them


def ds1_monsters(path):
    """A version-18 DS1's act and monster preset ids."""
    data = path.read_bytes()
    ver, w, h, act, tag, files = struct.unpack_from("<6i", data)
    assert ver == 18, (path.name, ver)
    pos = 24
    for _ in range(files):
        pos = data.index(b"\0", pos) + 1
    walls, floors = struct.unpack_from("<2i", data, pos)
    pos += 8 + (walls * 2 + floors + 1 + (tag in (1, 2))) * (w + 1) * (h + 1) * 4
    count = struct.unpack_from("<i", data, pos)[0]
    return act, [struct.unpack_from("<2i", data, pos + 4 + i * 20)[1] for i in range(count)
                 if struct.unpack_from("<i", data, pos + 4 + i * 20)[0] == 1]


def act5(rows):
    return [r["Place"] for r in rows if r["Act"] == "5"]


class Act5MonPreset(unittest.TestCase):
    def setUp(self):
        data_tables.need(self)
        self.ours = act5(data_tables.rows("monpreset"))

    def test_pd2_rows_sit_at_pd2_ids(self):
        self.assertEqual(self.ours[51:71], PD2_ACT5_TAIL)
        self.assertEqual(self.ours[71:], D2R_ACT5_OWN)

    def test_every_act5_map_preset_is_pd2s_row(self):
        s14 = Path(os.environ.get("PD2R_S14") or ROOT.parent / "pd2-data/s14-alliance")
        raw = s14 / "data/global/excel/MonPreset.txt"
        if raw.is_file():
            lines = raw.read_text("latin-1").splitlines()
            head = lines[0].split("\t")
            pd2 = act5(dict(zip(head, ln.split("\t"))) for ln in lines[1:] if ln.strip())
            self.assertEqual(pd2[51:], PD2_ACT5_TAIL)
        else:
            pd2 = self.ours[:51] + PD2_ACT5_TAIL   # rows 0-50 are the same in both games
        checked = 0
        for p in sorted((data_tables.DATA / "global/tiles/pd2r25d").glob("*.ds1")):
            act, ids = ds1_monsters(p)
            if act != 4:
                continue
            for i in ids:
                with self.subTest(ds1=p.name, id=i):
                    self.assertEqual(self.ours[i], pd2[i])
                checked += i >= 51
        self.assertGreater(checked, 40)

    def test_reimport_reproduces_monpreset(self):
        """The import's monpreset step writes the merged file byte for byte (#2496)."""
        excel, d2r = pd2_table.pd2_excel(ROOT), pd2_table.D2R_DATA
        pd2 = excel and excel.parents[1]
        if not (excel and (d2r / "global/excel").is_dir()):
            self.skipTest("trusted-tier: needs pd2-data and D2R's stock tables")
        with tempfile.TemporaryDirectory() as out:
            pd2_levels.apply_monpreset(ROOT / "merge/ids-monpreset.tsv", pd2, d2r, Path(out))
            got = next(Path(out).rglob("monpreset.txt")).read_bytes()
        self.assertEqual(got, (data_tables.DATA / "global/excel/monpreset.txt").read_bytes())


class Act5ImportFixture(unittest.TestCase):
    """The real seed and import (pd2_merge's --seed-ids, then its ids-monpreset.tsv rule) on invented tables shaped like
    act 5's (51 shared rows, D2R's own six after them): PD2's rows must keep PD2's ids, not land 6 rows later (#2509)."""

    def test_seed_then_import_keeps_pd2_ids(self):
        shared = [f"shared{i}" for i in range(pd2_levels.MONPRESET_VANILLA["5"])]
        pd2_rows = ["NewBoss", "NewBoss", "place_nothing"]   # a repeat Place too, so seeding names it NewBoss#2
        d2r_own = [f"d2rown{i}" for i in range(6)]
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for game, places in (("pd2", ["gheed"] + [f"5\t{p}" for p in shared + pd2_rows]),
                                 ("d2r", ["gheed"] + [f"5\t{p}" for p in shared + d2r_own])):
                excel = tmp / game / "global/excel"
                excel.mkdir(parents=True)
                (excel / "monpreset.txt").write_bytes(("Act\tPlace\r\n1\t" + "\r\n".join(places) + "\r\n").encode())
            (tmp / "merge").mkdir()
            self.assertEqual(pd2_levels.seed_list(tmp / "merge", tmp / "pd2", tmp / "d2r"), 1 + 51 + 3)
            pd2_levels.apply_monpreset(tmp / "merge/ids-monpreset.tsv", tmp / "pd2", tmp / "d2r", tmp / "out")
            out = (tmp / "out/global/excel/monpreset.txt").read_text("latin-1").splitlines()
        got = [ln.split("	")[1] for ln in out[1:] if ln.startswith("5	")]
        self.assertEqual(got, shared + pd2_rows + d2r_own)   # a PD2 DS1's act-5 id i names PD2's row i


if __name__ == "__main__":
    unittest.main()

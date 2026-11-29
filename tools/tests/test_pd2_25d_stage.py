"""pd2_25d_stage (#2321) on synthetic inputs: missing inputs fail clearly, and the LOD check keeps unrelated models."""
import argparse
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_stage as S  # noqa: E402


def table(models):
    """A model_lod_desc.bin: models = [(key, bound, [[mesh tag, ...] per LOD])], sorted by key."""
    n1 = len(models)
    n2 = sum(len(m[2]) for m in models)
    n3 = sum(len(lod) for m in models for lod in m[2])
    a1, a2 = 24, 24 + n1 * 44
    a3 = a2 + n2 * 12
    head = struct.pack("<6i", n1, a1 - 4, n2, a2 - 12, n3, a3 - 20)
    e1, e2, e3 = bytearray(), bytearray(), bytearray()
    for i, (key, b, lods) in enumerate(models):
        at = a1 + i * 44
        first_lod = a2 + len(e2)
        e1 += struct.pack("<I6fB3xIII", key, -b, -b, -b, b, b, b, (1 << len(lods)) - 1 << 1, len(lods),
                          first_lod - (at + 36), 32)
        for lod in lods:
            p = a2 + len(e2)
            e2 += struct.pack("<B3xII", 0, len(lod), a3 + len(e3) - (p + 8))
            for tag in lod:
                e3 += struct.pack("<6fIHH", -1, -1, -1, 1, 1, tag, 1, 1, 0x20)
    return head + bytes(e1 + e2 + e3)


class LodCheckTests(unittest.TestCase):
    BASE = [(10, 1.0, [[1], [2]]), (20, 2.0, [[3]])]

    def test_an_added_model_keeps_the_others(self):
        merged = table(self.BASE[:1] + [(15, 5.0, [[9]])] + self.BASE[1:])
        self.assertEqual(S.lost_entries(table(self.BASE), merged), [])

    def test_a_changed_or_dropped_model_is_reported(self):
        self.assertEqual(S.lost_entries(table(self.BASE), table([(10, 1.0, [[1], [7]]), (20, 2.0, [[3]])])),
                         ["0000000a"])
        self.assertEqual(S.lost_entries(table(self.BASE), table(self.BASE[:1])), ["00000014"])
        self.assertEqual(S.lost_entries(table(self.BASE), table(self.BASE[:1]), {20}), [])

    @unittest.skipUnless(os.environ.get("PD2R_MXL"), "set PD2R_MXL to an MXL2012-D2R checkout")
    def test_mxl_merge_keeps_the_others(self):
        sys.path.insert(0, str(Path(os.environ["PD2R_MXL"]) / "tools"))
        import model_lod_desc
        donor, new = "data/hd/a/donor.model", "data/hd/b/new.model"
        fnv = model_lod_desc.fnv
        base = table(sorted([(fnv(donor), 1.0, [[1]]), (fnv("data/hd/c/other.model"), 2.0, [[2], [3]])]))
        merged = model_lod_desc.add(base, {new: donor}, {new: ((0, 0, 0), (4, 4, 4))})
        self.assertEqual(S.lost_entries(base, merged, {fnv(new)}), [])
        self.assertIn(fnv(new), S.lod_entries(merged))


LOCAL = ("PD2R_MXL", "PD2R_DHC", "PD2R_S14", "PD2R_D2R_EXTRACT")


@unittest.skipUnless(all(os.environ.get(k) for k in LOCAL), "set " + ", ".join(LOCAL) + " to the local inputs")
class DeterministicBuildTests(unittest.TestCase):
    """PD2R_S14: pd2-data/s14-alliance with extract/pd2maps (MXL mpq_extract.py); PD2R_D2R_EXTRACT: D2R 93847 extract."""

    def test_two_clean_builds_match(self):
        s14, d2r = Path(os.environ["PD2R_S14"]), Path(os.environ["PD2R_D2R_EXTRACT"])
        tiles = d2r / "data/global/tiles"
        dt1 = [f"act4/{p}.dt1" for p in ("fort/plaza", "fort/interior", "fort/exterior", "fort/foregate", "mesa/floor",
                                          "mesa/inv_wall", "mesa/stairs")]
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            runs = []
            for n in (1, 2):
                out = Path(tmp) / f"out{n}"
                argv = ["build", "--mxl", os.environ["PD2R_MXL"], "--dhc", os.environ["PD2R_DHC"],
                        "--ds1", str(s14 / "extract/pd2maps/data/global/tiles/expansion/map/UberDiabloLvl.ds1"),
                        *[x for r in dt1 for x in ("--dt1", f"{r}={tiles / r}")],
                        "--palette", str(d2r / "data/global/palette/act4/pal.dat"), "--act", "4", "--biome", "act4_fort",
                        "--name", "pd2r25d/expansion/map/uberdiablolvl.ds1", "--excel", str(s14 / "data/global/excel"),
                        "--d2r", str(d2r), "--lod-base", str(repo / "files/data/hd/model_lod_desc.bin"),
                        "--clear-objects", "--out", str(out)]
                self.assertEqual(S.main(argv), 0)
                files = {p.relative_to(out).as_posix(): S.sha(p) for p in sorted(out.rglob("*")) if p.is_file()}
                runs.append(((out / "manifest.json").read_bytes(), files))
            self.assertEqual(runs[0][0], runs[1][0])
            self.assertEqual(runs[0][1], runs[1][1])
            manifest = json.loads(runs[0][0])
            self.assertEqual({k: v for k, v in runs[0][1].items() if k != "manifest.json"}, manifest["outputs"])
            self.assertEqual(manifest["audit"]["base_entries_kept"] + manifest["audit"]["models"],
                             manifest["audit"]["lod_entries"])


class InputTests(unittest.TestCase):
    def args(self, root, **kw):
        a = dict(mxl=root / "mxl", dhc=root / "dhc", ds1=root / "m.ds1", dt1=["act4/fort/plaza.dt1=" + str(root / "p.dt1")],
                 palette=root / "pal.dat", act=4, excel=root / "excel", d2r=root / "d2r", lod_base=root / "lod.bin",
                 name="pd2r25d/x.ds1")
        a.update(kw)
        return argparse.Namespace(**a)

    def layout(self, root):
        files = ["mxl/tools/sprite_scene.py", "dhc/compiler/legacy/ds1.py", "m.ds1", "p.dt1", "pal.dat", "lod.bin",
                 "d2r/filelist.txt", "d2r/data/hd/model_lod_desc.bin", "d2r/data/global/excel/objpreset.txt",
                 *[f"excel/{t}" for t in ("Levels.txt", "LvlPrest.txt", "LvlTypes.txt", "MonStats.txt", "MonPreset.txt",
                                          "objects.txt", "LvlMaze.txt")],
                 *[f"d2r/{S.DONOR}_lod{n}.model" for n in range(5)]]
        for f in files:
            (root / f).parent.mkdir(parents=True, exist_ok=True)
            (root / f).write_bytes(b"x")
        (root / "d2r/data/global/palette/act4").mkdir(parents=True)
        (root / "d2r/data/global/palette/act4/pal.dat").write_bytes(b"x")

    def test_complete_inputs_pass_and_are_hashed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.layout(root)
            roles = S.check_inputs(self.args(root))
            self.assertIn("dt1:act4/fort/plaza.dt1", roles)
            self.assertEqual(roles["ds1"], S.sha(root / "m.ds1"))

    def test_each_missing_input_is_named(self):
        cases = [("d2r/filelist.txt", "filelist.txt"), (f"d2r/{S.DONOR}_lod3.model", "_lod3"), ("p.dt1", "--dt1"),
                 ("lod.bin", "--lod-base"), ("excel/LvlPrest.txt", "lvlprest.txt"), ("mxl/tools/sprite_scene.py", "--mxl")]
        for rel, word in cases:
            with self.subTest(rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.layout(root)
                (root / rel).unlink()
                with self.assertRaisesRegex(SystemExit, word.replace(".", r"\.")):
                    S.check_inputs(self.args(root))

    def test_a_wrong_palette_or_a_casc_name_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.layout(root)
            (root / "pal.dat").write_bytes(b"y")
            with self.assertRaisesRegex(SystemExit, "palette"):
                S.check_inputs(self.args(root))
            (root / "pal.dat").write_bytes(b"x")
            (root / "d2r/filelist.txt").write_text("data:data/global/tiles/pd2r25d/x.ds1\n")
            with self.assertRaisesRegex(SystemExit, "CASC"):
                S.check_inputs(self.args(root))
            with self.assertRaisesRegex(SystemExit, "REL=FILE"):
                S.check_inputs(self.args(root, name="other.ds1", dt1=["nofile"]))


class HiddenTileTests(unittest.TestCase):
    def test_hidden_cells_are_not_drawn(self):
        class Wall:
            def __init__(self, tiles):
                self.tiles = tiles

        class Ir:
            floors = [[0x80000000 | 0x01207001, 0x00107001]]
            walls = [Wall([0x00a00001, 0x80a00001])]

        class Codec:  # stands in for ds1-hd-compiler's decode/encode
            @staticmethod
            def decode(_data):
                return Ir()

            @staticmethod
            def encode(ir):
                return json.dumps([ir.floors, [w.tiles for w in ir.walls]]).encode()

        data, n = S.drawn_only(b"", Codec)
        self.assertEqual(n, 2)
        self.assertEqual(json.loads(data), [[[0, 0x00107001]], [[0x00a00001, 0]]])


if __name__ == "__main__":
    unittest.main()

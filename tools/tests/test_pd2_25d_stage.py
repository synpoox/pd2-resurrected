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


def ds1(objects, version=18, files=("a.dt1",), w=2, h=1, walls=1, floors=2, tag=0):
    """A DS1 with `objects` objects: header, the tile layers zeroed, then the object list (ds1-hd-compiler layout)."""
    head = struct.pack("<3i", version, w, h) + (struct.pack("<i", 2) if version >= 8 else b"")
    head += struct.pack("<i", tag) if version >= 10 else b""
    head += struct.pack("<i", len(files)) + b"".join(f.encode() + b"\0" for f in files) if version >= 3 else b""
    head += bytes(8) if 9 <= version <= 13 else b""
    head += struct.pack("<i", walls) + (struct.pack("<i", floors) if version >= 16 else b"") if version >= 4 else b""
    layers = 2 * walls + (floors if version >= 16 else 1) + 1 + (version >= 10 and tag in (1, 2)) if version >= 4 else 5
    return head + bytes(4 * (w + 1) * (h + 1) * layers) + struct.pack("<i", objects) + bytes(20 * objects)


TILES = Path(__file__).resolve().parents[2] / "files/data/global/tiles"
SHIPPED = sorted((TILES / "pd2r25d").rglob("*.ds1"))
# PD2's object kinds per shipped DS1 (type 1 monster preset, 2 object preset): 1/66 the boss, 2/10 the waypoint
PD2_OBJECTS = json.loads((Path(__file__).resolve().parent / "fixtures/pd2_25d_objects.json").read_text("utf-8"))


def kinds(c) -> dict:
    return {f"{t}/{i}": n for (t, i), n in sorted(c.items())}


class ObjectTests(unittest.TestCase):
    """#2416: a 2.5D DS1 keeps every object of its PD2 source."""

    def test_the_reader_reads_past_every_header_shape(self):
        for v in (3, 8, 12, 13, 15, 16, 17, 18):
            for tag in (0, 1, 2):
                c = S.ds1_objects(ds1(7, version=v, tag=tag, files=("x.dt1", "yy.dt1")))
                self.assertEqual(c, {(0, 0): 7}, (v, tag))

    def test_a_lost_object_fails_the_build(self):
        with self.assertRaises(S.StageError):
            S.check_objects("pd2r25d/x.ds1", ds1(0), ds1(309))
        self.assertEqual(S.check_objects("pd2r25d/x.ds1", ds1(309), ds1(309)), 309)

    def test_every_shipped_ds1_keeps_pd2s_objects(self):
        self.assertTrue(SHIPPED)
        self.assertEqual(sorted(PD2_OBJECTS), [f.relative_to(TILES).as_posix() for f in SHIPPED],
                         "every shipped 2.5D DS1 needs its PD2 row in fixtures/pd2_25d_objects.json")
        for f in SHIPPED:
            row, got = PD2_OBJECTS[f.relative_to(TILES).as_posix()], kinds(S.ds1_objects(f.read_bytes()))
            self.assertEqual(sum(row["kinds"].values()), row["objects"], f.name)
            for role, kind in row["required"].items():
                self.assertGreater(row["kinds"].get(kind, 0), 0, f"{f.name}: PD2's {role} {kind}")
                self.assertGreater(got.get(kind, 0), 0, f"{f.name} lost its {role} ({kind})")
            self.assertEqual(got, row["kinds"], f.name)

    @unittest.skipUnless(os.environ.get("PD2R_S14"), "set PD2R_S14 to pd2-data/s14-alliance (with extract/pd2maps)")
    def test_the_fixture_is_pd2s(self):
        maps = Path(os.environ["PD2R_S14"]) / "extract/pd2maps/data/global/tiles"
        for row in PD2_OBJECTS.values():
            self.assertEqual(kinds(S.ds1_objects((maps / row["source"]).read_bytes())), row["kinds"], row["source"])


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
                        "--out", str(out)]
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


class KeySpecularTests(unittest.TestCase):
    """#2342: the black ground and dark art reflected the stock key light (specularContribution 1.0) as a grey sheet."""

    def test_the_biome_gets_a_day_light_without_key_specular(self):
        def light(name, spec):
            return {"type": "Entity", "name": name, "components": [
                {"type": "DirectionalLightDefinitionComponent", "power": 25.0, "specularContribution": spec}]}
        with tempfile.TemporaryDirectory() as tmp:
            out, d2r = Path(tmp) / "out/data", Path(tmp) / "d2r"
            stock = [f"data/hd/env/vis/act4_fort_{t}.json" for t in ("day", "night")]
            vis = {"name": "act4_fort_day", "entities": [light("global_key_light", 1.0), light("player_key_light", 1.0)]}
            (d2r / "data/hd/env/vis").mkdir(parents=True)
            (d2r / stock[0]).write_text(json.dumps(vis), encoding="utf-8")
            biome = {"name": "mxl2012_classic_x", "dependencies": {"json": [{"path": p} for p in stock]},
                     "visualDataFilenames": [{"visualDataFilename": p} for p in stock]}
            (out / "hd/env/biome").mkdir(parents=True)
            (out / "hd/env/biome/mxl2012_classic_x.json").write_text(json.dumps(biome), encoding="utf-8")
            scene = Path(tmp) / "scene.json"
            scene.write_text(json.dumps({"biomeFilename": "data/hd/env/biome/mxl2012_classic_x.json"}), encoding="utf-8")
            rel = S.no_key_specular(out, d2r, scene)
            self.assertEqual(rel, "data/hd/env/vis/mxl2012_classic_x.json")
            got = json.loads((out / "hd/env/vis/mxl2012_classic_x.json").read_text("utf-8"))
            spec = {e["name"]: e["components"][0]["specularContribution"] for e in got["entities"]}
            self.assertEqual(spec, {"global_key_light": 0.0, "player_key_light": 1.0})
            b = json.loads((out / "hd/env/biome/mxl2012_classic_x.json").read_text("utf-8"))
            self.assertEqual({v["visualDataFilename"] for v in b["visualDataFilenames"]}, {rel})
            self.assertEqual(b["dependencies"]["json"], [{"path": rel}])


class ShipDt1Tests(unittest.TestCase):
    def test_only_mod_prefixed_tile_files_are_shipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "src.dt1"
            src.write_bytes(b"dt1")
            out = Path(tmp) / "data"
            got = S.ship_dt1([f"act2/palace/palace.dt1={src}", f"PD2R25D/PD2assets/DjinnFloor.dt1={src}"], out)
            self.assertEqual(got, ["pd2r25d/pd2assets/djinnfloor.dt1"])
            self.assertEqual((out / "global/tiles/pd2r25d/pd2assets/djinnfloor.dt1").read_bytes(), b"dt1")
            self.assertFalse((out / "global/tiles/act2").exists())


class LevelColumnsTests(unittest.TestCase):
    def test_an_act_v_test_row_draws_no_edges(self):
        """PD2 194 Imperial Boss Map (Act V, DrawEdges 1) crashed the warp at D2R+0x21D111 (#2350)."""
        imperial = {"Id": "194", "Act": "4", "DrawEdges": "1", "Pal": "4"}
        self.assertEqual(S.level_columns(imperial, ["Pal", "DrawEdges"]), {"Pal": "4", "DrawEdges": "0"})
        desert = {"Id": "194", "Act": "1", "DrawEdges": "1"}   # acts 1-3 have an edge tile: kept
        self.assertEqual(S.level_columns(desert, ["DrawEdges"]), {"DrawEdges": "1"})


if __name__ == "__main__":
    unittest.main()

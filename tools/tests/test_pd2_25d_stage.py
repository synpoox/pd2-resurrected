"""pd2_25d_stage (#2321) on synthetic inputs: missing inputs fail clearly, and the LOD check keeps unrelated models."""
import argparse
import json
import os
import struct
import sys
import tempfile
import textwrap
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

    @unittest.skipUnless(os.environ.get("PD2R_MXL"), "trusted-tier: set PD2R_MXL to an MXL2012-D2R checkout")
    def test_mxl_merge_keeps_the_others(self):
        sys.path.insert(0, str(Path(os.environ["PD2R_MXL"]) / "tools"))
        import model_lod_desc
        donor, new = "data/hd/a/donor.model", "data/hd/b/new.model"
        fnv = model_lod_desc.fnv
        base = table(sorted([(fnv(donor), 1.0, [[1]]), (fnv("data/hd/c/other.model"), 2.0, [[2], [3]])]))
        merged = model_lod_desc.add(base, {new: donor}, {new: ((0, 0, 0), (4, 4, 4))})
        self.assertEqual(S.lost_entries(base, merged, {fnv(new)}), [])
        self.assertIn(fnv(new), S.lod_entries(merged))


LOCAL = ("PD2R_MXL", "PD2R_S14", "PD2R_D2R_EXTRACT")


@unittest.skipUnless(all(os.environ.get(k) for k in LOCAL), "trusted-tier: set " + ", ".join(LOCAL) + " to the local inputs")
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
                argv = ["build", "--mxl", os.environ["PD2R_MXL"],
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
        a = dict(mxl=root / "mxl", ds1=root / "m.ds1", dt1=["act4/fort/plaza.dt1=" + str(root / "p.dt1")],
                 palette=root / "pal.dat", act=4, excel=root / "excel", d2r=root / "d2r", lod_base=root / "lod.bin",
                 name="pd2r25d/x.ds1")
        a.update(kw)
        return argparse.Namespace(**a)

    def layout(self, root):
        files = ["mxl/tools/sprite_scene.py", "mxl/tools/ds1_remap.py", "m.ds1", "p.dt1", "pal.dat", "lod.bin",
                 "d2r/filelist.txt", "d2r/data/hd/model_lod_desc.bin", "d2r/data/global/excel/objpreset.txt",
                 *[f"excel/{t}" for t in ("Levels.txt", "LvlPrest.txt", "LvlTypes.txt", "MonStats.txt", "MonPreset.txt",
                                          "objects.txt", "LvlMaze.txt")],
                 *[f"d2r/{d}_lod{n}.model" for d in (S.DONOR, S.FOG_DONOR) for n in range(5)], f"d2r/{S.FOG_DCC}"]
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

    def test_each_staged_table_is_hashed(self):
        for rel in ("excel/MonPreset.txt", "d2r/data/global/excel/objpreset.txt"):   # the mod's and D2R's preset tables
            with self.subTest(rel), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.layout(root)
                before = S.check_inputs(self.args(root))
                (root / rel).write_bytes(b"changed")
                self.assertNotEqual(S.check_inputs(self.args(root)), before)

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


class RevisionTests(unittest.TestCase):
    """#2623: the manifest's MXL commit is MXL's, never that of a repository its copy sits in."""

    def git(self, repo, *args):
        import subprocess
        return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()

    def test_a_copy_inside_another_repository_names_its_own_commit_or_none(self):
        with tempfile.TemporaryDirectory() as tmp:
            outer = Path(tmp) / "outer"
            (outer / "copy/tools").mkdir(parents=True)
            self.git(outer, "init", "-q")
            self.git(outer, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "x")
            copy = outer / "copy"
            self.assertEqual(S.mxl_rev(copy), "unknown")   # the enclosing repository's HEAD is not MXL's
            (copy / S.REV_FILE).write_text("a" * 40)
            self.assertEqual(S.mxl_rev(copy), "a" * 40)
            self.assertEqual(S.mxl_rev(outer), self.git(outer, "rev-parse", "HEAD"))   # a checkout of its own

    def test_the_downloaded_zip_names_its_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            rev = "71a840313da4530f2bc4bf92b6513706fcf2364d"
            (Path(tmp) / ".done").write_text(f"https://codeload.github.com/Nugwa628/mxl2012-d2r/zip/{rev}")
            self.assertEqual(S.mxl_rev(tmp), rev)


class HiddenTileTests(unittest.TestCase):
    def test_hidden_cells_are_not_drawn(self):
        cells = [0x00a00001, 0x80a00001, 0x80000005, 0x00000005, 0x80000000 | 0x01207001, 0x00107001, 0x80000000, 0]

        class Ds1:  # stands in for MXL ds1_remap.Ds1: 2x1 cells, 1 wall layer (+ orientation), 1 floor, shadow, 8 header bytes
            width, height, walls, floors, layers_at = 2, 1, 1, 1, 8

            def __init__(self, data):
                self.data = data

            def cells(self, i):
                return struct.unpack_from("<2I", self.data, 8 + i * 8)

        data, n = S.drawn_only(b"HEADER!!" + struct.pack("<8I", *cells) + b"tail", Ds1)
        self.assertEqual(n, 2)  # the wall and the floor; the orientation and shadow layers keep their high bit
        self.assertEqual(data, b"HEADER!!" + struct.pack("<8I", 0x00a00001, 0, 0x80000005, 5, 0, 0x00107001,
                                                         0x80000000, 0) + b"tail")

        # #2941: D2Common hides a floor of style 30, sequence byte 0 or 1 (Horazon's Memory's void); not a wall, not 30/2
        cells = [0x01e00101, 0, 0, 0, 0x01e00101, 0x01e00201, 0, 0]
        data, n = S.drawn_only(b"HEADER!!" + struct.pack("<8I", *cells) + b"tail", Ds1)
        self.assertEqual(n, 1)
        self.assertEqual(data, b"HEADER!!" + struct.pack("<8I", 0x01e00101, 0, 0, 0, 0, 0x01e00201, 0, 0) + b"tail")
        self.assertTrue(S.hidden_floor(0x01e00001))
        self.assertFalse(S.hidden_floor(0x01e04101))   # the engine reads the whole byte: 0x41 is not 1

    def test_a_floor_atlas_over_the_4x_limits_is_cut_into_atlases_that_fit(self):
        # #3082: Poisoned Well's 8-bit keys make MXL pick 4096 x 4096 (16384 wide at 4x); a map that fits is untouched
        import types
        import numpy as np

        def pack(sizes, width, pad):   # MXL walls_sprite.pack
            x = y = shelf = 0
            places = {}
            for k in sorted(sizes, key=lambda k: (-sizes[k][1], -sizes[k][0], k)):
                w, h = sizes[k][0] + 2 * pad, sizes[k][1] + 2 * pad
                if x + w > width:
                    x, y, shelf = 0, y + shelf, 0
                places[k] = (x + pad, y + pad)
                x, shelf = x + w, max(shelf, h)
            return places, y + shelf

        ws = types.SimpleNamespace(PAD=4, pack=pack, bleed=lambda a: a,
                                   rect_of=lambda px: (min(p[0] for p in px), min(p[1] for p in px),
                                                       max(p[0] for p in px) + 1, max(p[1] for p in px) + 1))
        pal = np.zeros((256, 4), np.uint8)
        pal[:, 0] = np.arange(256)
        pixels = {(0, 1, i, 0): [(0, 0, 1 + i % 200), (159, 78, 1 + i % 200)] for i in range(700)}
        fits = (np.zeros((4096, 2048, 4), np.uint8), {}, {})
        ss = types.SimpleNamespace(ws=ws, MIN_SIDE=64, make_atlas=lambda px, p: fits)
        self.assertIs(S.floor_atlases(ss, pixels, pal)[0], fits)
        ss.make_atlas = lambda px, p: (np.zeros((4096, 4096, 4), np.uint8), {}, {})
        atlases = S.floor_atlases(ss, pixels, pal)
        self.assertEqual(len(atlases), 2)
        seen = set()
        for rgba, places, rects in atlases:
            self.assertEqual(rgba.shape[1], S.FLOOR_FIT[0])
            self.assertLessEqual(rgba.shape[0], S.FLOOR_FIT[1])
            for k, (x, y) in places.items():
                self.assertEqual(rgba[y, x, 0], pixels[k][0][2])   # each picture lands at its place
                self.assertEqual(rgba[y + 78, x + 159, 0], pixels[k][1][2])
            self.assertEqual(set(places), set(rects))
            seen |= set(places)
        self.assertEqual(seen, set(pixels))

    def test_cell_key_reads_the_whole_sequence_byte(self):
        # #3082: Poisoned Well's bridge 0/59/200 is not 0/59/8 (sequence & 63, a sparse plank-gap tile); bits 16-19 and
        # 26-31 are not part of the key
        self.assertEqual(S.cell_key(0x03b0c801), (59, 200))
        self.assertEqual(S.cell_key(0x83bfc801 | 0x7c000000), (59, 200))
        self.assertEqual(S.cell_key(0x00a00305), (10, 3))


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
            biome = {"name": "pd2r25d_x", "dependencies": {"json": [{"path": p} for p in stock]},
                     "visualDataFilenames": [{"visualDataFilename": p} for p in stock]}
            (out / "hd/env/biome").mkdir(parents=True)
            (out / "hd/env/biome/pd2r25d_x.json").write_text(json.dumps(biome), encoding="utf-8")
            scene = Path(tmp) / "scene.json"
            scene.write_text(json.dumps({"biomeFilename": "data/hd/env/biome/pd2r25d_x.json"}), encoding="utf-8")
            rel = S.no_key_specular(out, d2r, scene)
            self.assertEqual(rel, "data/hd/env/vis/pd2r25d_x.json")
            got = json.loads((out / "hd/env/vis/pd2r25d_x.json").read_text("utf-8"))
            spec = {e["name"]: e["components"][0]["specularContribution"] for e in got["entities"]}
            self.assertEqual(spec, {"global_key_light": 0.0, "player_key_light": 1.0})
            b = json.loads((out / "hd/env/biome/pd2r25d_x.json").read_text("utf-8"))
            self.assertEqual({v["visualDataFilename"] for v in b["visualDataFilenames"]}, {rel})
            self.assertEqual(b["dependencies"]["json"], [{"path": rel}])


class LowerLiftTests(unittest.TestCase):
    """#2952: one slope for every lower wall, so of two cells' overlapping pixels the later row's is nearer the camera."""

    def test_the_later_row_is_higher_and_every_lift_between_ground_and_floor(self):
        for row, want in ((-80, S.LOWER_TOP), (0, S.LOWER_TOP), (S.LOWER_SPAN, S.LOWER_BOTTOM), (2000, S.LOWER_BOTTOM)):
            self.assertAlmostEqual(S.lower_lift(row), want)
        self.assertTrue(0 < S.LOWER_BOTTOM < S.LOWER_TOP < 0.04)   # black ground, floor art (MXL FLOOR_LIFT)
        for row in range(0, S.LOWER_SPAN - 40, 40):   # the same screen pixel: the earlier cell's 40 px per row lower
            self.assertGreater(S.lower_lift(row), S.lower_lift(row + 40))


class StackFlatTests(unittest.TestCase):
    """#2364: two wall layers' lower walls in one cell z-fight, so they are separated and verify's zfight finds none.
    #2952: the earlier ones sink (the last stays at the lift every other cell's lower wall has); a later roof is lifted."""

    @staticmethod
    def piece(name, model, x, z, y=0.0):
        return {"name": name, "components": [{"type": "TransformDefinitionComponent", "position": {"x": x, "y": y, "z": z}},
                                             {"type": "ModelDefinitionComponent", "filename": model}]}

    def test_a_zfight_pair_is_stacked_and_a_clean_scene_is_left_alone(self):
        import pd2_25d_light as L
        lower = "data/hd/env/model/pd2r25d/wallsprite/t/x-a2/lower_%d_0_1.model"
        wall = "data/hd/env/model/pd2r25d/wallsprite/t/x-a2/wall_1_0_1.model"
        roof = "data/hd/env/model/pd2r25d/wallsprite/t/x-a2/roof_15_0_1.model"
        doc = {"entities": [self.piece("mxt_17_8_0", lower % 17, 170.0, 80.0), self.piece("mxt_17_8_1", lower % 16, 170.0, 80.0),
                            self.piece("mxt_1_1_0", wall, 10.0, 10.0), self.piece("mxt_1_1_1", wall, 10.0, 10.0),
                            self.piece("mxt_2_2_0", lower % 16, 20.0, 20.0), self.piece("mxt_17_8_2", lower % 19, 170.0, 80.0),
                            self.piece("mxt_3_3_0", roof, 30.0, 30.0), self.piece("mxt_3_3_1", roof, 30.0, 30.0)]}
        def classes(d):
            return {c["filename"].lower(): L.model_class(c["filename"].lower()) for e in d["entities"]
                    for c in e["components"] if c.get("filename")}
        self.assertEqual(L.zfight(doc["entities"], classes(doc)),
                         [("mxt_17_8_0", "mxt_17_8_1"), ("mxt_17_8_0", "mxt_17_8_2"), ("mxt_3_3_0", "mxt_3_3_1")])
        with tempfile.TemporaryDirectory() as tmp:
            scene = Path(tmp) / "scene.json"
            scene.write_text(json.dumps(doc), encoding="utf-8")
            self.assertEqual(S.stack_flat(scene), 3)
            got = json.loads(scene.read_text("utf-8"))
            self.assertEqual(L.zfight(got["entities"], classes(got)), [])
            ys = [e["components"][0]["position"]["y"] for e in got["entities"]]
            sunk = [round(-n * S.LOWER_BOTTOM / 3, 6) for n in (2, 1)]   # a stack of 3: earlier layers 2/3 and 1/3 down
            self.assertEqual(ys, sunk + [0.0, 0.0, 0.0, 0.0, 0.0, S.LAYER_GAP])
            for e, before in zip(got["entities"], doc["entities"]):   # along the view line: x and z move sqrt(1.5) per y
                a, b = e["components"][0]["position"], before["components"][0]["position"]
                for axis in ("x", "z"):
                    self.assertAlmostEqual(a[axis] - b[axis], S.VIEW_XZ_PER_Y * (a["y"] - b["y"]), places=5)
            self.assertGreater(S.LOWER_BOTTOM + min(ys), 0)   # still over the black ground
            clean = json.dumps({"entities": doc["entities"][2:5]})
            scene.write_text(clean, encoding="utf-8")
            self.assertEqual(S.stack_flat(scene), 0)
            self.assertEqual(scene.read_text("utf-8"), clean)   # untouched, byte for byte


    def test_neighbouring_roofs_and_lower_walls_leave_one_plane(self):
        """#3081: roofs of edge neighbours and lower walls side by side on a diagonal tied in depth (striped wedges)."""
        roof = "data/hd/env/model/pd2r25d/wallsprite/t/x-a1/roof_15_0_1.model"
        lower = "data/hd/env/model/pd2r25d/wallsprite/t/x-a1/lower_17_0_1.model"
        cells = [(4, 4), (5, 4), (4, 5), (3, 5)]
        doc = {"entities": [self.piece("mxt_%d_%d_0" % c, roof, 10.0 * c[0], 10.0 * c[1]) for c in cells]
               + [self.piece("mxt_%d_%d_1" % c, lower, 10.0 * c[0], 10.0 * c[1]) for c in cells]}
        with tempfile.TemporaryDirectory() as tmp:
            scene = Path(tmp) / "scene.json"
            scene.write_text(json.dumps(doc), encoding="utf-8")
            S.stack_flat(scene)
            got = json.loads(scene.read_text("utf-8"))["entities"]
        y = {e["name"]: e["components"][0]["position"]["y"] for e in got}
        for a, b in (((4, 4), (5, 4)), ((4, 4), (4, 5))):   # roofs: edge neighbours
            self.assertNotEqual(y["mxt_%d_%d_0" % a], y["mxt_%d_%d_0" % b])
        self.assertNotEqual(y["mxt_4_4_1"], y["mxt_3_5_1"])   # lower walls: one diagonal, side by side
        self.assertLess(S.LOWER_TIE, S.lower_lift(0) - S.lower_lift(40))   # a later row still covers an earlier one
        for e in got:   # every piece keeps its screen point: 8 (x - z) across, 4 (x + z) - 9.8 y down
            p = e["components"][0]["position"]
            _, cx, cy, _n = e["name"].split("_")
            self.assertAlmostEqual(8 * (p["x"] - p["z"]), 80 * (int(cx) - int(cy)), places=4)
            self.assertAlmostEqual(4 * (p["x"] + p["z"]) - 8 * S.VIEW_XZ_PER_Y * p["y"], 40 * (int(cx) + int(cy)), places=4)


class ViewLayeredChunkTests(unittest.TestCase):
    """#3081: a layer-2 floor lies over layer 1 along the view line, on the same screen pixels (straight up it slid off)."""

    def test_layer_two_keeps_its_screen_point_and_lies_nearer(self):
        import types
        quad = [((0.0, 0.04, 0.0), (0, 1, 0), (1, 0, 0, 1), (0.0, 0.0)), ((10.0, 0.04, 0.0), (0, 1, 0), (1, 0, 0, 1), (1.0, 0.0))]
        ws = types.SimpleNamespace(TILE=10.0, floor_mesh=lambda rect, uv: (quad, [(0, 1, 1)]))
        mesh = S.view_layered_chunk(types.SimpleNamespace(ws=ws))
        verts, tris = mesh([(1, 2, 0, "a"), (1, 2, 1, "a")], {"a": None}, {"a": None})
        self.assertEqual(tris, [(0, 1, 1), (2, 3, 3)])
        for (p0, *_), (p1, *_) in zip(verts[:2], verts[2:]):
            self.assertAlmostEqual(8 * (p1[0] - p1[2]), 8 * (p0[0] - p0[2]))
            self.assertAlmostEqual(4 * (p1[0] + p1[2]) - 8 * S.VIEW_XZ_PER_Y * p1[1], 4 * (p0[0] + p0[2]) - 8 * S.VIEW_XZ_PER_Y * p0[1])
            self.assertGreater(p1[1], p0[1])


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


class Bc1Tests(unittest.TestCase):
    """#2507: BC3 atlases become BC1 without re-encoding, every mip kept, the same bytes on a rerun."""

    @staticmethod
    def bc3(a):
        import io
        from PIL import Image
        bio = io.BytesIO()
        Image.fromarray(a, "RGBA").save(bio, format="DDS", pixel_format="DXT5")
        d = bio.getvalue()
        return d[148:] if d[84:88] == b"DX10" else d[128:]

    def test_cut_pixels_and_opaque_blocks_survive(self):
        import numpy as np
        from PIL import Image
        rng = np.random.default_rng(1)
        a = rng.integers(0, 256, (64, 64, 4), dtype=np.uint8)
        a[..., 3] = np.where(rng.random((64, 64)) < 0.3, 0, 255)
        a[:8, :8, 3], a[8:16, 8:16, 3], a[16:20, 16:20, :3] = 0, 255, 77   # cut, opaque, one flat colour
        bc3 = self.bc3(a)
        bc1 = S.bc1_blocks(bc3)
        self.assertEqual((len(bc1), S.bc1_blocks(bc3)), (len(bc3) // 2, bc1))
        old, new = (np.array(Image.frombytes("RGBA", (64, 64), d, "bcn", n)) for d, n in ((bc3, 3), (bc1, 1)))
        cut = old[..., 3] < 128
        self.assertTrue(((new[..., 3] < 128) == cut).all())
        opaque = ~cut.reshape(16, 4, 16, 4).any((1, 3)).repeat(4, 0).repeat(4, 1)
        self.assertTrue((old[opaque][:, :3] == new[opaque][:, :3]).all())   # bit-exact colour
        self.assertTrue((new[:8, :8] == 0).all())                            # fully cut: transparent black

    def test_hand_made_blocks_take_the_mode_and_indices_bc1_needs(self):
        def block(a0, a1, abits, c0, c1, cidx):   # BC3: alpha endpoints, 16 3-bit alpha indices, colour block
            a = sum(i << 3 * k for k, i in enumerate(abits))
            return bytes([a0, a1]) + a.to_bytes(6, "little") + struct.pack("<HH", c0, c1) +                 sum(i << 2 * k for k, i in enumerate(cidx)).to_bytes(4, "little")

        def bc1(c0, c1, cidx):
            return struct.pack("<HH", c0, c1) + sum(i << 2 * k for k, i in enumerate(cidx)).to_bytes(4, "little")
        idx = [k % 4 for k in range(16)]
        opaque = [0] * 16                                  # alpha index 0 = a0 = 255
        half = [k % 2 for k in range(16)]                  # a0 = 255 > a1 = 0: odd pixels cut
        cases = (
            # opaque, c0 < c1: endpoints swapped, every index flipped (0<->1, 2<->3), the colours bit-exact
            (block(255, 255, opaque, 0x10, 0x20, idx), bc1(0x20, 0x10, [i ^ 1 for i in idx])),
            # opaque, c0 == c1: in BC1 that is the 3-colour mode, where index 3 is transparent: every index 0
            (block(255, 255, opaque, 0x30, 0x30, idx), bc1(0x30, 0x30, [0] * 16)),
            # opaque, c0 > c1: already BC1's 4-colour mode, unchanged
            (block(255, 255, opaque, 0x20, 0x10, idx), bc1(0x20, 0x10, idx)),
            # cut pixels, c0 > c1: 3-colour mode needs c0 <= c1, so swapped; 1/3 and 2/3 to the midpoint (2); cut -> 3
            (block(255, 0, half, 0x20, 0x10, idx),
             bc1(0x10, 0x20, [3 if k % 2 else {0: 1, 1: 0}.get(i, 2) for k, i in enumerate(idx)])),
        )
        for bc3, want in cases:
            self.assertEqual(S.bc1_blocks(bc3).hex(), want.hex())

    def test_to_bc1_rewrites_the_header_and_every_mip(self):
        import numpy as np
        a = np.full((16, 16, 4), 200, np.uint8)
        mips = [self.bc3(a), self.bc3(a[:8, :8]), self.bc3(a[:4, :4])]
        table, pos = b"", 0
        for i, m in enumerate(mips):
            table += struct.pack("<II", len(m), 0x24 + 8 * len(mips) + pos - (0x28 + 8 * i))
            pos += len(m)
        head = b"<DE(" + struct.pack("<8I", S.FMT_BC3 | 2 << 16 | 3 << 24, 16, 16, 1, 0, 0, 3, 4)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "x_alb.texture"
            t.write_bytes(head + table + b"".join(mips))
            S.to_bc1(t)
            d = t.read_bytes()
            S.to_bc1(t)   # already BC1: unchanged
            self.assertEqual(t.read_bytes(), d)
        v, w, h = struct.unpack_from("<3I", d, 4)
        self.assertEqual((v & 0xFF, v >> 24, w, h), (S.FMT_BC1, 3, 16, 16))
        for i, m in enumerate(mips):
            size, off = struct.unpack_from("<II", d, 0x24 + 8 * i)
            self.assertEqual(d[0x28 + 8 * i + off:][:size], S.bc1_blocks(m))

    def test_a_floor_atlas_keeps_only_the_mips_its_gutters_isolate(self):
        """#2841: a 4x floor texture (SET_MIPS + 2 = 7 mips) keeps floor_mips(4) = 4, both mip counts rewritten."""
        import numpy as np
        mips = [self.bc3(np.full((8, 8, 4), 10 * i, np.uint8)) for i in range(S.SET_MIPS + 2)]
        table, pos = b"", 0
        for i, m in enumerate(mips):
            table += struct.pack("<II", len(m), 0x24 + 8 * len(mips) + pos - (0x28 + 8 * i))
            pos += len(m)
        head = b"<DE(" + struct.pack("<8I", S.FMT_BC3 | 2 << 16 | len(mips) << 24, 8, 8, 1, 0, 0, len(mips), 4)
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp) / "m" / "x_floor_alb.texture"
            t.parent.mkdir()
            t.write_bytes(head + table + b"".join(mips))
            S.to_bc1(t, floor=True)
            d = t.read_bytes()
        n = S.floor_mips(4)
        v, w, h, _one, _z0, _z1, again = struct.unpack_from("<7I", d, 4)
        self.assertEqual((n, v & 0xFF, v >> 24, (v >> 16) & 0xFF, w, h, again), (4, S.FMT_BC1, n, 2, 8, 8, n))
        end = 0
        for i, m in enumerate(mips[:n]):
            size, off = struct.unpack_from("<II", d, 0x24 + 8 * i)
            self.assertEqual(d[0x28 + 8 * i + off:][:size], S.bc1_blocks(m))
            end = 0x28 + 8 * i + off + size
        self.assertEqual(end, len(d))


class FloorPaddingTests(unittest.TestCase):
    def test_full_floor_fills_its_gutter_without_changing_interior_or_partial_tiles(self):
        import numpy as np

        pad, scale = 4, 4
        places = {"full": (4, 4), "half": (172, 4)}
        rects = {"full": (0, 0, 160, 79), "half": (0, 0, 81, 58)}
        classic = np.zeros((87, 257, 4), dtype=np.uint8)
        atlas = np.zeros((87 * scale, 257 * scale, 4), dtype=np.uint8)
        tile = atlas[16:332, 16:656]
        tile[:, 318:321] = (30, 35, 43, 255)
        tile[100, 321:324] = (55, 57, 63, 255)
        tile[100, 320] = 0  # a transparent feature enclosed by opaque art
        before = atlas.copy()

        S.pad_floor_edges(atlas, classic, places, rects, scale, pad, lambda _: True)

        self.assertEqual(tuple(atlas[0, 0]), (30, 35, 43, 255))
        self.assertEqual(tuple(atlas[116, 671]), (55, 57, 63, 255))
        np.testing.assert_array_equal(tile[100, 320], (0, 0, 0, 0))
        np.testing.assert_array_equal(atlas[before[..., 3] == 255], before[before[..., 3] == 255])
        np.testing.assert_array_equal(atlas[:, 672:], before[:, 672:])

    def test_every_map_covers_the_mesh_diamond(self):
        """#2841: the upscaler's diamond alpha (inscribed in the 79-row sprite) stops short of the mesh's 80-row diamond;
        any map's written floor texture is opaque wherever the mesh samples, one texel of bilinear reach included."""
        import types
        from unittest import mock
        import numpy as np
        from PIL import Image
        scale, pad = 4, 4
        places, rects = {(0, 0): (pad, pad)}, {(0, 0): (0, 0, 160, 79)}
        H, W = 79 + 2 * pad, 160 + 2 * pad
        yy, xx = (np.mgrid[0:H * scale, 0:W * scale] + 0.5) / scale - pad
        px = np.zeros((H * scale, W * scale, 4), np.uint8)
        px[..., :3] = 90
        px[..., 3] = 255 * (abs(xx - 80) / 81.5 + abs(yy - 39.5) / 40.25 <= 1)   # maps_upscale.diamond_alpha's shape
        before, wrote = px.copy(), {}

        def write_texture(dest, a, s):
            wrote[dest.name] = a.copy()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"t")
        ss = types.SimpleNamespace(
            ws=types.SimpleNamespace(PAD=pad, FLAT_NRM="n", FLAT_ORM="o"), CHUNK=16,
            FLOOR_ATLAS="data/m/%s_floor_alb.texture", CHUNK_MODEL="data/m/%s/rock_%d_%d.model",
            albedo_file=lambda albedo, name: Path(albedo), make_atlas=lambda pixels, pal: (px[::scale, ::scale], places, rects),
            solid_edges=lambda rgba, steps: rgba, texture_pixels=lambda rgba, name, opts: (px, scale),
            write_texture=write_texture,
            chunk_mesh=lambda quads, r, uvs: (quads, uvs), chunk_entity=lambda path, cx, cy, i: {"components": [{}, {}]})
        models = types.SimpleNamespace(write=lambda *a: None)
        floors = [(0, 0, 0, types.SimpleNamespace(key=(0,), n=0, pixels=None))]
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.dict(sys.modules, {"maps_upscale": types.SimpleNamespace(is_diamond=lambda t: True)}):
            art = Path(tmp) / "jungle1_floor_atlas.png"
            Image.new("RGBA", (W * scale, H * scale)).save(art)
            S.split_write_floor(ss)(Path(tmp), types.SimpleNamespace(stem="jungle1", palette=None), floors,
                                    models, types.SimpleNamespace(albedo=str(art), export=None), iter(range(10)))
        out = wrote["jungle1_floor_alb.texture"]
        reach = 1 / scale   # one texel, in classic pixels
        mesh = abs(xx - 80) / (80 + 2 * reach) + abs(yy - 40) / (40 + reach) <= 1
        self.assertFalse((before[..., 3][mesh] == 255).all())   # the defect is in the fixture
        self.assertTrue((out[..., 3][mesh] == 255).all())
        inside = before[..., 3] == 255
        np.testing.assert_array_equal(out[inside], before[inside])

    def test_a_notch_that_passes_is_diamond_keeps_its_transparency(self):
        """#2841 review: MXL's is_diamond accepts a mask with up to 7% missing; a cut deeper than the rim stays cut."""
        import numpy as np

        def diamond(h, w, scale, grow):   # maps_upscale.diamond_alpha > 127
            yy, xx = np.mgrid[0:h * scale, 0:w * scale] + 0.5
            return abs(xx - w * scale / 2) / (w * scale / 2 + grow * scale) + abs(yy - h * scale / 2) / (
                h * scale / 2 + grow * scale / 2) <= 1

        def is_diamond(t):                # maps_upscale.is_diamond
            ideal, got = diamond(79, 160, 1, 2.0), t[..., 3] > 0
            return (got & ideal).sum() / max((got | ideal).sum(), 1) > 0.93

        pad, scale = 4, 4
        classic = np.zeros((87, 168, 4), np.uint8)
        tile = classic[pad:pad + 79, pad:pad + 160]
        tile[diamond(79, 160, 1, 2.0)] = (60, 70, 80, 255)
        tile[30:40, :35] = 0                                   # the review's notch
        self.assertTrue(is_diamond(tile))
        px = classic.repeat(scale, 0).repeat(scale, 1)         # a picture that kept the notch
        px[pad * scale:(pad + 79) * scale, pad * scale:(pad + 160) * scale, 3] *= diamond(79, 160, 4, 1.5)
        S.pad_floor_edges(px, classic, {0: (pad, pad)}, {0: (0, 0, 160, 79)}, scale, pad, is_diamond)
        at = lambda x, y: px[int((pad + y) * scale), int((pad + x) * scale), 3]   # noqa: E731
        self.assertEqual(at(30, 35), 0)       # inside the notch
        self.assertEqual(at(80, 79.6), 255)   # the mesh's bottom tip, past the picture's diamond
        self.assertEqual(at(159.8, 40), 255)  # the right tip

    def test_a_contrasting_neighbour_stays_out_of_the_tips_through_mip_3(self):
        """#2841 review: a white tile beside a black one, padded and box-filtered: its tips sample white through mip 3
        (a mip-3 texel is 2 classic px, the pad 4). Coarser mips mix the pads, as before padding (then with black)."""
        import numpy as np
        pad, scale = 4, 4
        places, rects = {"w": (pad, pad), "b": (160 + 3 * pad, pad)}, dict.fromkeys(("w", "b"), (0, 0, 160, 79))
        H, W = 96, 2 * (160 + 2 * pad)   # rows to a multiple of 8, as real atlases (powers of two)
        yy, xx = (np.mgrid[0:H * scale, 0:W * scale] + 0.5) / scale - pad
        px = np.zeros((H * scale, W * scale, 4), np.uint8)
        for k, v in (("w", 255), ("b", 0)):
            x = xx - (places[k][0] - pad)
            inside = abs(x - 80) / 81.5 + abs(yy - 39.5) / 40.25 <= 1
            px[inside] = (v, v, v, 255)
        S.pad_floor_edges(px, px[::scale, ::scale], places, rects, scale, pad, lambda t: True)
        mip = px.astype(float)
        for level in range(1, 4):
            mip = mip.reshape(mip.shape[0] // 2, 2, mip.shape[1] // 2, 2, 4).mean((1, 3))
            s = scale / 2 ** level
            for cx, cy in ((pad + 159.9, pad + 40), (pad + 80, pad + 79.9)):   # right and bottom tips of "w"
                x, y = cx * s - 0.5, cy * s - 0.5
                x0, y0 = int(np.floor(x)), int(np.floor(y))
                fx, fy = x - x0, y - y0
                got = ((1 - fx) * (1 - fy) * mip[y0, x0] + fx * (1 - fy) * mip[y0, x0 + 1]
                       + (1 - fx) * fy * mip[y0 + 1, x0] + fx * fy * mip[y0 + 1, x0 + 1])
                self.assertTrue((got == 255).all(), (level, cx, cy, got))

    def test_a_contrasting_neighbour_stays_out_of_the_tips_at_every_emitted_mip(self):
        """#2841 review: a white tile beside a black one, padded, box-filtered as MXL d2r_texture.mip_chain, encoded BC3
        then BC1 as the stage ships it: bilinear taps at its tips read white at every mip floor_mips keeps, the last
        included. Placed where the taps fall worst (tip 3 classic px past a 4-px boundary), one more mip reads grey."""
        import numpy as np
        from PIL import Image
        pad, scale = 4, 4
        places = {"w": (7, pad), "b": (7 + 160 + 2 * pad, pad)}
        rects = dict.fromkeys(places, (0, 0, 160, 79))
        H, W = 96, 352   # sides a multiple of 16: whole BC1 blocks down to mip 4
        gy, gx = (np.mgrid[0:H * scale, 0:W * scale] + 0.5) / scale
        px = np.zeros((H * scale, W * scale, 4), np.uint8)
        for k, v in (("w", 255), ("b", 0)):
            inside = abs(gx - places[k][0] - 80) / 81.5 + abs(gy - places[k][1] - 39.5) / 40.25 <= 1
            px[inside] = (v, v, v, 255)
        S.pad_floor_edges(px, px[::scale, ::scale], places, rects, scale, pad, lambda t: True)
        tips = ((7 + 159.9, pad + 40), (7 + 80, pad + 79.9))   # right and bottom tips of "w"
        n = S.floor_mips(scale)
        mip, got = px, {}
        for level in range(n + 1):
            if level:
                f = mip.astype(np.float32).reshape(mip.shape[0] // 2, 2, mip.shape[1] // 2, 2, 4).mean((1, 3))
                mip = np.clip(np.rint(f), 0, 255).astype(np.uint8)
            size = mip.shape[1], mip.shape[0]
            dec = np.array(Image.frombytes("RGBA", size, S.bc1_blocks(Bc1Tests.bc3(mip)), "bcn", 1)).astype(float)
            s = scale / 2 ** level
            for cx, cy in tips:
                x, y = cx * s - 0.5, cy * s - 0.5
                x0, y0 = int(np.floor(x)), int(np.floor(y))
                fx, fy = x - x0, y - y0
                got[level, cx] = ((1 - fx) * (1 - fy) * dec[y0, x0] + fx * (1 - fy) * dec[y0, x0 + 1]
                                  + (1 - fx) * fy * dec[y0 + 1, x0] + fx * fy * dec[y0 + 1, x0 + 1])[:3].min()
        for level in range(n):
            for cx, _cy in tips:
                self.assertEqual(got[level, cx], 255, (level, cx))
        self.assertLess(got[n, tips[0][0]], 250)   # the first mip dropped would mix the black neighbour in

    def test_full_size_cutout_is_left_alone(self):
        import numpy as np

        atlas = np.zeros((87, 168, 4), dtype=np.uint8)
        atlas[8, 40] = (70, 80, 90, 255)
        before = atlas.copy()
        S.pad_floor_edges(atlas, before, {"cutout": (4, 4)}, {"cutout": (0, 0, 160, 79)}, 1, 4, lambda _: False)
        np.testing.assert_array_equal(atlas, before)


class TextureLimitTests(unittest.TestCase):
    """#2438: no .texture over D2R's TEX_MAX_SIDE; a floor atlas over it is cut into bands without changing a pixel."""

    def test_a_texture_over_the_limit_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, w, h in (("ok", 8192, 8192), ("big", 8192, 16384)):
                (Path(tmp) / f"{name}.texture").write_bytes(b"<DE(" + struct.pack("<3I", S.FMT_BC3, w, h))
            got = S.oversized(Path(tmp))
            self.assertEqual(len(got), 1)
            self.assertIn("big.texture is 8192 x 16384", got[0])

    def test_each_picture_lies_whole_in_one_band(self):
        pad, band, height = 4, 100, 260
        places = {k: (8, 4 + 40 * k) for k in range(6)}   # 32 rows tall + 2 pad: rows 0-40, 40-80, ... 200-240
        rects = {k: (0, 0, 16, 32) for k in places}
        starts, of = S.floor_bands(places, rects, height, band, pad)
        self.assertEqual(starts, [0, 80, 160])            # the picture at rows 80-120 would straddle row 100
        for k, (x, y) in places.items():
            y0 = starts[of[k]]
            self.assertTrue(y0 <= y - pad and y + 32 + pad <= y0 + band <= height)

    def test_a_split_wall_atlas_stays_under_the_limit_with_its_uvs(self):
        import types
        import numpy as np
        from PIL import Image
        scale, W, H = 4, 8, 4096   # #2482: 1x wall atlas 8 x 4096, picture 32 x 16384: two bands of 2048 rows
        keys = [(1, 0, k) for k in range(H // 40 - 1)]
        places = {"wall_%d_%d_%d" % k: (2, 4 + 40 * i) for i, k in enumerate(keys)}
        rects = {n: (0, 0, 4, 32) for n in places}
        px = np.random.default_rng(0).integers(0, 255, (H * scale, W * scale, 4), dtype=np.uint8)
        wrote, meshes, passed = {}, [], []

        def write_texture(dest, a, s):
            wrote[dest.name] = a
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"t")
        handle = types.SimpleNamespace(by_file={"w.dt1": {k: [types.SimpleNamespace(pixels=[(0, 0, 1)])] for k in keys}},
                                       group=lambda p: "g-a5", palette=None, name="m")
        ss = types.SimpleNamespace(
            ws=types.SimpleNamespace(PAD=4, FLAT_NRM="n", FLAT_ORM="o"), ATLAS="data/t/%s_alb.texture", MODEL="%s/%s/%d_%d_%d",
            CLASS_OF={1: "wall"}, WALL="wall", existing_tiles=lambda out, g: set(), tile_name=lambda key, n: "wall_%d_%d_%d" % key,
            albedo_file=lambda albedo, name: Path(albedo) if name == "g-a5" else None,
            make_atlas=lambda pixels, pal: (px[::scale, ::scale], places, rects), fill_pinholes=lambda rgba: rgba,
            texture_pixels=lambda rgba, name, opts: (px, scale), write_texture=write_texture,
            mesh_of=lambda v, r, uv, light, skirt: (uv, [0]))
        models = types.SimpleNamespace(write=lambda path, verts, tris, tex: meshes.append((path, verts, tex)))
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp) / "g-a5_atlas.png"
            Image.new("RGBA", (W * scale, H * scale)).save(art)
            opts = types.SimpleNamespace(albedo=str(art), export=None, black_fill="keep")
            needed = {"g-a5": {(k, 0) for k in keys}, "small-a5": set()}
            stats = S.split_write_groups(ss, lambda out, hs, nd, m, o: passed.append(sorted(nd)) or {})(
                Path(tmp), [handle], needed, models, opts)
        self.assertEqual(passed, [["small-a5"]])           # a group under the limit goes to MXL's own write_groups
        self.assertEqual(sorted(wrote), ["g-a5-b0_alb.texture", "g-a5-b1_alb.texture"])
        self.assertTrue(all(max(a.shape[:2]) <= S.TEX_MAX_SIDE for a in wrote.values()))
        self.assertEqual((stats["g-a5"]["tiles"], len(meshes)), (len(keys), len(keys)))
        for path, (u0, v0, u1, v1), tex in meshes:
            band = wrote[tex["alb"].rsplit("/", 1)[-1]]
            bh, bw = band.shape[:2]
            x, y = places["wall_" + path.rsplit("/", 1)[-1]]
            got = band[round(v0 * bh):round(v1 * bh), round(u0 * bw):round(u1 * bw)]
            self.assertTrue(np.array_equal(got, px[y * scale:(y + 32) * scale, x * scale:(x + 4) * scale]))

    def test_a_wall_tile_without_a_pixel_is_not_drawn(self):
        import types
        full, empty = types.SimpleNamespace(key=(1, 0, 0), pixels=[(0, 0, 5)]), types.SimpleNamespace(key=(1, 0, 0), pixels=[])
        walls = S.drawn_walls(None, lambda self, orients: [(0, 0, 0, full), (1, 0, 0, empty), (2, 0, 1, full)])
        self.assertEqual([w[0] for w in walls(None, {1})], [0, 2])

    def test_special_tiles_below_style_8_are_drawn(self):
        import types
        cliff = types.SimpleNamespace(key=(10, 1, 0), pixels=[(0, 0, 5), (1, 0, 9)])
        door = types.SimpleNamespace(key=(11, 7, 1), pixels=[(0, 0, 5)])
        marker = types.SimpleNamespace(key=(10, 9, 46), pixels=[(0, 0, 117), (1, 0, 117)])
        coloured = types.SimpleNamespace(key=(11, 8, 0), pixels=[(0, 0, 5), (1, 0, 9)])
        asked = []
        walls = S.drawn_walls(None, lambda self, orients: asked.append(orients) or
                              [(0, 0, 0, cliff), (1, 0, 0, marker), (2, 0, 0, coloured), (3, 0, 0, door)])
        self.assertEqual([w[0] for w in walls(None, {1, 15})], [0, 3])
        self.assertEqual(asked, [frozenset({1, 15, 10, 11})])

    @staticmethod
    def north_corner_walls(listed, variants):
        """drawn_walls over a MapHandle whose MXL walls() lists `listed` and whose tile set holds `variants`."""
        import types
        ss = types.SimpleNamespace(pick=lambda vs, x, y, n: vs[0])
        return S.drawn_walls(ss, lambda self, orients: list(listed)), types.SimpleNamespace(variants=variants)

    def test_a_north_corner_also_draws_its_left_part(self):
        import types
        right = types.SimpleNamespace(key=(3, 0, 5), pixels=[(0, 0, 5)])
        left = types.SimpleNamespace(key=(4, 0, 5), pixels=[(1, 0, 9)])
        other = types.SimpleNamespace(key=(4, 0, 6), pixels=[(1, 0, 9)])
        walls, h = self.north_corner_walls([(40, 50, 0, right), (41, 50, 0, right)],
                                           {(3, 0, 5): [right], (4, 0, 5): [left], (4, 0, 6): [other]})
        self.assertEqual(walls(h, {3, 4}), [(40, 50, 0, right), (40, 50, 0, left), (41, 50, 0, right), (41, 50, 0, left)])
        self.assertEqual(walls(h, {3}), [(40, 50, 0, right), (41, 50, 0, right)])   # 4 not asked for: not drawn

    def test_a_north_corner_on_two_layers_draws_two_left_parts(self):
        import types   # fortress1 (174,15): layers 0 and 1 both store (3, 1, 0), neither its left part
        right = types.SimpleNamespace(key=(3, 1, 0), pixels=[(0, 0, 5)])
        left = types.SimpleNamespace(key=(4, 1, 0), pixels=[(1, 0, 9)])
        walls, h = self.north_corner_walls([(174, 15, 0, right), (174, 15, 1, right)], {(3, 1, 0): [right], (4, 1, 0): [left]})
        self.assertEqual(walls(h, {3, 4}), [(174, 15, 0, right), (174, 15, 0, left), (174, 15, 1, right), (174, 15, 1, left)])

    def test_an_authored_left_part_is_not_drawn_twice(self):
        import types
        right = types.SimpleNamespace(key=(3, 0, 5), pixels=[(0, 0, 5)])
        left = types.SimpleNamespace(key=(4, 0, 5), pixels=[(1, 0, 9)])
        walls, h = self.north_corner_walls([(40, 50, 0, right), (40, 50, 1, left)], {(3, 0, 5): [right], (4, 0, 5): [left]})
        self.assertEqual(walls(h, {3, 4}), [(40, 50, 0, right), (40, 50, 1, left)])

    def test_a_left_part_without_a_tile_or_a_pixel_is_not_drawn(self):
        import types
        right = types.SimpleNamespace(key=(3, 0, 5), pixels=[(0, 0, 5)])
        hidden = types.SimpleNamespace(key=(3, 0, 7), pixels=[(0, 0, 5)])
        empty = types.SimpleNamespace(key=(4, 0, 5), pixels=[])
        walls, h = self.north_corner_walls([(40, 50, 0, right), (63, 97, 0, hidden)], {(3, 0, 5): [right], (4, 0, 5): [empty]})
        self.assertEqual(walls(h, {3, 4}), [(40, 50, 0, right), (63, 97, 0, hidden)])

    def test_every_scene_gets_the_budget_mxl_measured_in_game(self):
        """#2844: MXL's default cap (docktown3, 4423 pieces) dropped emitted tree and wall pieces on 7 maps."""
        import types
        from unittest import mock
        stub = types.SimpleNamespace(MAX_PLACED=4423, MAX_BYTES=4_651_080,
                                     MAP_LIMITS={S.BUDGET_MAP: (8620, 7_999_943), "act1/own.ds1": (9000, 9_000_000)})
        with mock.patch.dict(sys.modules, {"walls_hd": stub}):
            limits = S.scene_budget()
        self.assertEqual(limits(types.SimpleNamespace(name="pd2r25d/jungle1.ds1")), (8620, 7_999_943))
        self.assertEqual(limits(types.SimpleNamespace(name="act1/own.ds1")), (9000, 9_000_000))

    def test_the_converter_keeps_every_piece_and_fails_over_budget(self):
        """#2844: sprite_scene wires scene_budget and budget_checked into MXL's build: a 6000-piece scene (over MXL's
        4423 default) keeps every piece; a 9000-piece scene, or one whose base alone is over the bytes, fails the stage."""
        fake = textwrap.dedent('''
            import walls_hd
            ws = walls_hd
            def write_floor(*a): pass
            def write_groups(*a): pass
            def mesh_of(*a): pass
            CHUNK = 16
            class MapHandle:
                def __init__(self, *a): pass
                def walls(self, *a): pass
            class Models:
                def write_index(self, base): pass
            def limits(h):
                return walls_hd.MAP_LIMITS.get(h.name, (walls_hd.MAX_PLACED, walls_hd.MAX_BYTES))
            class H:
                def __init__(self, name): self.name = name
            def build(handles, out, opts):   # MXL build: cap the new pieces to what the limits leave after the base
                stats = {}
                for h in handles:
                    limit, max_bytes = limits(h)
                    kept = min(opts["pieces"], max(0, limit - opts["base"]))
                    stats[h.name] = {"capped": opts["pieces"] - kept, "entities": opts["base"] + kept,
                                     "scene_bytes": opts["bytes"] + 500 * kept}
                return stats
            def main(argv):
                if isinstance(argv, list):   # the key a cell of sequence byte 200 draws (#3082)
                    import ds1_remap
                    return ds1_remap.cell_key(0x03b0c801)
                return build([H("pd2r25d/jungle1.ds1")], None, argv)
            ''')
        walls_hd = ("MAX_PLACED, MAX_BYTES = 4423, 4_651_080\nMAP_LIMITS = {%r: (8620, 7_999_943)}\n"
                    "TILE = 10.0\ndef sprite_model(*a): pass\n" % S.BUDGET_MAP)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "tools").mkdir()
            (Path(tmp) / "tools/sprite_scene.py").write_text(fake, "utf-8")
            (Path(tmp) / "tools/walls_hd.py").write_text(walls_hd + "KINK, PAD = 80, 4\nfloor_mesh = None\n", "utf-8")
            (Path(tmp) / "tools/ds1_remap.py").write_text("def cell_key(c):\n    return (c >> 20) & 0x3F, (c >> 8) & 0x3F\n", "utf-8")

            def run(argv=None, **opts):
                for m in ("sprite_scene", "walls_hd", "ds1_remap"):
                    sys.modules.pop(m, None)
                try:
                    return S.sprite_scene(tmp, opts if argv is None else argv)
                finally:
                    sys.path.remove(str(Path(tmp) / "tools"))
                    for m in ("sprite_scene", "walls_hd", "ds1_remap"):
                        sys.modules.pop(m, None)
            # #3082: Poisoned Well reads the whole sequence byte; every other map keeps MXL's 6-bit key
            self.assertEqual(run(["build", "m.ds1", "--name", "pd2r25d/poisonedwellv2.ds1"]), (59, 200))
            self.assertEqual(run(["build", "m.ds1", "--name", "pd2r25d/descend.ds1"]), (59, 8))
            stats = run(base=100, pieces=6000, bytes=1000)
            self.assertEqual(stats["pd2r25d/jungle1.ds1"]["capped"], 0)
            self.assertEqual(stats["pd2r25d/jungle1.ds1"]["entities"], 6100)
            with self.assertRaisesRegex(S.StageError, "jungle1.ds1: 480 pieces dropped"):
                run(base=100, pieces=9000, bytes=1000)
            with self.assertRaisesRegex(S.StageError, "0 pieces dropped, 100 entities / 9000000 bytes"):
                run(base=100, pieces=0, bytes=9_000_000)

    def test_a_key_pools_the_later_files_tiles_with_a_rarity(self):
        import types

        class Variant:  # MXL sprite_scene.Variant's constructor
            def __init__(self, key, n, rarity, pixels=None, roof=0, blocked=0, animated=False, raw=None):
                self.key, self.n, self.rarity, self._pixels, self._raw = key, n, rarity, pixels, raw
                self.roof, self.blocked, self.animated = roof, blocked, animated

        a, b, c, d = (0, 1, 0), (0, 2, 0), (0, 3, 0), (0, 4, 0)
        files = {"first.dt1": {a: [Variant(a, 0, 0, "ice?")], b: [Variant(b, 0, 4, "b0")], d: [Variant(d, 0, 0, "d0")]},
                 "later.dt1": {a: [Variant(a, 0, 0, "dead"), Variant(a, 1, 7, "ice")], b: [Variant(b, 0, 0, "x")],
                               c: [Variant(c, 0, 2, "c")], d: [Variant(d, 0, 0, "d1")]}}
        shared = files["first.dt1"]

        def init(self):  # MXL MapHandle.__init__: the first file with a key wins
            self.variants, self.source, self.by_file = {}, {}, {}
            for p, t in files.items():
                self.by_file[p] = t
                for k, vs in t.items():
                    self.variants.setdefault(k, vs)
                    self.source.setdefault(k, p)

        h = types.SimpleNamespace()
        S.pooled_variants(types.SimpleNamespace(Variant=Variant), init)(h)
        self.assertEqual([(v.n, v.rarity, v._pixels) for v in h.variants[a]], [(0, 0, "ice?"), (1, 7, "ice")])
        self.assertIs(h.variants[b], shared[b])            # a later rarity-0 tile is never drawn: the key is untouched
        self.assertIs(h.variants[d], shared[d])            # rarity 0 in every file: the first tile, as the engine draws
        self.assertIs(h.by_file["first.dt1"][a], h.variants[a])   # write_groups finds the pooled tile by its number
        self.assertEqual(len(shared[a]), 1)                 # file_tiles' shared lists are not changed
        if os.environ.get("PD2R_MXL"):                      # MXL's own pick: the pooled rarity-0 tile is never drawn
            sys.path.insert(0, str(Path(os.environ["PD2R_MXL"]) / "tools"))
            import sprite_scene as ss
            self.assertEqual({ss.pick(h.variants[a], x, 0, 0)._pixels for x in range(50)}, {"ice"})

    def test_every_floor_variant_gets_its_own_slot(self):
        """#2919: two rarity variants of one key each get an atlas slot, and each cell's quad samples its own variant.
        Ported from MXL af17598 tests/test_sprite_scene.py:578-618 (https://github.com/Nugwa628/mxl2012-d2r, MIT)."""
        import types
        import numpy as np
        rects, wrote, meshes = {}, {}, []

        def make_atlas(pixels, pal):   # one 160 x 79 slot per key, stacked; the slot's colour is its pixels value
            places = {k: (4, 4 + 87 * i) for i, k in enumerate(sorted(pixels))}
            rects.update(dict.fromkeys(pixels, (0, 0, 160, 79)))
            rgba = np.zeros((4 + 87 * len(pixels), 168, 4), np.uint8)
            for k, (x, y) in places.items():
                rgba[y:y + 79, x:x + 160] = pixels[k]
            return rgba, places, rects

        def write_texture(dest, a, s):
            wrote[dest.name] = a
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"t")
        ss = types.SimpleNamespace(
            ws=types.SimpleNamespace(PAD=4, FLAT_NRM="n", FLAT_ORM="o"), CHUNK=16,
            FLOOR_ATLAS="data/m/%s_floor_alb.texture", CHUNK_MODEL="data/m/%s/rock_%d_%d.model",
            albedo_file=lambda albedo, name: None, make_atlas=make_atlas, solid_edges=lambda rgba, steps: rgba,
            texture_pixels=lambda rgba, name, opts: (rgba, 1), write_texture=write_texture,
            chunk_mesh=lambda quads, r, uvs: (quads, uvs), chunk_entity=lambda path, cx, cy, i: {"components": [{}, {}]})
        key = (0, 0, 1)
        first, last = (types.SimpleNamespace(key=key, n=n, pixels=c) for n, c in ((0, 50), (1, 90)))
        floors = [(0, 0, 0, first), (1, 0, 0, last), (2, 0, 0, first), (3, 0, 0, last)]
        models = types.SimpleNamespace(write=lambda path, quads, uvs, tex: meshes.append((quads, uvs)))
        with tempfile.TemporaryDirectory() as tmp:
            S.split_write_floor(ss)(Path(tmp), types.SimpleNamespace(stem="m", palette=None), floors, models,
                                    types.SimpleNamespace(albedo=None, export=tmp), iter(range(10)))
            table = json.loads((Path(tmp) / "m_floor_atlas.json").read_text("utf-8"))
        slots = {k: v["atlas_xy"] for k, v in table["tiles"].items()}
        self.assertEqual(sorted(slots), [str((*key, 0)), str((*key, 1))])
        self.assertNotEqual(slots[str((*key, 0))], slots[str((*key, 1))])
        atlas = wrote["m_floor_alb.texture"]
        (quads, uvs), = meshes
        for (_dx, _dy, _n, k), (_x, _y, _l, v) in zip(quads, floors):
            self.assertEqual(k, (*key, v.n))
            u0, v0, u1, v1 = uvs[k]
            h, w = atlas.shape[:2]
            self.assertTrue((atlas[round(v0 * h):round(v1 * h), round(u0 * w):round(u1 * w)] == v.pixels).all())

    def test_a_split_floor_keeps_every_pixel_and_its_uvs(self):
        import types
        import numpy as np
        from PIL import Image
        scale, W, H = 4, 8, 4096   # 1x atlas 8 x 4096, picture 32 x 16384: two bands of 2048 rows
        places = {(k, 0): (2, 4 + 40 * k) for k in range(H // 40 - 1)}
        rects = {k: (0, 0, 4, 32) for k in places}
        px = np.random.default_rng(0).integers(0, 255, (H * scale, W * scale, 4), dtype=np.uint8)
        wrote, meshes = {}, []

        def write_texture(dest, a, s):
            wrote[dest.name] = a
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"t")
        ss = types.SimpleNamespace(
            ws=types.SimpleNamespace(PAD=4, FLAT_NRM="n", FLAT_ORM="o"), CHUNK=16,
            FLOOR_ATLAS="data/m/%s_floor_alb.texture", CHUNK_MODEL="data/m/%s/rock_%d_%d.model",
            albedo_file=lambda albedo, name: Path(albedo), make_atlas=lambda pixels, pal: (px[::scale, ::scale], places, rects),
            solid_edges=lambda rgba, steps: rgba, texture_pixels=lambda rgba, name, opts: (px, scale),
            write_texture=write_texture, chunk_mesh=lambda quads, r, uvs: (quads, uvs),
            chunk_entity=lambda path, cx, cy, i: {"components": [{}, {}]})
        models = types.SimpleNamespace(write=lambda path, quads, uvs, tex: meshes.append((quads, uvs, tex)))
        floors = [(k % 16, k // 16 * 16, 0, types.SimpleNamespace(key=(k,), n=0, pixels=None)) for k, _n in places]
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp) / "m_floor_atlas.png"
            Image.new("RGBA", (W * scale, H * scale)).save(art)
            opts = types.SimpleNamespace(albedo=str(art), export=None)
            ents, _size = S.split_write_floor(ss)(Path(tmp), types.SimpleNamespace(stem="m", palette=None), floors,
                                                  models, opts, iter(range(10 ** 6)))
        self.assertEqual(sorted(wrote), ["m_floor0_alb.texture", "m_floor1_alb.texture"])
        self.assertTrue(all(a.shape[:2] == (S.TEX_MAX_SIDE, W * scale) for a in wrote.values()))
        self.assertEqual(len({e["name"] for e in ents}), len(ents))
        for quads, uvs, tex in meshes:
            band = wrote[tex["alb"].rsplit("/", 1)[-1]]
            bh, bw = band.shape[:2]
            for _dx, _dy, _n, k in quads:
                u0, v0, u1, v1 = uvs[k]
                x, y = places[k]
                got = band[round(v0 * bh):round(v1 * bh), round(u0 * bw):round(u1 * bw)]
                self.assertTrue(np.array_equal(got, px[y * scale:(y + 32) * scale, x * scale:(x + 4) * scale]))


class ClippedFloorMeshTests(unittest.TestCase):
    """#2953: a floor picture smaller than its cell is laid over its own rect only, never stretched over the diamond."""
    import types
    WS = types.SimpleNamespace(KINK=80, PX_PER_UNIT=8.0, FLOOR_LIFT=0.04, PAD=4, floor_mesh=lambda rect, uv: "mxl",
                               wound=lambda verts, n, base, faces: [tuple(base + i for i in f) for f in faces])

    def mesh(self, rect, uv=(0.5, 0.25, 0.75, 0.5)):
        return S.clipped_floor_mesh(self.WS)(rect, uv)

    def test_a_full_or_nearly_full_tile_keeps_mxls_mesh(self):
        for rect in ((0, 0, 160, 79), (0, 0, 158, 79), (2, 1, 160, 78)):   # within solid_edges' 2 texels of the 160 x 80 diamond
            self.assertEqual(self.mesh(rect), "mxl")

    def test_descends_void_speck_samples_only_its_own_picture(self):
        verts, tris = self.mesh((107, 13, 116, 24))   # (0, 26, 22): 26/86's 9 x 11 picture
        self.assertEqual(len(tris), len(verts) - 2)
        du, dv = 2 * 0.25 / 9, 2 * 0.25 / 11          # the 2 texels solid_edges spreads
        for (x, y, z), _n, _t, (u, v) in verts:
            self.assertEqual(y, 0.04)
            self.assertTrue(0 <= x <= 10 and 0 <= z <= 10)                       # inside its cell
            self.assertTrue(0.5 - du - 1e-9 <= u <= 0.75 + du + 1e-9 and 0.25 - dv - 1e-9 <= v <= 0.5 + dv + 1e-9)
        xs = sorted(p[0] for p, *_ in verts)
        self.assertLess(xs[-1] - xs[0], 4)                                       # a speck, not the 10-unit diamond

    def test_a_pit_edge_keeps_its_lower_part_only(self):
        verts, _ = self.mesh((0, 35, 160, 79))   # (0, 50, 61): the lower part of a pit edge
        self.assertIn((10.0, 0.04, 10.0), [p for p, *_ in verts])               # MXL's bottom corner (80, 80)
        self.assertNotIn((0.0, 0.04, 0.0), [p for p, *_ in verts])              # the top corner (80, 0) is cut


class OverlappedSkirtTests(unittest.TestCase):
    """#3019: an upright tile's skirt reaches SKIRT_OVERLAP px above the floor line, where its curtain stops, so no
    pixel on that line is left to neither (the dark diamond-grid lines in game), and it shows the picture's own pixels."""
    import types
    LIFT, VIEW = 0.06, 1.5 ** 0.5
    WS = types.SimpleNamespace(KINK=80, PX_PER_UNIT=8.0, WALL_Y=80,
                               wound=lambda verts, n, base, faces: [tuple(base + i for i in f) for f in faces])
    SS = types.SimpleNamespace(ws=WS, SKIRT_LIFT=LIFT, VIEW_XZ_PER_Y=VIEW)
    RECT, UV = (20, -100, 150, 10), (0.25, 0.5, 0.75, 0.625)   # 130 x 110 px, from 20 px above the cell's top corner to 90 below

    def screen(self, p):   # the diamond-frame pixel the game camera shows a skirt point on (inverse of the vertex map)
        x, _y, z = p
        d = self.LIFT * self.VIEW
        return 80 + 8 * (x - z), 4 * (x - d + z - d)

    def covered(self, verts, tris, pt):
        def side(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        for t in tris:
            a, b, c = (self.screen(verts[i][0]) for i in t)
            s = (side(a, b, pt), side(b, c, pt), side(c, a, pt))
            if min(s) >= 0 or max(s) <= 0:
                return True
        return False

    def test_the_skirt_covers_both_sides_of_the_floor_line(self):
        verts, tris = S.overlapped_skirt(self.SS)(self.RECT, self.UV)
        top, bottom = self.RECT[1] + 80, self.RECT[3] + 80
        for x in range(self.RECT[0] + 1, self.RECT[2]):
            foot = abs(x - 80) / 2
            if not top < foot < bottom:
                continue
            for dy in (-S.SKIRT_OVERLAP + 0.05, -0.05, 0.0, 0.05, 1.0):   # the curtain draws rows above foot, the skirt now from foot - 1
                if top < foot + dy < bottom:
                    self.assertTrue(self.covered(verts, tris, (x, foot + dy)), (x, dy))
            if foot - S.SKIRT_OVERLAP - 0.5 > top:
                self.assertFalse(self.covered(verts, tris, (x, foot - S.SKIRT_OVERLAP - 0.5)))   # only the overlap: no more

    def test_every_vertex_samples_the_picture_pixel_it_shows(self):
        (x0, y0, x1, y1), (u0, v0, u1, v1) = self.RECT, self.UV
        verts, _ = S.overlapped_skirt(self.SS)(self.RECT, self.UV)
        for p, n, _t, (u, v) in verts:
            sx, sy = self.screen(p)
            self.assertEqual((p[1], n), (self.LIFT, (0.0, 1.0, 0.0)))
            self.assertAlmostEqual(u, u0 + (u1 - u0) * (sx - x0) / (x1 - x0))
            self.assertAlmostEqual(v, v0 + (v1 - v0) * (sy - (y0 + 80)) / (y1 - y0))

    def test_no_skirt_where_the_curtain_reaches_the_pictures_bottom(self):
        self.assertEqual(S.overlapped_skirt(self.SS)((0, -150, 160, -80), self.UV), ([], []))   # ends on the top corner's row
        verts, _ = S.overlapped_skirt(self.SS)((0, -150, 160, -60), self.UV)   # ends 20 rows below it: the middle 80 columns
        self.assertTrue(all(39 <= self.screen(p)[0] <= 121 for p, *_ in verts))


class CornerBackTests(unittest.TestCase):
    """#3019: an upright picture whose edge stands on a cell corner (column 0 or 160) leans its top back along the view line,
    so the next cell's corner piece (drawn later in classic) wins the post over a later wall layer's edge; the screen
    pixels, the foot on the floor line and the skirt stay where they were, and nothing is added."""
    import types
    S15 = 1.5 ** 0.5
    SS = types.SimpleNamespace(ws=types.SimpleNamespace(KINK=80, PX_PER_UNIT=8.0), LOWER_ORIENTATIONS=frozenset(range(16, 20)),
                               VIEW_XZ_PER_Y=S15)
    N, T, UV = (0.0, 1.0, 0.0), (0.7071, 0.0, -0.7071, -1.0), (0.0, 0.0)

    def vert(self, x_minus_z, y, x_plus_z=6.0):
        return (((x_plus_z + x_minus_z) / 2, y, (x_plus_z - x_minus_z) / 2), self.N, self.T, self.UV)

    def lean(self, key, rect, verts):
        got = S.corner_back(self.SS, lambda *a: (verts, ["tris"]))(self.types.SimpleNamespace(key=key), rect, None, "up", True)
        self.assertEqual(got[1], ["tris"])
        self.assertEqual(len(got[0]), len(verts))   # nothing added: no strip, no stub at an open end
        return [p for p, *_ in got[0]]

    def test_a_cell_corner_edge_leans_back_from_its_top_and_keeps_its_foot(self):
        verts = [self.vert(-10, 5.0), self.vert(-10, 0.0), self.vert(0, 4.0), self.vert(0, 0.0),   # column 0 and the kink
                 self.vert(-10, 0.06)]                                                            # a skirt vertex
        got = self.lean((4, 1, 3), (0, -128, 80, -24), verts)
        e = S.CORNER_BACK
        want = tuple(a - d for a, d in zip(verts[0][0], (e * self.S15, e, e * self.S15)))
        for g, w in zip(got[0], want):
            self.assertAlmostEqual(g, w)
        self.assertAlmostEqual(got[0][0] - got[0][2], -10)   # still on column 0: the same screen x
        self.assertEqual(got[1:], [p for p, *_ in verts[1:]])  # its foot, the kink and the skirt stay

    def test_the_far_corner_edge_too_and_only_cell_corner_edges_of_upright_tiles(self):
        verts = [self.vert(10, 5.0), self.vert(0, 5.0)]
        got = self.lean((3, 1, 3), (80, -141, 160, -30), verts)   # wall_3_1_3: its edge on column 160 leans, the kink cut not
        self.assertNotEqual(got[0], verts[0][0])
        self.assertEqual(got[1], verts[1][0])
        for key, rect in (((3, 1, 3), (80, -141, 150, -30)), ((0, 1, 5), (0, 0, 160, 79)), ((15, 0, 0), (0, 0, 160, 79)),
                          ((17, 2, 0), (0, 0, 160, 79))):        # an edge off the corner; floor, roof, lower wall
            self.assertEqual(self.lean(key, rect, verts), [p for p, *_ in verts])


class ExactScaleTests(unittest.TestCase):
    """#3019: D2R's vertex shader scales a model by exp2(13 w), not VertexScale (vs_models_v.bin), so the written scale
    must be a w step, a floor chunk's far border must not decode short of the next chunk's first cell, and two models of
    one chunk (its atlas bands) must decode a point they share to the same place."""
    import math
    import types

    @staticmethod
    def v(x, z):
        return ((x, 0.04, z), (0.0, 1.0, 0.0), (0.7071, 0.0, -0.7071, -1.0), (0.0, 0.0))

    def write(self, verts, least=160.0, alb="data/hd/env/texture/pd2r25d/x_floor0_alb"):
        got = []
        ws = self.types.SimpleNamespace(TILE=10.0, sprite_model=lambda d, v, t, x, pad=True: got.append(v) or (b"", 0, 0))
        S.exact_scale(ws, least, "_floor")(b"donor", verts, [(0, 1, 2)], {"alb": alb}, False)
        pts = [p for p, *_ in got[0]]
        return pts, max(1.0, max(abs(c) for p in pts for c in p))   # the scale MXL's sprite_model takes

    def decode(self, c, scale):   # as MXL writes (w, snorm16) and the game decodes: float32 exp2(13 w)
        import numpy as np
        w = round(self.math.log2(scale) / 13 * 32767)
        return float(np.float32(round(c / scale * 32767)) / np.float32(32767) * np.exp2(np.float32(13 * w / 32767)))

    def test_a_chunk_decodes_as_written_and_its_border_never_short(self):
        v = self.v
        verts = [v(0, 0), v(160, 0), v(160, 160), v(0, 160), v(70, 90)]   # a 16-cell chunk's corners
        w = round(self.math.log2(160) / 13 * 32767)
        self.assertLess(2 ** (w * 13 / 32767), 160)                        # MXL's w: the game's chunk is 0.009 short
        pts, scale = self.write(verts)
        self.assertEqual(pts[:5], [p for p, *_ in verts])                  # the mesh's own vertices are untouched
        w = round(self.math.log2(scale) / 13 * 32767)
        self.assertAlmostEqual(2 ** (w * 13 / 32767), scale, places=9)     # exp2(13 w) gives the scale back
        self.assertGreaterEqual(scale, 160)
        self.assertGreaterEqual(self.decode(160, scale), 160)              # the border meets or overlaps

    def test_two_bands_of_one_chunk_decode_a_shared_border_alike(self):
        v = self.v
        _, a = self.write([v(0, 0), v(160, 160), v(70, 90)])               # one band reaches the chunk's far border
        _, b = self.write([v(0, 0), v(130, 130), v(70, 90)])               # another stops at cell 13
        _, c = self.write([v(0, 0), v(28.9, 7.2), v(5, 9)], alb="data/hd/env/texture/pd2r25d/wallsprite/t/x_alb")
        self.assertEqual(a, b)
        self.assertLess(c, 30)                                             # a wall keeps its own, finer step
        for x in (70, 90, 130):
            self.assertEqual(self.decode(x, a), self.decode(x, b))

    def test_a_model_past_the_shared_scale_takes_its_own_step(self):
        v = ((1.0, 0.5, 0.25), (0.0, 1.0, 0.0), (0.7071, 0.0, -0.7071, -1.0), (0.0, 0.0))
        pts, scale = self.write([v, v, v], least=0.5)
        self.assertEqual((len(pts), scale), (3, 1.0))                      # 1.0 = exp2(0): w 0, on a step: nothing added


class LevelColumnsTests(unittest.TestCase):
    def test_an_act_v_test_row_draws_no_edges(self):
        """PD2 194 Imperial Boss Map (Act V, DrawEdges 1) crashed the warp at D2R+0x21D111 (#2350)."""
        imperial = {"Id": "194", "Act": "4", "DrawEdges": "1", "Pal": "4"}
        self.assertEqual(S.level_columns(imperial, ["Pal", "DrawEdges"]), {"Pal": "4", "DrawEdges": "0"})
        desert = {"Id": "194", "Act": "1", "DrawEdges": "1"}   # acts 1-3 have an edge tile: kept
        self.assertEqual(S.level_columns(desert, ["DrawEdges"]), {"DrawEdges": "1"})


class FogWashTests(unittest.TestCase):
    """#3079: classic's additive Fog objects as a white blended layer over the floor art."""

    def test_the_fog_presets_of_the_map_act_only(self):
        text = "Index\tAct\tObjectClass\n23\t4\tFog\n23\t3\tTorch\n107\t3\tfog\n5\t5\tFog\n"
        self.assertEqual(S.fog_ids(text, 4), {23})
        self.assertEqual(S.fog_ids(text, 3), {107})

    def test_the_layer_gives_classic_additive_light_over_any_floor(self):
        import numpy as np
        floor = np.array([0.0, 100.0, 200.0, 250.0, 255.0])
        fog = np.array([30.0, 30.0, 30.0, 30.0, 30.0])
        a = S.fog_alpha(fog, floor)
        np.testing.assert_allclose(floor + a * (255 - floor), np.minimum(255, floor + fog), atol=1e-4)
        self.assertTrue(((a >= 0) & (a <= 1)).all())

    def test_the_sprite_is_soft_to_its_grown_box(self):
        import numpy as np
        pal = np.zeros((256, 3))
        pal[7] = 40
        frames = (-10, -5, 20, 10, [(-10, -5, 20, 10, bytes([7]) * 200)])   # one frame, a hard 20 x 10 box of 40
        dx0, dy0, spr = S.fog_sprite(frames, pal)
        r = 3 * S.FOG_BLUR
        self.assertEqual((dx0, dy0, spr.shape), (-10 - r, -5 - r, (1, 10 + 2 * r, 20 + 2 * r)))   # one frame
        self.assertAlmostEqual(float(spr.sum()), 40 * 200, delta=1)    # the same light, spread
        self.assertLess(float(max(spr[0, 0].max(), spr[0, :, 0].max())), 0.5)
        self.assertLess(float(np.abs(np.diff(spr[0], axis=1)).max()), 20)   # was a step of 40

    def test_each_object_shows_one_whole_frame_neighbours_differ(self):
        phases = {S.fog_frame(u, v, 39) for u in range(5) for v in range(5)}
        self.assertGreater(len(phases), 15)   # 25 places in 39 frames: ~18 expected
        self.assertTrue(all(0 <= f < 39 for f in phases))

    @unittest.skipUnless(os.environ.get("PD2R_MXL") and os.environ.get("PD2R_D2R_EXTRACT"),
                         "trusted-tier: set PD2R_MXL and PD2R_D2R_EXTRACT")
    def test_the_wash_donor_draws_its_full_alpha(self):
        sys.path.insert(0, str(Path(os.environ["PD2R_MXL"]) / "tools"))
        import d2r_model as dm
        blob = (Path(os.environ["PD2R_D2R_EXTRACT"]) / (S.FOG_DONOR + "_lod0.model")).read_bytes()
        def values(b):
            out, todo, seen = [], list(dm.parse_tree(dm.Gr2File.read(b))["Materials"]), set()
            while todo:
                o = todo.pop()
                if id(o) in seen:
                    continue
                seen.add(id(o))
                if isinstance(o, dm.Variant):
                    todo.append(o.obj)
                elif isinstance(o, dm.Obj):
                    out += [o.f["AlphaIntensity"]] if "AlphaIntensity" in o.f else []
                    todo += o.f.values()
                elif isinstance(o, list):
                    todo += o
            return out
        self.assertAlmostEqual(values(blob)[0], 0.8, places=5)          # D2R's stock decal strength
        self.assertEqual(values(S.fog_donor(blob)), [S.FOG_INTENSITY])

    def test_the_floor_level_is_the_median_without_the_white_void(self):
        import numpy as np
        hist = np.zeros(256)
        hist[100], hist[180], hist[200], hist[255] = 10, 30, 10, 500   # void tiles (white) outnumber the floor
        self.assertEqual(S.fog_floor(hist), 180)
        self.assertEqual(S.fog_floor(np.eye(256)[255] * 9), 0)          # only white: as over black

    def test_a_chunk_without_fog_over_it_gets_no_layer(self):
        import numpy as np
        sprite = (-10, -5, np.full((1, 10, 20), 50.0, np.float32))
        self.assertIsNone(S.fog_chunk(0, 0, 2, [], sprite, 0, texels=8))
        self.assertIsNone(S.fog_chunk(5, 5, 2, [(5, 5)], sprite, 0, texels=8))   # cell (1, 1): chunk (0, 0) only

    def test_the_layer_sits_under_its_object_and_fades_from_it(self):
        import numpy as np
        sprite = (-40, -20, np.full((1, 40, 80), 60.0, np.float32))
        a = S.fog_chunk(0, 0, 2, [(5, 5)], sprite, 0, texels=9)   # sub-tile (5, 5): the corner of cells (0, 0)-(1, 1)
        self.assertIsNotNone(a)
        self.assertEqual(a.shape, (9, 9))
        self.assertEqual(int(a[4, 4]), 60)                       # the texel at that corner, as over a black floor
        self.assertEqual(int(a[0, 8]), 0)                        # the far corner of the chunk: no sprite reaches it
        self.assertEqual(int(S.fog_chunk(0, 0, 2, [(5, 5)], sprite, 195, texels=9)[4, 4]), 255)   # 60 over 195: white

    def test_neighbour_chunks_meet_with_no_edge(self):
        import numpy as np
        yy, xx = np.mgrid[0:81, 0:161]
        spr = np.maximum(0, 40 - np.hypot((xx - 80) / 2, yy - 40)).astype(np.float32)   # soft, like the Fog sprite
        objs = [(10, 3), (9, 6), (11, 9)]                       # on the edge X = 2 between chunks (0, 0) and (1, 0)
        a, b = (S.fog_chunk(c, 0, 2, objs, (-80, -40, spr[None]), 150, texels=33) for c in (0, 1))
        self.assertGreater(int(a[:, -1].max()), 50)
        np.testing.assert_array_equal(a[:, -1], b[:, 0])         # the shared edge, texel for texel
        self.assertLess(int(np.abs(np.diff(a.astype(int), axis=1)).max()), 40)   # no step inside either

    def test_the_quad_covers_the_chunk_over_the_floor_art(self):
        ws = argparse.Namespace(TILE=10.0, wound=lambda verts, n, base, faces: faces)
        verts, tris = S.fog_mesh(ws, 16, texels=4)
        self.assertEqual(sorted((v[0][0], v[0][2]) for v in verts), [(0, 0), (0, 160), (160, 0), (160, 160)])
        uv = {(v[0][0], v[0][2]): v[3] for v in verts}
        self.assertEqual((uv[(0, 0)], uv[(160, 160)]), ((0.125, 0.125), (0.875, 0.875)))   # the edge texels' centres
        self.assertTrue(all(v[0][1] == S.FOG_LIFT for v in verts))
        self.assertEqual(len(tris), 2)

if __name__ == "__main__":
    unittest.main()

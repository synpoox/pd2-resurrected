"""pd2_art_register (#2921) and the vendored pd2_art_mxl on a synthetic export: a sheet drawn from the current 4x
cells registers back onto them through a shift, a scale and a moved detail, the colour lock holds a brighter painting
to the cell, the gates and the scale range reject what they must, and the store keeps objects immutable."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_art_mxl as MXL  # noqa: E402
import pd2_art_register as R  # noqa: E402

GREY, G = 104, 0.7          # the sheet's grey; the scale the guide draws a 4x cell at


def export(root: Path) -> tuple:
    """(export dir, up dir, {tile: 4x cell}) with a floor atlas (one seamless diamond) and a wall atlas (one cell)."""
    from PIL import Image
    rng = np.random.default_rng(7)
    ex, up = root / "export", root / "up"
    ex.mkdir(), up.mkdir()
    yy, xx = np.mgrid[0:79, 0:160].astype(np.float32) + 0.5
    u, v = xx / 160 + yy / 80, xx / 160 - yy / 80
    floor = np.zeros((96, 168, 4), np.uint8)
    tex = 110 + 40 * np.sin(2 * np.pi * u) + 30 * np.cos(2 * np.pi * v) + 12 * np.sin(6 * np.pi * u)
    floor[4:83, 4:164, :3] = np.clip(tex, 0, 255)[..., None] * np.array([1.0, 0.9, 0.8])
    floor[4:83, 4:164, 3] = (np.abs(xx - 80) / 80 + np.abs(yy - 39.5) / 39.5 <= 1) * 255
    wall = np.zeros((108, 48, 4), np.uint8)
    blocks = rng.integers(60, 200, (10, 4, 3)).repeat(10, 0).repeat(10, 1)
    wall[4:104, 4:44, :3] = blocks
    wall[4:104, 4:44, 3] = 255
    cells = {}
    for name, px, tile, rect in (("t_floor", floor, "f", [0, 0, 160, 79]), ("wallgrp", wall, "w", [0, -100, 40, 0])):
        Image.fromarray(px).save(ex / f"{name}_atlas.png")
        (ex / f"{name}_atlas.json").write_text(json.dumps({"atlas": name, "size": list(px.shape[1::-1]),
                                                           "tiles": {tile: {"atlas_xy": [4, 4], "sprite_rect": rect}}}))
        big = np.kron(px, np.ones((4, 4, 1), np.uint8))
        Image.fromarray(big).save(up / f"{name}_atlas.png")
        w, h = rect[2] - rect[0], rect[3] - rect[1]
        cells[tile] = big[16:16 + h * 4, 16:16 + w * 4]
    return ex, up, cells


def draw(sheet: np.ndarray, cell: np.ndarray, at: tuple, scale: float = G, roll=(0, 0), lift: float = 0) -> list:
    """The 4x cell drawn on grey into the sheet at `at`, `scale` x (its detail rolled, brightened) -> its guide_box."""
    from PIL import Image
    rgb = np.roll(cell[..., :3].astype(np.float32), roll, (0, 1)) + lift
    a = cell[..., 3:].astype(np.float32) / 255
    px = np.clip(rgb * a + GREY * (1 - a), 0, 255).astype(np.uint8)
    w, h = round(cell.shape[1] * scale), round(cell.shape[0] * scale)
    sheet[at[1]:at[1] + h, at[0]:at[0] + w] = np.asarray(Image.fromarray(px).resize((w, h), Image.Resampling.LANCZOS))
    return [at[0], at[1], at[0] + cell.shape[1] * G, at[1] + cell.shape[0] * G]


def blank() -> np.ndarray:
    return np.full((R.ROWS * R.SLOT, R.COLS * R.SLOT, 3), GREY, np.uint8)


class RegisterTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ex, self.up, self.cells = export(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def run_sheet(self, sheet, entries):
        layout = {"name": "t", "entries": entries}
        return R.sheet(layout, sheet, self.ex, self.up)

    def entry(self, tile, box):
        return {"atlas": "t_floor" if tile == "f" else "wallgrp", "tile": tile, "guide_box": box}

    def test_identity_shift_and_scale_register(self):
        s = blank()
        boxes = [draw(s, self.cells["f"], (30, 140)),                      # as the guide drew it
                 draw(s, self.cells["f"], (512 + 50, 200)),                # moved inside its slot
                 draw(s, self.cells["w"], (1024 + 180, 60)),
                 draw(s, self.cells["f"], (10, 512 + 120), scale=G * 1.1),  # painted larger than the guide
                 draw(s, self.cells["w"], (512 + 200, 512 + 120), scale=G * 0.85)]
        boxes[1] = [512 + 30, 140, 512 + 30 + 640 * G, 140 + 316 * G]     # its guide_box is where the guide had it
        rows, arts, _ = self.run_sheet(s, [self.entry(t, b) for t, b in zip("ffwfw", boxes)])
        for r in rows:
            self.assertEqual(r["problems"], [], r)
            self.assertLessEqual(r["offset_px"], R.OFFSET_MAX)
            self.assertLess(abs(r["luma_shift"]), 0.5)
            self.assertLess(r["de00"], 0.5)
        for i, r in enumerate(rows):
            cell = self.cells[r["tile"]]
            np.testing.assert_array_equal(arts[i][..., 3], cell[..., 3])   # the pipeline's alpha, always
            op = cell[..., 3] == 255
            self.assertLess(np.abs(arts[i][..., :3][op].astype(float) - cell[..., :3][op]).mean(), 12)

    def test_moved_detail_is_fitted_and_far_detail_fails(self):
        s = blank()
        a = draw(s, self.cells["w"], (180, 60), roll=(5, 0))         # detail 5 px (at 4x) down, silhouette in place
        b = draw(s, self.cells["w"], (512 + 180, 60), roll=(40, 0))  # 40 px: not this tile's detail any more
        rows, arts, _ = self.run_sheet(s, [self.entry("w", a), self.entry("w", b)])
        self.assertEqual(rows[0]["problems"], [])
        self.assertLessEqual(abs(rows[0]["fit_move"][0] + 5), 1, rows[0])
        self.assertIn(0, arts)
        self.assertTrue(any("off its cell" in p for p in rows[1]["problems"]), rows[1])
        self.assertNotIn(1, arts)

    def test_owner_accepted_moved_keeps_the_art_where_it_landed(self):   # #2926
        s = blank()
        b = draw(s, self.cells["w"], (180, 60), roll=(40, 0))
        entry = self.entry("w", b)
        sha = R.sheet({"name": "t", "entries": [entry]}, s, self.ex, self.up)[0][0]["tile_sha256"]
        rows, arts, _ = R.sheet({"name": "t", "entries": [entry]}, s, self.ex, self.up, {sha: {"gate": "moved", "reason": "r"}})
        self.assertEqual(rows[0]["problems"], [])
        self.assertEqual(rows[0]["fit_move"], [0, 0])
        self.assertEqual(rows[0]["accepted"]["problems"], ["moved"])
        self.assertIn(0, arts)

    def test_wrong_scale_fails(self):
        s = blank()
        box = draw(s, self.cells["f"], (40, 160), scale=G * 0.5)
        box[2:] = [40 + 640 * G, 160 + 316 * G]
        rows, arts, _ = self.run_sheet(s, [self.entry("f", box)])
        self.assertTrue(any("moved or resized" in p for p in rows[0]["problems"]), rows[0])
        self.assertEqual(arts, {})

    def test_a_detached_speck_does_not_set_the_scale(self):   # #3037: one dot at a cell's far edge doubled its box
        from PIL import Image
        wall = np.zeros((108, 88, 4), np.uint8)
        wall[4:104, 4:44] = self.cells["w"][::4, ::4]   # the body, then a 2 px speck 36 px right of it
        wall[50:52, 82:84] = (20, 20, 20, 255)
        Image.fromarray(wall).save(self.ex / "speck_atlas.png")
        (self.ex / "speck_atlas.json").write_text(json.dumps({"atlas": "speck", "size": [88, 108],
                                                             "tiles": {"s": {"atlas_xy": [4, 4], "sprite_rect": [0, -100, 80, 0]}}}))
        Image.fromarray(np.kron(wall, np.ones((4, 4, 1), np.uint8))).save(self.up / "speck_atlas.png")
        s = blank()
        boxes = []
        for at, scale in (((100, 40), G), ((512 + 100, 40), G * 0.5)):   # the body painted right-sized, then resized
            draw(s, self.cells["w"], at, scale)
            boxes.append([at[0], at[1], at[0] + 320 * G, at[1] + 400 * G])
        rows, arts, _ = self.run_sheet(s, [{"atlas": "speck", "tile": "s", "guide_box": b} for b in boxes])
        self.assertEqual(rows[0]["problems"], [], rows[0])
        self.assertIn(0, arts)
        self.assertTrue(any("moved or resized" in p for p in rows[1]["problems"]), rows[1])
        slot = np.full((R.SLOT, R.SLOT, 3), GREY, np.uint8)   # a cell in parts: each part under PIECE_MIN, all over it
        for x in (40, 200, 360):
            slot[100:140, x:x + 20] = 30
        self.assertEqual(R.piece(slot)[1], (40, 100, 380, 140))
        with self.assertRaises(R.RegisterError):
            R.piece(np.where(np.arange(R.SLOT)[None, :, None] < 100, slot, GREY).astype(np.uint8))
        noise = np.full((R.SLOT, R.SLOT, 3), GREY, np.uint8)   # 40 specks of 60 px: over PIECE_MIN in all, still no piece
        for i in range(40):
            noise[20 + i // 8 * 60:30 + i // 8 * 60, 20 + i % 8 * 50:26 + i % 8 * 50] = 30
        with self.assertRaises(R.RegisterError):
            R.piece(noise)

    def test_a_kept_speck_under_the_pieces_cut_does_not_read_as_a_resize(self):   # #3047: siege wall_7_18_0
        B = np.zeros((200, 500, 4), np.uint8)
        B[:, :300, :3] = (20 + (np.arange(300) // 10 % 2) * 40)[None, :, None]   # striped body, 60000 px
        B[:, :300, 3] = 255
        B[100:120, 480:496] = (30, 30, 30, 255)   # 320 px: over SPECK of the cell, under piece()'s 0.8% of the body
        self.assertTrue(R.SPECK * (60000 + 320) < 320 < 0.008 * 60000)
        slot = np.full((R.SLOT, R.SLOT, 3), GREY, np.uint8)
        slot[100:260, 20:260] = R.resize(np.ascontiguousarray(B[:, :300, :3]), (240, 160))   # painted at the guide's 0.8
        slot[180:196, 404:417] = 30   # the painting keeps the speck (208 px), piece() drops it
        self.assertEqual(R.piece(slot)[1], (20, 100, 260, 260))
        cand, box, k, move = R.register(slot, B, (0.8, 0.8))
        self.assertEqual(box, [20, 100, 260, 260])
        self.assertAlmostEqual(k, 1.25, places=2)
        self.assertLessEqual(max(map(abs, move)), 2)

    def test_a_speck_in_scale_range_does_not_squeeze_the_fit(self):   # #3076: hellcaves lava floors
        B = np.zeros((200, 500, 4), np.uint8)
        B[:, :300, :3] = (20 + (np.arange(300) // 10 % 2) * 40)[None, :, None]
        B[:, :300, 3] = 255
        B[100:120, 330:346] = (30, 30, 30, 255)   # full box 346 wide: the body alone reads 0.87 of the guide, in range
        slot = np.full((R.SLOT, R.SLOT, 3), GREY, np.uint8)
        slot[100:260, 20:260] = R.resize(np.ascontiguousarray(B[:, :300, :3]), (240, 160))
        _cand, _box, k, move = R.register(slot, B, (0.8, 0.8))
        self.assertAlmostEqual(k, 1.25, places=2)
        self.assertLessEqual(max(map(abs, move)), 2)

    def test_lock_holds_a_brighter_painting(self):
        s = blank()
        rows, arts, _ = self.run_sheet(s, [self.entry("f", draw(s, self.cells["f"], (30, 140), lift=40)),
                                           self.entry("w", draw(s, self.cells["w"], (512 + 180, 60), lift=-35))])
        for r in rows:
            self.assertEqual(r["problems"], [], r)
            self.assertLess(abs(r["luma_shift"]), R.LUMA_SHIFT_MAX)

    def test_gates_catch_a_colour_shift_and_alpha_change(self):
        S = np.zeros((79, 160, 4), np.uint8)
        S[..., :3], S[..., 3] = 120, 255
        B = np.kron(S, np.ones((4, 4, 1), np.uint8))
        out = B.copy()
        out[..., 0] = 160
        out[0, 0, 3] = 0
        problems, m = R.gates("x", S, B, out, B[..., :3].astype(np.float32), R.U.FLOOR_GROWN)
        self.assertTrue(any("alpha differs" in p for p in problems))
        self.assertTrue(any("dE00" in p for p in m["report_only"]))   # #2925: reported, not a failure
        self.assertTrue(any("luma shift" in p for p in m["report_only"]))
        self.assertFalse(any("dE00" in p or "luma" in p for p in problems))
        self.assertGreater(m["de00"], R.DE00_MAX)

    def test_de00_reference_pair(self):
        # Sharma, Wu, Dalal (2005) test data, pair 1
        self.assertAlmostEqual(R.de00((50, 2.6772, -79.7751), (50, 0, -82.7485)), 2.0425, places=4)
        self.assertAlmostEqual(R.de00(R.lab((10, 200, 30)), R.lab((10, 200, 30))), 0.0)

    def test_coarse_luma_is_kept_per_block(self):   # #2924: pd2_art_qa holds every map cell's mean luma to 1.0
        rng = np.random.default_rng(3)
        B = np.dstack([rng.integers(40, 200, (316, 640, 3)), np.full((316, 640), 255)]).astype(np.uint8)
        px = B.copy()
        px[:80, :160, :3] += 6                                    # one block brighter, the tile mean barely moves
        px[100:, 300:, :3] = np.clip(px[100:, 300:, :3].astype(int) + rng.integers(-30, 30, (216, 340, 3)), 0, 255)
        self.assertGreater(R.local_shift(px, B), R.LOCAL_LUMA_MAX)
        R.keep_coarse(px, B, 1.4)
        self.assertLess(R.local_shift(px, B), 0.5 * R.LOCAL_LUMA_MAX)
        self.assertGreater(np.abs(px.astype(int) - B).mean(), 3, "fine painted detail stays")

    def test_keep_rim_matches_edge_columns_to_the_cell_and_only_there(self):   # #2927
        h, w = 60, 120
        B = np.zeros((h, w, 4), np.uint8)
        B[..., :3], B[..., 3] = 60, 255
        px = B.copy()
        px[:, :6, :3] = 120                      # a bright line along the left edge
        px[:, -6:, :3] = 30                      # a dark one along the right
        before = px.copy()
        R.keep_rim(px, B)
        for edge in (px[:, :3, :3], px[:, -3:, :3]):
            self.assertLess(abs(float(edge.mean()) - 60), 3)
        self.assertTrue((px[:, R.RIM + 2:w - R.RIM - 2] == before[:, R.RIM + 2:w - R.RIM - 2]).all())   # the interior is untouched
        self.assertTrue((px[..., 3] == 255).all())                                                      # alpha never changes

    def test_keep_rim_takes_out_a_rim_that_varies_by_row(self):   # #3045: one shift per depth left the bright rows
        h, w = 240, 120
        B = np.zeros((h, w, 4), np.uint8)
        B[..., :3], B[:, 10:, 3] = 60, 255
        B[::3, 9, 3] = 60                                        # a soft 1 px fringe on a third of the rows
        px = B.copy()
        lift = np.clip(40 * np.sin(np.arange(h) / 12), 0, None)   # bright in some rows, none in others
        px[:, 9:13, :3] = (60 + lift[:, None, None]).astype(np.uint8)
        R.keep_rim(px, B)
        edge = R.U._lum(px)[:, 10] - R.U._lum(B)[:, 10]
        self.assertLess(np.percentile(edge, 90), 6, "the bright rows lose their rim")
        self.assertLess(np.mean(np.abs(edge) > 8), 0.1)
        self.assertTrue((px[:, R.RIM + 12:w - R.RIM - 2] == B[:, R.RIM + 12:w - R.RIM - 2]).all())
        self.assertTrue((px[..., 3] == B[..., 3]).all())

    def test_keep_rim_leaves_a_piece_without_a_rim_byte_for_byte(self):   # #3045: only sides that read as a line change
        rng = np.random.default_rng(3)
        B = np.zeros((200, 100, 4), np.uint8)
        B[..., :3], B[:, 5:95, 3] = 70, 255
        px = B.copy()
        px[..., :3] = np.clip(70 + rng.integers(-6, 7, (200, 100, 3)), 0, 255)
        before = px.copy()
        R.keep_rim_rows(px, B)
        self.assertTrue((px == before).all())

    def test_sheet_keeps_the_rim_of_every_piece_but_no_floor(self):   # #3018: opt-in left Act 1 joins with lines
        s = blank()
        entries = [self.entry("f", draw(s, self.cells["f"], (30, 140))), self.entry("w", draw(s, self.cells["w"], (1024 + 180, 60)))]
        seen, real = [], R.keep_rim
        R.keep_rim = lambda px, B: seen.append(px.shape) or real(px, B)
        try:
            self.run_sheet(s, entries)
        finally:
            R.keep_rim = real
        self.assertEqual(seen, [self.cells["w"].shape])

    def test_a_flat_one_colour_floor_keeps_its_cell_when_owner_accepted(self):   # #3049: raised "no area to lock"
        from PIL import Image
        for d in (self.ex, self.up):   # the floor diamond in one flat dark colour, which the lock leaves to the cell
            p = d / "t_floor_atlas.png"
            px = np.asarray(Image.open(p)).copy()
            px[..., :3] = 48
            Image.fromarray(px).save(p)
        cell = self.cells["f"].copy()
        cell[..., :3] = 48
        s = blank()
        entry = self.entry("f", draw(s, cell, (30, 140), lift=6))
        rows, arts, _ = self.run_sheet(s, [entry])
        self.assertEqual(arts, {})
        self.assertTrue(any("no area to lock" in p for p in rows[0]["problems"]), rows[0])
        rows, arts, _ = R.sheet({"name": "t", "entries": [entry]}, s, self.ex, self.up,
                                {rows[0]["tile_sha256"]: {"gate": "flat", "reason": "r"}})
        self.assertEqual(rows[0]["problems"], [])
        self.assertEqual(rows[0]["accepted"]["reason"], "r")
        np.testing.assert_array_equal(arts[0], cell)   # the 4x cell, painting ignored

    def test_tile_sha_ignores_hidden_rgb(self):
        S = np.zeros((4, 4, 4), np.uint8)
        S[1:3, 1:3] = 200
        T = S.copy()
        T[0, 0, :3] = 99
        self.assertEqual(R.tile_sha(S), R.tile_sha(T))
        T[1, 1, 0] = 1
        self.assertNotEqual(R.tile_sha(S), R.tile_sha(T))

    def test_void_floor_cleared_by_vendored_mxl(self):
        S = np.zeros((79, 160, 4), np.uint8)
        S[..., 3] = (MXL.diamond_alpha(79, 160, 1, 2.0) > 127) * 255
        S[..., :3] = 6
        px = np.kron(S, np.ones((4, 4, 1), np.uint8))
        px[..., :3] = 9
        R.correct(px, S, [0, 0, 160, 79], True)
        self.assertEqual(int(px[..., :3].max()), 0)

    def test_owner_accepted_list_keeps_a_named_gate_miss_and_records_it(self):   # #2925
        s = blank()
        box = draw(s, self.cells["w"], (180, 60))
        from PIL import Image
        import unittest.mock
        Image.fromarray(s).save(self.root / "raw.png")
        ent = self.entry("w", box)
        (self.root / "l.json").write_text(json.dumps({"name": "t", "entries": [ent]}))
        base = ["sheet", "--layout", str(self.root / "l.json"), "--raw", str(self.root / "raw.png"), "--export",
                str(self.ex), "--up", str(self.up), "--store", str(self.root / "store")]
        real = R.gates

        def miss(*a):
            return real(*a)[0] + ["t/1: seam where it meets its neighbours (step ratio 1.74)"], real(*a)[1]
        with unittest.mock.patch.object(R, "gates", miss):
            self.assertEqual(R.main(base + ["--accepted", str(self.root / "none.json"), "--out", str(self.root / "a.json")]), 1)
            sha = json.loads((self.root / "a.json").read_text())["entries"][0]["tile_sha256"]
            for gate, want in (("halo", 1), ("seam", 0)):   # only the named gate is accepted, for this tile only
                (self.root / "acc.json").write_text(json.dumps({sha: {"gate": gate, "reason": "owner accepted test"}}))
                self.assertEqual(R.main(base + ["--accepted", str(self.root / "acc.json"), "--out", str(self.root / f"{gate}.json")]), want)
        row = json.loads((self.root / "seam.json").read_text())["entries"][0]
        self.assertEqual(row["accepted"]["reason"], "owner accepted test")
        self.assertIn("art_sha256", row)

    def test_cli_stores_art_and_provenance_immutably(self):
        s = blank()
        box = draw(s, self.cells["w"], (180, 60))
        from PIL import Image
        Image.fromarray(s).save(self.root / "raw.png")
        (self.root / "l.json").write_text(json.dumps({"name": "t", "entries": [self.entry("w", box)]}))
        (self.root / "meta.json").write_text(json.dumps({"prompt": "p", "model": "m"}))
        store = self.root / "store"
        base = ["sheet", "--layout", str(self.root / "l.json"), "--raw", str(self.root / "raw.png"), "--export",
                str(self.ex), "--up", str(self.up), "--store", str(store), "--meta", str(self.root / "meta.json")]
        self.assertEqual(R.main(base + ["--out", str(self.root / "rep.json")]), 0)
        rep = json.loads((self.root / "rep.json").read_text())
        art = rep["entries"][0]["art_sha256"]
        obj = store / "objects" / "sha256" / art[:2] / art
        for sha in (art, rep["provenance_sha256"]):
            self.assertTrue((store / "objects" / "sha256" / sha[:2] / sha).is_file())
        self.assertEqual(rep["meta"], {"prompt": "p", "model": "m"})
        self.assertEqual(list((store / "tmp").iterdir()), [])
        self.assertEqual(R.main(base + ["--out", str(self.root / "rep2.json")]), 0)   # same bytes, same objects
        self.assertEqual(json.loads((self.root / "rep2.json").read_text())["provenance_sha256"], rep["provenance_sha256"])
        art_bytes = obj.read_bytes()
        # --out never replaces a file, and never lands in the store, dry run or not
        for out, dry in ((obj, []), (obj, ["--dry-run"]), (store / "x.json", ["--dry-run"]), (self.root / "rep.json", [])):
            with self.assertRaises(SystemExit):
                R.main(base + dry + ["--out", str(out)])
        self.assertEqual(obj.read_bytes(), art_bytes)
        self.assertFalse((store / "x.json").exists())
        obj.write_bytes(b"corrupt")
        with self.assertRaises(SystemExit):
            R.main(base + ["--out", str(self.root / "rep3.json")])
        self.assertEqual(obj.read_bytes(), b"corrupt")   # never rewritten

    def test_cli_needs_a_store(self):
        argv = ["sheet", "--layout", "l", "--raw", "r", "--export", "e", "--up", "u", "--dry-run"]
        env = os.environ.pop("PD2R_ART_STORE", None)
        try:
            with self.assertRaises(SystemExit) as cm:
                R.main(argv)
            self.assertIn("no art store", str(cm.exception.code))
        finally:
            if env is not None:
                os.environ["PD2R_ART_STORE"] = env


if __name__ == "__main__":
    unittest.main()

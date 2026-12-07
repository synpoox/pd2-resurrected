"""pd2_art_coverage (#2937): coverage counts, art step freshness and metrics from a synthetic 2.5D cache."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_upscale as U
import pd2_art_coverage as cov
from pd2_art_register import tile_sha

N = 32   # 1x tile side


def tile(seed):
    r = np.random.default_rng(seed)
    a = np.zeros((N, N, 4), np.uint8)
    a[..., :3] = r.integers(30, 220, (N, N, 3))
    a[..., 3] = 255
    return a


def big(t, seed):
    """A textured 4x picture of tile t (alpha upscaled, colour noise at 4 px blocks)."""
    r = np.random.default_rng(seed)
    a = np.zeros((N * 4, N * 4, 4), np.uint8)
    a[..., :3] = np.kron(r.integers(40, 200, (N, N, 3)).astype(np.uint8), np.ones((4, 4, 1), np.uint8))
    a[..., 3] = np.kron(t[..., 3], np.ones((4, 4), np.uint8))
    return a


def step(root: Path, key: str, files: dict) -> Path:
    o = root / "maps" / key / "out"
    o.mkdir(parents=True)
    (o.parent / ".done").write_text(key, encoding="utf-8")
    for rel, v in files.items():
        p = o / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(v, np.ndarray):
            Image.fromarray(v, "RGBA").save(p)
        else:
            p.write_text(json.dumps(v), encoding="utf-8")
    return o


class Coverage(unittest.TestCase):
    def build(self, root: Path, art_px, art_rows):
        t0, t1 = tile(1), tile(2)
        small = np.concatenate([t0, t1], 1)
        table = {"tiles": {"a": {"atlas_xy": [0, 0], "sprite_rect": [0, 0, N, N]},
                           "b": {"atlas_xy": [N, 0], "sprite_rect": [0, 0, N, N]}}}
        s1 = step(root, "s1", {"1x/manifest.json": {"name": "pd2r25d/foo.ds1"}, "export/x_atlas.json": table,
                               "export/x_atlas.png": small})
        upx = np.concatenate([big(t0, 3), big(t1, 4)], 1)
        ujs = {"atlases": {"x": {"in_png": U.sha(s1 / "export/x_atlas.png")}}}
        step(root, "up", {"upscale.json": ujs, "x_atlas.png": upx})
        rem = upx.copy()
        rem[:, :N * 4] = art_px(upx[:, :N * 4])
        step(root, "art", {"upscale.json": ujs, "x_atlas.png": rem,
                           "art.json": {"atlases": {"x": {"art": art_rows, "halo_max": 1.5, "seam_ratio_max": None}}}})
        man = root / "manifest.json"
        man.write_text(json.dumps({"tiles": {tile_sha(t0): {"art": "f" * 64, "maps": ["foo"], "size": [N * 4, N * 4]}}}),
                       encoding="utf-8")
        s, u, a = cov.index(root / "maps")
        return cov.layout("foo", s["foo"], u, a, man, {tile_sha(t1)}, {tile_sha(t1): {"gate": "not painted"}})

    def test_counts_current_and_clean_metrics(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.build(Path(d), lambda p: p, {"a": "f" * 64})
        self.assertEqual((r["tiles"], r["remastered"], r["stock"], r["stock_owner_accepted"], r["planned_without_row"]),
                         (2, 1, 1, 1, 1))
        self.assertEqual(r["art"], "current")
        m = r["metrics"]
        self.assertEqual(m["cells"], 1)
        self.assertTrue(all(m["pass"].values()), m)
        self.assertIn("| foo | 2 | 1 (0) | 1 (1) | 1 | current |", cov.table([r]))
        json.dumps(r)   # the --json report must serialise

    def test_shifted_dark_art_misses_and_old_rows_are_stale(self):
        def bad(p):
            q = p.copy()
            q[..., :3] = np.roll(p[..., :3], 8, 1) // 2
            return q
        with tempfile.TemporaryDirectory() as d:
            r = self.build(Path(d), bad, {"a": "e" * 64})
        self.assertEqual(r["art"], "stale")
        self.assertFalse(r["metrics"]["pass"]["registration"])
        self.assertFalse(r["metrics"]["pass"]["colour"])
        self.assertIn("miss: reg,col", cov.table([r]))
        self.assertEqual(cov.not_current([r, {"layout": "x", "art": "current", "planned_without_row": 0},
                                          {"layout": "z", "art": "none", "planned_without_row": 0}]), ["foo", "z"])

    def test_no_rows_passes_only_without_a_plan(self):
        self.assertEqual(cov.not_current([{"layout": "unplanned", "art": "-", "planned_without_row": 0}]), [])
        self.assertEqual(cov.not_current([{"layout": "planned", "art": "-", "planned_without_row": 12}]), ["planned"])


if __name__ == "__main__":
    unittest.main()

"""pd2_25d_assemble (#3082): 4x atlases cut from cached cells, and the export of the tiles none holds."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_assemble as M  # noqa: E402

P, K = M.PAD, 4


def tile(seed, w=20, h=12):
    rng = np.random.default_rng(seed)
    px = rng.integers(1, 255, (h, w, 4), dtype=np.uint8)
    px[..., 3] = 255
    return px


class AssembleTests(unittest.TestCase):
    def test_base_name_drops_the_cut_suffix_only(self):
        self.assertEqual(M.base_name("poisonedwell_x1_floor"), "poisonedwell_floor")
        self.assertEqual(M.base_name("poisonedwell_floor"), "poisonedwell_floor")
        self.assertEqual(M.base_name("pd2assets-psnwell-used-den-a5"), "pd2assets-psnwell-used-den-a5")
        self.assertEqual(M.base_name("odd_xray_floor"), "odd_xray_floor")

    def test_a_cell_and_its_gutter_come_from_the_source_with_its_tile(self):
        a, b = tile(1), tile(2, 16, 10)
        small = np.zeros((64, 64, 4), np.uint8)
        small[P:P + 12, P:P + 20], small[30:40, 30:46] = a, b
        table = {"tiles": {"a": {"atlas_xy": [P, P], "sprite_rect": [0, 0, 20, 12]},
                           "b": {"atlas_xy": [30, 30], "sprite_rect": [0, 0, 16, 10]}}}
        src = np.random.default_rng(3).integers(0, 255, (400, 400, 4), dtype=np.uint8)
        have = {M.tile_sha(a): ("src", (10, 20)), M.tile_sha(b): ("src", (50, 60))}
        big = M.assemble_atlas(small, table, have, lambda p: src)
        np.testing.assert_array_equal(big[0:(12 + 2 * P) * K, 0:(20 + 2 * P) * K],
                                      src[(20 - P) * K:(32 + P) * K, (10 - P) * K:(30 + P) * K])
        np.testing.assert_array_equal(big[(30 - P) * K:(40 + P) * K, (30 - P) * K:(46 + P) * K],
                                      src[(60 - P) * K:(70 + P) * K, (50 - P) * K:(66 + P) * K])
        self.assertEqual(int(big[200:, 200:].max()), 0)   # nothing outside the cells
        with self.assertRaises(KeyError):
            M.assemble_atlas(small, table, {M.tile_sha(a): ("src", (10, 20))}, lambda p: src)

    def test_the_new_export_keeps_each_cell_with_its_gutter_and_no_overlap(self):
        cut = [(f"{i:02d}", True, tile(i, 160 + 2 * P, 79 + 2 * P)) for i in range(30)]
        atlas, places = M.pack(cut)
        self.assertEqual(atlas.shape[1], M.WIDTH)
        boxes = []
        for sha, _k, px in cut:
            x, y = places[sha]
            np.testing.assert_array_equal(atlas[y - P:y - P + px.shape[0], x - P:x - P + px.shape[1]], px)
            boxes.append((x - P, y - P, x - P + px.shape[1], y - P + px.shape[0]))
        for i, p in enumerate(boxes):
            for q in boxes[i + 1:]:
                self.assertTrue(p[2] <= q[0] or q[2] <= p[0] or p[3] <= q[1] or q[3] <= p[1])


if __name__ == "__main__":
    unittest.main()

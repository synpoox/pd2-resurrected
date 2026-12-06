"""pd2_25d_art (#2920) on a fixture atlas and a temp art store: an empty manifest skips the step without reading an
atlas, a row's art replaces its cell's colour under the pipeline's alpha, and a missing, corrupt, mis-sized or failing
art stops the step. No MXL: the tests pass their own bleed."""
import argparse
import hashlib
import io
import json
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_art as A  # noqa: E402
import pd2_25d_install as I  # noqa: E402
from pd2_art_register import tile_sha  # noqa: E402

WALL, OTHER = (4, 4, 40, 60), (52, 4, 20, 30)   # x, y, w, h


def bleed(rgba, steps):   # the tests' stand-in for MXL's: one flat colour outside the art
    rgb = rgba[..., :3].astype(np.float32)
    rgb[rgba[..., 3] == 0] = 7
    return rgb


def png(px) -> bytes:
    b = io.BytesIO()
    Image.fromarray(px, "RGBA").save(b, "PNG")
    return b.getvalue()


class ArtTests(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = root = Path(t.name)
        small = np.zeros((70, 80, 4), np.uint8)
        tiles = {}
        for name, (x, y, w, h), base in (("wall", WALL, 100), ("other", OTHER, 60)):
            yy, xx = np.mgrid[0:h, 0:w]
            small[y:y + h, x:x + w, :3] = (base + xx + yy)[..., None].astype(np.uint8)
            small[y:y + h, x:x + w, 3] = 255
            small[y + h - 3:y + h, x:x + w, 3] = 0   # a transparent strip inside the cell
            tiles[name] = {"atlas_xy": [x, y], "sprite_rect": [0, 0, w, h]}
        self.small, self.table = small, {"atlas": "fix", "size": [80, 70], "tiles": tiles}
        self.export, self.up, self.store = root / "export", root / "up", root / "store"
        for d in (self.export, self.up):
            d.mkdir()
        Image.fromarray(small, "RGBA").save(self.export / "fix_atlas.png")
        (self.export / "fix_atlas.json").write_text(json.dumps(self.table), "utf-8")
        self.big = np.kron(small, np.ones((4, 4, 1), np.uint8))   # a 4x picture that passes every check
        Image.fromarray(self.big, "RGBA").save(self.up / "fix_atlas.png")
        (self.up / "fix_atlas.json").write_text(json.dumps(self.table), "utf-8")
        (self.up / "upscale.json").write_text("{}\n", "utf-8")
        self.manifest = root / "manifest.json"
        self.rows({})

    def rows(self, tiles):
        self.manifest.write_text(json.dumps({"tiles": tiles}), "utf-8")

    def cell(self, px, rect, s=1):
        x, y, w, h = rect
        return px[y * s:(y + h) * s, x * s:(x + w) * s]

    def put(self, px) -> str:
        data = png(px)
        sha = hashlib.sha256(data).hexdigest()
        obj = self.store / "objects" / "sha256" / sha[:2] / sha
        obj.parent.mkdir(parents=True, exist_ok=True)
        obj.write_bytes(data)
        return sha

    def wall_art(self, shift=3):
        art = self.cell(self.big, WALL, 4).copy()
        art[..., :3] = np.clip(art[..., :3].astype(int) + shift, 0, 255).astype(np.uint8)
        return art

    def apply(self, out="out"):
        a = argparse.Namespace(export=self.export, up=self.up, out=self.root / out, manifest=self.manifest,
                               store=str(self.store), mxl=None)
        return A.apply(a, bleed)

    def test_an_empty_manifest_reads_no_atlas_and_moves_no_key(self):
        missing = self.root / "no-such-export"
        self.assertEqual(A.art_for(missing, self.manifest), {})
        with unittest.mock.patch.object(A, "MANIFEST", self.manifest):
            self.assertIsNone(I.art_key(missing, "e", "u", {}))
        for tile, row in A.rows().items():   # the manifest in git: one well-formed row per tile (#2924)
            self.assertRegex(tile + row["art"] + row["provenance"], "^[0-9a-f]{192}$")
            self.assertEqual(len(row["size"]), 2)

    def test_a_row_takes_its_art_under_the_pipelines_alpha(self):
        art = self.wall_art()
        sha = self.put(art)
        tile = tile_sha(self.cell(self.small, WALL))
        self.rows({tile: {"art": sha, "size": list(art.shape[1::-1])}})
        self.assertEqual(A.art_for(self.export, self.manifest), {tile: sha})
        got = self.apply()
        self.assertEqual(got["atlases"]["fix"]["art"], {"wall": sha})
        out = A.U.load(self.root / "out" / "fix_atlas.png")
        B, op = self.cell(out, WALL, 4), self.cell(self.big, WALL, 4)[..., 3] > 0
        self.assertTrue((B[..., :3][op] == art[..., :3][op]).all())
        self.assertTrue((B[..., 3] == self.cell(self.big, WALL, 4)[..., 3]).all())
        self.assertTrue((B[..., :3][~op] == 7).all(), "colour outside the art bled again")
        self.assertTrue((self.cell(out, OTHER, 4) == self.cell(self.big, OTHER, 4)).all(), "other cells untouched")
        for f in ("fix_atlas.json", "upscale.json"):
            self.assertEqual((self.root / "out" / f).read_bytes(), (self.up / f).read_bytes())
        self.assertTrue((self.root / "out" / "art.json").is_file())

    def test_a_missing_blob_fails_with_its_sha(self):
        sha = hashlib.sha256(b"never stored").hexdigest()
        self.rows({tile_sha(self.cell(self.small, WALL)): {"art": sha}})
        with self.assertRaises(SystemExit) as e:
            self.apply()
        self.assertIn(sha, str(e.exception.code))
        self.assertIn("missing", str(e.exception.code))

    def test_a_blob_that_does_not_hash_to_its_name_fails(self):
        sha = self.put(self.wall_art())
        obj = self.store / "objects" / "sha256" / sha[:2] / sha
        obj.write_bytes(png(self.wall_art(shift=5)))
        self.rows({tile_sha(self.cell(self.small, WALL)): {"art": sha}})
        with self.assertRaises(SystemExit) as e:
            self.apply()
        self.assertIn("does not hash", str(e.exception.code))

    def test_art_that_fails_the_cell_checks_or_size_fails(self):
        tile = tile_sha(self.cell(self.small, WALL))
        self.rows({tile: {"art": self.put(self.wall_art(shift=60))}})   # a bright edge halo
        with self.assertRaises(SystemExit) as e:
            self.apply("a")
        self.assertIn("halo", str(e.exception.code))
        self.rows({tile: {"art": self.put(self.wall_art()[:-4])}})
        with self.assertRaises(SystemExit) as e:
            self.apply("b")
        self.assertIn("the cell", str(e.exception.code))

    def test_the_art_step_keys_its_art_and_the_installed_key_its_manifest(self):
        tile = tile_sha(self.cell(self.small, WALL))
        with unittest.mock.patch.object(A, "MANIFEST", self.manifest):
            self.rows({tile: {"art": "a" * 64}})
            k = I.art_key(self.export, "e", "u", {})
            self.rows({tile: {"art": "b" * 64}})
            self.assertNotIn(I.art_key(self.export, "e", "u", {}), (None, k))
        self.assertIn("pd2_25d_art.py", I.STEP_TOOLS)

    def test_a_row_no_map_lays_is_counted_as_stale(self):
        tile = tile_sha(self.cell(self.small, WALL))
        self.rows({tile: {"art": "a" * 64}, "f" * 64: {"art": "b" * 64}})
        with unittest.mock.patch.object(A, "MANIFEST", self.manifest), unittest.mock.patch.object(I, "ART_USED", set()):
            I.art_key(self.export, "e", "u", {})
            self.assertEqual(I.ART_USED, {tile})
            self.assertEqual(A.unused(I.ART_USED), ["f" * 64])


if __name__ == "__main__":
    unittest.main()

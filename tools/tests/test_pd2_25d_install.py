"""pd2_25d_install (#2418): only images leave the build unchecked, and laying them keeps files/data in step."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pd2_25d_install as I  # noqa: E402


def put(root: Path, files: dict):
    for rel, data in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(data)


class CheckTests(unittest.TestCase):
    def test_images_pass_and_every_other_file_must_equal_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            built, data, keep = Path(tmp) / "built", Path(tmp) / "data", Path(tmp) / "keep"
            put(built, {"hd/env/model/pd2r25d/a.model": b"m", "hd/env/preset/pd2r25d/x.json": b"{}"})
            put(data, {"hd/env/preset/pd2r25d/x.json": b"{}"})
            self.assertEqual(I.check_against_git(built, data, keep), ["hd/env/model/pd2r25d/a.model"])
            put(built, {"hd/env/preset/pd2r25d/x.json": b"{1}", "hd/env/vis/new.json": b"{}"})
            with self.assertRaises(SystemExit) as e:
                I.check_against_git(built, data, keep)
            self.assertIn("x.json: differs", str(e.exception))
            self.assertIn("new.json: built, but not in files/data", str(e.exception))
            self.assertEqual((keep / "hd/env/preset/pd2r25d/x.json").read_bytes(), b"{1}")


class LayTests(unittest.TestCase):
    def test_copies_changed_keeps_equal_and_removes_stale_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, data = Path(tmp) / "out", Path(tmp) / "data"
            put(out, {"hd/env/model/pd2r25d/a.model": b"new", "hd/env/texture/pd2r25d/t.texture": b"same", ".done": b"k"})
            put(data, {"hd/env/model/pd2r25d/a.model": b"old", "hd/env/texture/pd2r25d/t.texture": b"same",
                       "hd/env/model/pd2r25d/stale.model": b"x", "hd/env/preset/keep.json": b"{}"})
            self.assertEqual(I.lay(out, data), (1, 1, 1))
            self.assertEqual((data / "hd/env/model/pd2r25d/a.model").read_bytes(), b"new")
            self.assertFalse((data / "hd/env/model/pd2r25d/stale.model").exists())
            self.assertTrue((data / "hd/env/preset/keep.json").exists())   # outside IMAGES: never touched
            self.assertFalse((data / ".done").exists())


class NamesTests(unittest.TestCase):
    def test_mxl_copy_writes_our_names_and_the_maps_come_from_the_tables(self):
        with tempfile.TemporaryDirectory() as tmp:
            mxl, view = Path(tmp) / "mxl", Path(tmp) / "view"
            put(mxl, {"tools/a.py": b'M = "data/hd/env/model/mxl/wallsprite/%s"; P = "mxl2012_classic_"; X = "mxl2012-art"',
                      "tools/maps_upscale.py": b"keep"})
            got = I.pd2r_names(mxl, view)
            self.assertEqual((got / "tools/a.py").read_bytes(),
                             b'M = "data/hd/env/model/pd2r25d/wallsprite/%s"; P = "pd2r25d_"; X = "mxl2012-art"')
            self.assertEqual((got / "tools/maps_upscale.py").read_bytes(), b"keep")
        found = I.maps(I.ROOT / "files" / "data")
        self.assertTrue(found and all(m["biome"] and m["stock_level"] for m in found))
        self.assertTrue(all((I.ROOT / "files/data/global/tiles" / m["name"]).is_file() for m in found))


if __name__ == "__main__":
    unittest.main()


class MapsTests(unittest.TestCase):
    def test_pd2_only_type_takes_its_biome_and_the_stock_level_of_its_like_type(self):
        def table(*rows):
            return ("\r\n".join("\t".join(r) for r in rows) + "\r\n").encode()
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            put(data, {
                "global/tiles/pd2r25d/d.ds1": b"x",
                "global/excel/levels.txt": table(("Id", "Pal", "LevelType"), ("14", "1", "14"), ("15", "1", "28"), ("16", "1", "30"), ("17", "1", "34"), ("300", "1", "42")),
                "global/excel/lvlprest.txt": table(("LevelId", "Files", "File1", "Dt1Mask"), ("300", "1", "pd2r25d/d.ds1", "1")),
                "global/excel/lvltypes.txt": table(("Id", "File 1"), ("42", "ACT2/Palace/harem.dt1")),
            })
            old = I.FIRST_MOD_LEVEL
            I.FIRST_MOD_LEVEL = 170
            try:
                (m,) = I.maps(data)
            finally:
                I.FIRST_MOD_LEVEL = old
            self.assertEqual((m["biome"], m["stock_level"]), ("act2_palace", 14))

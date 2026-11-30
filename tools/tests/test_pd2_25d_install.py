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


class MapKeyTests(unittest.TestCase):
    def test_a_map_input_rekeys_that_map_and_the_chain_after_it_and_other_rows_do_not(self):
        def table(*rows):
            return ("\r\n".join("\t".join(r) for r in rows) + "\r\n").encode()
        lv = ("Id", "Pal", "LevelType")
        pr = ("LevelId", "Files", "File1", "Dt1Mask")
        with tempfile.TemporaryDirectory() as tmp:
            data, lod = Path(tmp) / "data", Path(tmp) / "lod.bin"
            put(data, {"global/tiles/pd2r25d/a.ds1": b"a", "global/tiles/pd2r25d/b.ds1": b"b",
                       "global/excel/levels.txt": table(lv, ("300", "1", "28"), ("301", "1", "28")),
                       "global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "1"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1")),
                       "global/excel/lvltypes.txt": table(("Id", "File 1"), ("28", "ACT4/Lava/lavay.dt1")),
                       "global/excel/objects.txt": table(("Id",), ("0",))})
            lod.write_bytes(b"base")
            A = dict(name="pd2r25d/a.ds1", dt1=["ACT4/Lava/lavay.dt1"], act=4, biome="act4_lava", level=300, stock_level=104)
            B = dict(A, name="pd2r25d/b.ds1", level=301)
            d2r = {"data/global/excel/levels.txt": "1", "data/global/tiles/ACT4/Lava/lavay.dt1": "2", "filelist.txt": "3"}
            key = lambda m, base=lod, d=d2r: I.map_key(m, data, d, base, {})   # noqa: E731
            a, b = key(A), key(B)
            # another map's rows and D2R files (a batch adding level 302) leave both keys alone
            put(data, {"global/excel/levels.txt": table(lv, ("300", "1", "28"), ("301", "1", "28"), ("302", "1", "29")),
                       "global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "1"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1"),
                                                          ("302", "1", "pd2r25d/c.ds1", "1"))})
            self.assertEqual((key(A), key(B, d=dict(d2r, **{"data/global/tiles/ACT5/x.dt1": "4"}))), (a, b))
            # A's own row re-keys A only; B re-keys when A's output table (its --lod-base) changes
            put(data, {"global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "3"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1"))})
            self.assertNotEqual(key(A), a)
            self.assertEqual(key(B), b)
            lod2 = Path(tmp) / "lod2.bin"
            lod2.write_bytes(b"a's table")
            self.assertNotEqual(key(B, base=lod2), b)
            put(data, {"global/tiles/pd2r25d/b.ds1": b"b2"})
            self.assertNotEqual(key(B), b)
            # a table read whole re-keys every map; so do the D2R tables
            b = key(B)
            self.assertNotEqual(key(B, d=dict(d2r, **{"data/global/excel/levels.txt": "9"})), b)
            put(data, {"global/excel/objects.txt": table(("Id",), ("1",))})
            self.assertNotEqual(key(B), b)


class PruneTests(unittest.TestCase):
    def test_keeps_used_and_newest_drops_old_tmp_and_del(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp)
            for i, n in enumerate(("old", "mid", "new", "used", "k.1.tmp", "k.2.tmp", "x.del")):
                (store / n).mkdir()
                os.utime(store / n, (1000 + i, 1000 + i))
            os.utime(store / "k.2.tmp")   # a copy in progress now
            I.prune_maps(store, {"used"}, 3)
            self.assertEqual(sorted(o.name for o in store.iterdir()), ["k.2.tmp", "mid", "new", "used"])

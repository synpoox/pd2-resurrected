"""pd2_25d_install (#2418): only images leave the build unchecked, and laying them keeps files/data in step."""
import json
import os
import stat
import subprocess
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


def writable_tree(root: Path):
    for f in root.rglob("*"):
        if f.is_file():
            os.chmod(f, stat.S_IREAD | stat.S_IWRITE)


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
            self.assertFalse((got / I.S.REV_FILE).exists())   # no commit known: none recorded
            rev = "71a840313da4530f2bc4bf92b6513706fcf2364d"
            (mxl / ".done").write_text(I.MXL_ZIP)
            self.assertEqual(I.pd2r_names(mxl, view), view)   # an older copy of the same tools gets its commit
            self.assertEqual(I.S.mxl_rev(view), rev)
            other = Path(tmp) / "other"
            I.pd2r_names(mxl, other)
            self.assertEqual(I.S.mxl_rev(other), rev)
            (mxl / "tools/a.py").write_bytes(b"changed")
            (other / I.S.REV_FILE).unlink()
            I.pd2r_names(mxl, other)   # its tools are not these: no commit recorded
            self.assertEqual(I.S.mxl_rev(other), "unknown")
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
                "global/excel/levels.txt": table(("Id", "Pal", "LevelType"), ("14", "1", "14"), ("15", "1", "28"), ("16", "1", "30"), ("17", "1", "34"), ("18", "1", "31"), ("19", "1", "25"), ("20", "1", "29"), ("21", "1", "27"), ("300", "1", "42")),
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
    def test_a_map_input_rekeys_that_map_only_and_other_rows_do_not(self):
        def table(*rows):
            return ("\r\n".join("\t".join(r) for r in rows) + "\r\n").encode()
        lv = ("Id", "Pal", "LevelType")
        pr = ("LevelId", "Files", "File1", "Dt1Mask")
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data"
            put(data, {"global/tiles/pd2r25d/a.ds1": b"a", "global/tiles/pd2r25d/b.ds1": b"b",
                       "global/excel/levels.txt": table(lv, ("300", "1", "28"), ("301", "1", "28")),
                       "global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "1"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1")),
                       "global/excel/lvltypes.txt": table(("Id", "File 1"), ("28", "ACT4/Lava/lavay.dt1")),
                       "global/excel/objects.txt": table(("Id",), ("0",)), "global/excel/lvlmaze.txt": table(("Name", "Level"))})
            A = dict(name="pd2r25d/a.ds1", dt1=["ACT4/Lava/lavay.dt1"], act=4, biome="act4_lava", level=300, stock_level=104)
            B = dict(A, name="pd2r25d/b.ds1", level=301)
            d2r = {"data/global/excel/levels.txt": "1", "data/global/tiles/ACT4/Lava/lavay.dt1": "2", "filelist.txt": "3"}
            key = lambda m, d=d2r: I.map_key(m, data, d, {})   # noqa: E731
            a, b = key(A), key(B)
            # another map's rows and D2R files (a batch adding level 302) leave both keys alone
            put(data, {"global/excel/levels.txt": table(lv, ("300", "1", "28"), ("301", "1", "28"), ("302", "1", "29")),
                       "global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "1"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1"),
                                                          ("302", "1", "pd2r25d/c.ds1", "1"))})
            self.assertEqual((key(A), key(B, d=dict(d2r, **{"data/global/tiles/ACT5/x.dt1": "4"}))), (a, b))
            # A's own row re-keys A only
            put(data, {"global/excel/lvlprest.txt": table(pr, ("300", "1", "pd2r25d/a.ds1", "3"),
                                                          ("301", "1", "pd2r25d/b.ds1", "1"))})
            self.assertNotEqual(key(A), a)
            self.assertEqual(key(B), b)
            put(data, {"global/tiles/pd2r25d/b.ds1": b"b2"})
            self.assertNotEqual(key(B), b)
            # a table read whole re-keys every map; so do the D2R tables
            b = key(B)
            self.assertNotEqual(key(B, d=dict(d2r, **{"data/global/excel/levels.txt": "9"})), b)
            put(data, {"global/excel/objects.txt": table(("Id",), ("1",))})
            self.assertNotEqual(key(B), b)
            # (a) the mod's model_lod_desc.bin, which every build rewrites, keys no map (D2R's own table does, in d2r)
            a, b = key(A), key(B)
            put(data, {"hd/model_lod_desc.bin": b"a build's merged table"})
            self.assertEqual((key(A), key(B)), (a, b))
            self.assertNotEqual(key(A, d=dict(d2r, **{"data/hd/model_lod_desc.bin": "5"})), a)
            # (b) rows in tables the stage never reads (automap, lvlwarp, lvlsub) key no map; another level's lvlmaze row neither
            put(data, {"global/excel/automap.txt": table(("LevelName",), ("x",)), "global/excel/lvlwarp.txt": table(("Id",), ("9",)),
                       "global/excel/lvlsub.txt": table(("Type",), ("1",)),
                       "global/excel/lvlmaze.txt": table(("Name", "Level"), ("c", "302"))})
            self.assertEqual((key(A), key(B)), (a, b))
            put(data, {"global/excel/lvlmaze.txt": table(("Name", "Level"), ("c", "302"), ("a", "300"))})
            self.assertEqual(key(B), b)
            self.assertNotEqual(key(A), a)


class StepKeyTests(unittest.TestCase):
    def test_a_tool_file_rekeys_only_its_own_step_and_install_rekeys_none(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            tools, data = Path(tmp) / "tools", Path(tmp) / "data"
            code = {"pd2_25d_stage.py": b"from pd2_25d_helper import x", "pd2_25d_light.py": b"l", "pd2_25d_upscale.py": b"u",
                    "pd2_25d_install.py": b"i", "pd2_25d_helper.py": b"import pd2_25d_deep", "pd2_25d_deep.py": b"d"}
            put(tools, code)
            put(data, {"global/tiles/pd2r25d/a.ds1": b"a", "global/excel/levels.txt": b"Id\tLevelType\r\n300\t28\r\n"})
            A = dict(name="pd2r25d/a.ds1", dt1=[], act=4, biome="act4_lava", level=300, stock_level=104)

            def keys():
                return I.map_key(A, data, {}, {}), I.light_key(A, data, {}, "stage output", {})
            with mock.patch.object(I, "TOOLS", tools):
                stage1, lit = keys()
                put(tools, {"pd2_25d_install.py": b"i2", "pd2_25d_upscale.py": b"u2"})
                self.assertEqual(keys(), (stage1, lit))
                put(tools, {"pd2_25d_light.py": b"l2"})
                self.assertEqual(keys()[0], stage1)
                self.assertNotEqual(keys()[1], lit)
                lit = keys()[1]
                put(tools, {"pd2_25d_stage.py": b"from pd2_25d_helper import y"})   # light goes by the stage's output, not its code
                self.assertEqual(keys()[1], lit)
                self.assertNotEqual(keys()[0], stage1)
                stage1 = keys()[0]
                put(tools, {"pd2_25d_deep.py": b"d2"})   # a module the stage imports, through another, re-keys it
                self.assertNotEqual(keys()[0], stage1)
                self.assertEqual(keys()[1], lit)
                self.assertNotEqual(I.light_key(A, data, {}, "other output", {}), lit)

    def test_every_step_key_holds_the_pd2_25d_modules_its_tool_imports(self):
        from unittest import mock
        with mock.patch.object(I, "FINE_KEYS", False):
            self.assertIn("pd2_25d_light.py", I.code_of("pd2_25d_stage.py"))   # stack_flat's model_class
        self.assertIn("pd2_25d_light.py:model_class", I.code_of("pd2_25d_stage.py"))


STAGE = b'''"""Stage."""
import sys
import pd2_25d_helper as H
from pd2_25d_light import model_class
SCALE = 4
UNUSED = 1


def build(a):
    """Builds."""
    return H.draw(a) * SCALE, model_class(a)   # a comment


def spare():
    return UNUSED


def main():
    return build(1)


if __name__ == "__main__":
    sys.exit(main())
'''
HELPER = b"import pd2_25d_deep\nOFF = 0\n\n\ndef draw(a):\n    return a + OFF\n\n\ndef other():\n    return 2\n"
LIGHT = b"import sys\n\n\ndef model_class(p):\n    return p\n\n\ndef verify(a):\n    return a\n\n\ndef main():\n    return verify(model_class(1))\n\n\nif __name__ == '__main__':\n    sys.exit(main())\n"


# code_used("pd2_25d_stage.py") of the fixture on Python 3.13 (#2505): the key format, pinned
PINNED_STAGE_KEY = {
    "pd2_25d_deep.py:": "d4634e5d990f6f4e562aafc95bed8d0e47e5d1e98499342b31c0c5f8458da0a8",
    "pd2_25d_helper.py:": "cea7042f1e2cc9235396553863fcc59b7ae8e379d60db5f1202a7820a13aa40c",
    "pd2_25d_helper.py:OFF": "855da1d69fedbb74b5195404d2eb46dc5e30d14ae3daf2811ac43b239c45bd92",
    "pd2_25d_helper.py:draw": "f961b0b2da3e9bf403725ec974e495913bc6476eaff466a8829fe12593c1e6b7",
    "pd2_25d_light.py:": "f7252e3c1dbe1d5edf1f34c020a58a05b55f706b2c1d9479eae91f9a9d4be275",
    "pd2_25d_light.py:model_class": "0145501ddd0bee61044a529a6b24292d146f8816806268c5bd69c345f304e50f",
    "pd2_25d_stage.py:": "67800d57ccacd8e99be73318647231d06da04d446f6d985b1023fca6287f44b1",
    "pd2_25d_stage.py:SCALE": "71b7105bbe538e817835bac107f374d7650bd72cce7a9de5c8e54bb13e9670f3",
    "pd2_25d_stage.py:__main__": "ccadb48a0e9e8f52be639870abfcc7790c9aedf12a9a68fb216b33610df6910e",
    "pd2_25d_stage.py:build": "9a57c725ff1a717976c09bc2c1480a48a313d7a575cdf2752b95364fad93c268",
    "pd2_25d_stage.py:main": "a860389230a609681dc6183d7263b2611dab8fefd5194b2d4c8143ccc103a37c",
    "python": "3.13",
}


class FineKeyTests(unittest.TestCase):
    """#2505: each step is keyed by the code it can run, not whole files (PD2R_25D_FINE_KEYS=0: whole files)."""
    def setUp(self):
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.tools = Path(self.tmp.name)
        put(self.tools, {"pd2_25d_stage.py": STAGE, "pd2_25d_helper.py": HELPER, "pd2_25d_light.py": LIGHT,
                         "pd2_25d_deep.py": b"print('import time')\n", "pd2_25d_automap.py": b"x = 1\n"})
        self.patch = mock.patch.object(I, "TOOLS", self.tools)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def edit(self, name, old, new):
        src = (self.tools / name).read_bytes()
        self.assertIn(old, src)
        (self.tools / name).write_bytes(src.replace(old, new))

    def test_unreached_code_comments_and_docstrings_hit(self):
        stage, light = I.code_used("pd2_25d_stage.py"), I.code_used("pd2_25d_light.py")
        self.edit("pd2_25d_stage.py", b"return UNUSED", b"return UNUSED + 1")         # a function main never reaches
        self.edit("pd2_25d_stage.py", b"UNUSED = 1", b"UNUSED = 2")                   # a constant only it reads
        self.edit("pd2_25d_stage.py", b"# a comment", b"# another comment")
        self.edit("pd2_25d_stage.py", b'"""Builds."""', b'"""Builds the map."""')
        self.edit("pd2_25d_helper.py", b"return 2", b"return 3")                      # helper code the stage never calls
        self.edit("pd2_25d_light.py", b"return a\n", b"return a + 1\n")               # light's verify: not the stage's
        self.edit("pd2_25d_automap.py", b"x = 1", b"x = 2")                           # a module no step imports
        self.assertEqual(I.code_used("pd2_25d_stage.py"), stage)
        self.assertNotEqual(I.code_used("pd2_25d_light.py"), light)

    def test_reached_code_misses(self):
        for name, old, new in (("pd2_25d_stage.py", b"* SCALE", b"* SCALE * 1"),      # the entry's own function
                               ("pd2_25d_stage.py", b"SCALE = 4", b"SCALE = 2"),      # a constant it reads
                               ("pd2_25d_helper.py", b"a + OFF", b"a - OFF"),         # a module attribute it calls
                               ("pd2_25d_helper.py", b"OFF = 0", b"OFF = 1"),         # ... and what that reads
                               ("pd2_25d_light.py", b"return p", b"return p * 2"),    # a name it imports
                               ("pd2_25d_deep.py", b"'import time'", b"'changed'")):  # import-time code, two modules down
            before = I.code_used("pd2_25d_stage.py")
            self.edit(name, old, new)
            self.assertNotEqual(I.code_used("pd2_25d_stage.py"), before, (name, old))

    def test_the_default_switches_code_of_and_the_step_keys(self):
        from unittest import mock
        with mock.patch.object(I, "FINE_KEYS", False):   # PD2R_25D_FINE_KEYS=0: the rollback
            self.assertEqual(set(I.code_of("pd2_25d_stage.py")), {"pd2_25d_stage.py", "pd2_25d_helper.py",
                                                                   "pd2_25d_light.py", "pd2_25d_deep.py"})
        with mock.patch.object(I, "FINE_KEYS", True):
            self.assertEqual(I.code_of("pd2_25d_stage.py"), I.code_used("pd2_25d_stage.py"))
            data = self.tools / "data"
            put(data, {"global/tiles/pd2r25d/a.ds1": b"a", "global/excel/levels.txt": b"Id\tLevelType\r\n300\t28\r\n"})
            A = dict(name="pd2r25d/a.ds1", dt1=[], act=4, biome="act4_lava", level=300, stock_level=104)
            stage1 = I.map_key(A, data, {}, {})
            self.edit("pd2_25d_light.py", b"return a\n", b"return a + 1\n")
            self.assertEqual(I.map_key(A, data, {}, {}), stage1)
            self.edit("pd2_25d_light.py", b"return p", b"return p * 2")
            self.assertNotEqual(I.map_key(A, data, {}, {}), stage1)

    def test_the_default_comes_from_the_environment(self):
        import importlib.util
        for env, fine in ((None, True), ("1", True), ("0", False)):
            from unittest import mock
            with mock.patch.dict(os.environ, {} if env is None else {"PD2R_25D_FINE_KEYS": env}):
                if env is None:
                    os.environ.pop("PD2R_25D_FINE_KEYS", None)
                spec = importlib.util.spec_from_file_location("pd2_25d_install_env", Path(I.__file__))
                m = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(m)
                self.assertEqual(m.FINE_KEYS, fine, env)

    @unittest.skipUnless(sys.version_info[:2] == (3, 13), "ast.dump differs between minor versions: pinned on 3.13")
    def test_the_key_output_is_pinned(self):
        """A change here re-keys every map's steps: make it on purpose (a new key costs one full rebuild)."""
        self.assertEqual(I.code_used("pd2_25d_stage.py"), PINNED_STAGE_KEY)

    def test_the_real_steps(self):
        self.patch.stop()
        try:
            stage = I.code_used("pd2_25d_stage.py")
            self.assertIn("pd2_25d_stage.py:build", stage)
            self.assertIn("pd2_25d_stage.py:sprite_scene", stage)   # build runs it as its own subcommand
            self.assertIn("pd2_25d_light.py:model_class", stage)
            self.assertNotIn("pd2_25d_light.py:verify", stage)
            self.assertIn("pd2_25d_light.py:verify", I.code_used("pd2_25d_light.py"))
            self.assertIn("pd2_25d_upscale.py:atlas", I.code_used("pd2_25d_upscale.py"))
            self.assertFalse([k for k in I.code_used("pd2_25d_install.py") if k.startswith("pd2_25d_automap")])
        finally:
            self.patch.start()


class NoUpscaleTests(unittest.TestCase):
    """#2970: the install never starts Real-ESRGAN: no probe, no upscale, no flag."""
    def test_devices_come_from_the_store_or_error_without_probing(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(I.U, "devices") as probe:
            cache = Path(tmp)
            with self.assertRaises(I.InstallError) as e:
                I.Devices(cache).stored()   # no devices.json
            self.assertIn("never probes", str(e.exception))
            dev = I.Devices(cache)
            (cache / "devices.json").write_text(json.dumps({"of": dev.of, "devices": ["0 GPU"]}), encoding="utf-8")
            self.assertEqual(I.Devices(cache).stored(), ["0 GPU"])
            (cache / "devices.json").write_text(json.dumps({"of": {"esrgan": "old"}, "devices": ["0 GPU"]}), encoding="utf-8")
            with self.assertRaises(I.InstallError):   # stale pins/runtime
                I.Devices(cache).stored()
            self.assertEqual(probe.call_count, 0)

    def test_build_map_stops_at_an_upscale_miss_and_runs_no_upscaler(self):
        from unittest import mock
        ran = []

        def step(store, key, out, make, hits, miss=None):   # every step a miss
            make(out)
            return out
        m = {"name": "ashenplains1", "act": 1, "biome": 1, "dt1": [], "level": 1, "stock_level": 1}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(I.U, "devices") as probe,                 mock.patch.object(I, "cached_step", step), mock.patch.object(I, "run", lambda *c: ran.append(c)),                 mock.patch.object(I, "map_key", lambda *a: "k1"), mock.patch.object(I, "step_key", lambda **k: "ku"),                 mock.patch.object(I, "kept_sha", lambda *a: ""), mock.patch.object(I, "code_of", lambda n: {}):
            t = Path(tmp)
            with self.assertRaises(I.InstallError) as e:
                I.build_map(0, m, t, t, {}, t, t / "esrgan.exe", t, t, {"devices": []})
            self.assertIn("ashenplains1", str(e.exception))
            self.assertIn("ku", str(e.exception))
            self.assertIn("owner's direct approval", str(e.exception))
            self.assertEqual(len(ran), 1)   # stage 1x only
            self.assertNotIn("pd2_25d_upscale", str(ran))
            self.assertEqual(probe.call_count, 0)

    def test_no_opt_in_flag(self):
        with self.assertRaises(SystemExit):
            I.main(["--allow-upscale"])
        self.assertNotIn("allow-upscale", I.__doc__)

class MergeTests(unittest.TestCase):
    def test_lod_merge_replays_each_maps_add_in_map_order_onto_the_one_before(self):
        calls = []

        def add(table, new_to_donor, bounds, own):
            calls.append((table, new_to_donor, bounds, own))
            return table + b"+" + ",".join(new_to_donor).encode()
        A = [[["a1", "donor", [[0, 0, 0], [1, 1, 1]]], ["a2", "donor", [[0, 0, 0], [2, 2, 2]]]], {"a1": [[[[0, 0, 0], [1, 1, 1]]]]}]
        B = [[["b1", "donor", [[0, 0, 0], [3, 3, 3]]]], None]
        self.assertEqual(I.merge_lod(b"base", [A, B], add), b"base+a1,a2+b1")
        self.assertEqual(calls[0], (b"base", {"a1": "donor", "a2": "donor"},
                                    {"a1": [[0, 0, 0], [1, 1, 1]], "a2": [[0, 0, 0], [2, 2, 2]]}, A[1]))
        self.assertEqual(calls[1][0], b"base+a1,a2")   # B goes onto A's table, as in a serial chain
        self.assertEqual(I.merge_lod(b"base", [B, A], add), b"base+b1+a1,a2")
        self.assertEqual(I.merge_lod(b"base", [], add), b"base")

    def test_two_maps_of_one_wall_group_lay_their_own_atlases_and_names(self):
        T = "hd/env/texture/pd2r25d/wallsprite/t/act4-fort-a4"
        P = "data/hd/env/model/pd2r25d/wallsprite/t/act4-fort-a4/wall_1_3_0.model"
        with tempfile.TemporaryDirectory() as tmp:
            tmp, maps = Path(tmp), {}
            for stem in ("hole", "dclone"):
                src = tmp / stem
                for rel, body in ((f"{T}_alb.texture", stem), (f"{T}-b0_alb.texture", stem),
                                  ("hd/env/texture/pd2r25d/wallsprite/flat_nrm.texture", "same"), (P[len("data/"):], stem),
                                  (f"hd/env/preset/pd2r25d/{stem}.json", json.dumps({"model": P}))):
                    (src / "data" / rel).parent.mkdir(parents=True, exist_ok=True)
                    (src / "data" / rel).write_text(body, "utf-8")
                (src / I.S.LOD_ADD).write_text(json.dumps([[[P, "donor", []]], None]), "utf-8")
                maps[stem] = src
            laid, dest, models = {}, tmp / "all", []
            adds = {s: I.lay_map(src, dest, s, models, laid) for s, src in maps.items()}
            self.assertEqual([(o.relative_to(dest).as_posix(), s) for _f, o, s in models],   # own_model's, in workers
                             [(P[len("data/"):].replace("a4/", f"a4-{s}/"), s) for s in maps])
            for s in maps:
                self.assertEqual((dest / f"{T}-{s}_alb.texture").read_text("utf-8"), s)
                self.assertEqual((dest / f"{T}-b0-{s}_alb.texture").read_text("utf-8"), s)
                want = P.replace("act4-fort-a4/", f"act4-fort-a4-{s}/")
                self.assertEqual(json.loads((dest / f"hd/env/preset/pd2r25d/{s}.json").read_text("utf-8")), {"model": want})
                self.assertEqual(adds[s][0][0][0], want)
            self.assertFalse((dest / f"{T}_alb.texture").exists())
            textures = [r for r in laid if r.endswith(".texture")]
            self.assertEqual(len(textures), len(set(textures)))
            pit = tmp / "pit"
            (pit / "data/hd/env/texture/pd2r25d/wallsprite").mkdir(parents=True)
            (pit / "data/hd/env/texture/pd2r25d/wallsprite/flat_nrm.texture").write_text("other", "utf-8")
            (pit / I.S.LOD_ADD).write_text("[[], null]", "utf-8")
            with self.assertRaises(I.InstallError):   # two maps, two files, one path
                I.lay_map(pit, dest, "pit", [], laid)

    def test_two_maps_of_one_stem_laying_one_wall_model_fail(self):
        rel = "hd/env/model/pd2r25d/wallsprite/t/act4-fort-a4/wall_1_3_0.model"
        with tempfile.TemporaryDirectory() as tmp:
            tmp, laid, models = Path(tmp), {}, []
            for d in ("one", "two"):
                put(tmp / d, {f"data/{rel}": d.encode(), I.S.LOD_ADD: b"[[], null]"})
            I.lay_map(tmp / "one", tmp / "all", "pit", models, laid)
            with self.assertRaisesRegex(I.InstallError, "pit and pit built different files"):
                I.lay_map(tmp / "two", tmp / "all", "pit", models, laid)
            self.assertEqual(len(models), 1)

    def test_own_model_writes_what_the_serial_retexture_wrote(self):
        import sys
        fake = (b"import json, types\n"
                b"Gr2File = types.SimpleNamespace(read=lambda b: b)\n"
                b"parse_tree = json.loads\n"
                b"Writer = lambda g: types.SimpleNamespace(build=lambda t: types.SimpleNamespace(write=lambda: json.dumps(t).encode()))\n")
        alb = "data/hd/env/texture/pd2r25d/wallsprite/t/act4-fort-a4_alb.texture"
        blob = json.dumps({"Textures": [{"FromFileName": alb}], "Materials": [{"Texture": {"FromFileName": alb}}]}).encode()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            put(tmp, {"mxl/tools/d2r_model.py": fake, "src.model": blob, "out.model": b"stale"})
            sys.modules.pop("d2r_model", None)
            try:
                I.own_model(tmp / "src.model", tmp / "out.model", "dclone", tmp / "mxl")
                import d2r_model
                want = I.retexture(blob, "dclone", d2r_model)   # the serial path before #2500
            finally:
                sys.modules.pop("d2r_model", None)
                sys.path.remove(str(tmp / "mxl/tools"))
            self.assertEqual((tmp / "out.model").read_bytes(), want)
            self.assertIn(b"act4-fort-a4-dclone_alb.texture", want)

    def test_a_wall_model_names_its_own_maps_atlas_and_a_stale_name_fails(self):
        import types
        alb = "data/hd/env/texture/pd2r25d/wallsprite/t/act4-fort-a4_alb.texture"
        nrm = "data/hd/env/texture/pd2r25d/wallsprite/flat_nrm.texture"

        def fake(write):   # d2r_model's read / parse / write, the tree as plain dicts
            return types.SimpleNamespace(Gr2File=types.SimpleNamespace(read=lambda b: b), parse_tree=lambda g: json.loads(g),
                                         Writer=lambda g: types.SimpleNamespace(build=lambda t: types.SimpleNamespace(
                                             write=lambda: write(t))))
        shared = {"FromFileName": alb}
        blob = json.dumps({"Textures": [{"FromFileName": nrm}, shared], "Materials": [{"Texture": shared}, {}]}).encode()
        dm = fake(lambda t: json.dumps(t).encode())
        out = json.loads(I.retexture(blob, "dclone", dm))
        self.assertEqual([t["FromFileName"] for t in out["Textures"]],
                         [nrm, "data/hd/env/texture/pd2r25d/wallsprite/t/act4-fort-a4-dclone_alb.texture"])
        with self.assertRaises(I.InstallError):   # a writer that kept the shared name
            I.retexture(blob, "dclone", fake(lambda t: blob))

    def test_exact_copies_of_an_atlas_go_and_their_models_name_the_kept_one(self):
        """#2507: one file per distinct atlas, the first by path kept; a renamed wall model and a laid floor model are
        re-pointed, and a model left naming a dropped atlas fails."""
        import types
        t, m = "hd/env/texture/pd2r25d/wallsprite/t/", "hd/env/texture/pd2r25d/wallsprite/m/"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            put(out, {t + "g-b_alb.texture": b"same", t + "g-a_alb.texture": b"same", t + "h-a_alb.texture": b"diff",
                      m + "x_floor_alb.texture": b"floor", m + "xv2_floor_alb.texture": b"floor", m + "y_floor_alb.texture": b"flo2"})
            alias = I.dup_atlases(out)
            self.assertEqual(alias, {"data/" + t + "g-b_alb.texture": "data/" + t + "g-a_alb.texture",
                                     "data/" + m + "xv2_floor_alb.texture": "data/" + m + "x_floor_alb.texture"})
            self.assertEqual(sorted(f.name for f in out.rglob("*.texture")),
                             ["g-a_alb.texture", "h-a_alb.texture", "x_floor_alb.texture", "y_floor_alb.texture"])
        dm = types.SimpleNamespace(Gr2File=types.SimpleNamespace(read=lambda b: b), parse_tree=json.loads,
                                   Writer=lambda g: types.SimpleNamespace(build=lambda tr: types.SimpleNamespace(
                                       write=lambda: json.dumps(tr).encode())))
        model = lambda alb: json.dumps({"Textures": [{"FromFileName": alb}], "Materials": []}).encode()  # noqa: E731
        wall = json.loads(I.retexture(model("data/" + t + "g_alb.texture"), "b", dm, alias))
        self.assertEqual(wall["Textures"][0]["FromFileName"], "data/" + t + "g-a_alb.texture")
        floor = json.loads(I.retexture(model("data/" + m + "xv2_floor_alb.texture"), None, dm, alias))
        self.assertEqual(floor["Textures"][0]["FromFileName"], "data/" + m + "x_floor_alb.texture")
        stale = types.SimpleNamespace(**{**vars(dm), "Writer": lambda g: types.SimpleNamespace(
            build=lambda tr: types.SimpleNamespace(write=lambda: model("data/" + m + "xv2_floor_alb.texture")))})
        with self.assertRaises(I.InstallError):
            I.retexture(model("data/" + m + "xv2_floor_alb.texture"), None, stale, alias)

    def test_jobs_default_every_core_but_two_and_the_env_overrides(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"PD2R_25D_JOBS": "3"}):
            self.assertEqual(I.jobs(), 3)
        with mock.patch.dict(os.environ, {"PD2R_25D_JOBS": ""}), mock.patch("os.cpu_count", return_value=16):
            self.assertEqual(I.jobs(), 14)


class ReferenceTests(unittest.TestCase):
    def test_a_populated_base_may_hold_every_rebuilt_maps_older_entries(self):
        import struct
        from unittest import mock

        def table(*entries):   # model_lod_desc.bin with entries of no LODs: {key: bounds byte}
            return struct.pack("<6i", len(entries), 20, 0, 0, 0, 0) + b"".join(
                struct.pack("<I", k) + bytes([b]) * 28 + struct.pack("<3I", 0, 0, 32) for k, b in entries)
        base = table((1, 0), (2, 0), (9, 0))      # stock 9; maps A (model 1) and B (model 2) from an older build
        merged = table((1, 1), (2, 1), (9, 0))
        self.assertEqual(I.S.lost_entries(base, merged, {1}), ["00000002"])   # A's own keys alone: B's flags
        self.assertEqual(I.S.lost_entries(base, merged, {1, 2}), [])
        self.assertEqual(I.S.lost_entries(base, table((1, 1), (2, 1), (9, 1)), {1, 2}), ["00000009"])
        with tempfile.TemporaryDirectory() as tmp:
            out, mxl = Path(tmp) / "out", Path(tmp) / "mxl"
            put(mxl, {"tools/model_lod_desc.py": b"def fnv(p):\n    return len(p)\n"})
            for n, model in (("a", "data/x.model"), ("b", "data/yy.model")):
                put(out, {f"hd/env/preset/pd2r25d/{n}.json": b'{"entities": [{"components": [{"filename": "%s"}]}]}' % model.encode()})
            maps = [{"name": "pd2r25d/a.ds1"}, {"name": "pd2r25d/b.ds1"}]
            got = {"models": 1, "textures": 0, "problems": []}
            put(Path(tmp), {"base.bin": table((12, 0), (13, 0), (9, 0))})   # fnv is len: both maps' older entries, stock 9
            put(out, {I.S.LOD_DESC: table((12, 1), (13, 1), (9, 0))})
            with mock.patch.object(I.S, "audit", return_value=got) as audit,                     mock.patch.object(I, "ProcessPoolExecutor", I.ThreadPoolExecutor):   # a mock does not pickle
                I.check_references(out, Path(tmp), Path(tmp) / "base.bin", mxl, maps)
                self.assertEqual([c.args[5] for c in audit.call_args_list], [{12, 13}, {12, 13}])   # both maps' keys, each audit
                put(out, {I.S.LOD_DESC: table((12, 1), (13, 1), (9, 1))})
                with self.assertRaisesRegex(I.InstallError, "00000009"):   # the base check runs once, in install (#2500)
                    I.check_references(out, Path(tmp), Path(tmp) / "base.bin", mxl, maps)


class KeptShaTests(unittest.TestCase):
    def test_a_finished_entry_keeps_its_tree_sha_and_a_work_folder_is_hashed(self):
        with tempfile.TemporaryDirectory() as tmp:
            entry, work = Path(tmp) / "key", Path(tmp) / "work"
            for root in (entry / "out", work / "s1"):
                put(root, {"1x/a.bin": b"a", "export/b.bin": b"b"})
            (entry / ".done").write_text("key", "utf-8")
            want = I.tree_sha(entry / "out" / "1x")
            self.assertEqual(I.kept_sha(entry / "out", "1x"), want)
            self.assertEqual((entry / ".sha-1x").read_text("utf-8"), want)
            (entry / "out/1x/a.bin").write_bytes(b"changed")   # never happens to an entry: shows the kept sha is read
            self.assertEqual(I.kept_sha(entry / "out", "1x"), want)
            self.assertEqual(I.kept_sha(work / "s1", "1x"), want)   # a miss's work folder: hashed, nothing kept
            self.assertFalse(list(work.glob(".sha*")))
            self.assertEqual(I.kept_sha(entry / "out"), I.tree_sha(entry / "out"))
            self.assertTrue((entry / ".sha").exists())


class PruneTests(unittest.TestCase):
    def test_keeps_every_finished_entry_drops_old_tmp_and_del(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp)
            for i, n in enumerate(("old", "mid", "new", "used", "k.1.tmp", "k.2.tmp", "x.del")):
                (store / n).mkdir()
                os.utime(store / n, (1000 + i, 1000 + i))
            os.utime(store / "k.2.tmp")   # a copy in progress now
            I.prune_maps(store)   # (c) a 1-map build keeps the other maps' entries, however old
            self.assertEqual(sorted(o.name for o in store.iterdir()), ["k.2.tmp", "mid", "new", "old", "used"])


class SharedTests(unittest.TestCase):
    """#2489: one read-only tree per build key, junctioned into each mod; nothing writes through a link."""

    def test_publish_is_a_read_only_copy_and_the_first_of_a_key_stays(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            built, shared = Path(tmp) / "built", Path(tmp) / "installed" / "k"
            put(built, {"hd/env/model/pd2r25d/a.model": b"m", "hd/env/texture/pd2r25d/t.texture": b"t"})
            I.publish(built, ["hd/env/model/pd2r25d/a.model"], shared, Path(tmp) / "data")
            f = shared / "hd/env/model/pd2r25d/a.model"
            self.assertNotEqual(f.stat().st_ino, (built / "hd/env/model/pd2r25d/a.model").stat().st_ino)
            with self.assertRaises(PermissionError):   # what an older install's sync through a junction would do
                f.write_bytes(b"through the link")
            self.assertTrue((shared / "hd/env/texture/pd2r25d").is_dir())   # every junction has its target
            put(built, {"hd/env/model/pd2r25d/a.model": b"other"})
            I.publish(built, ["hd/env/model/pd2r25d/a.model"], shared, Path(tmp) / "data")   # another lane's publish of the same key
            self.assertEqual(f.read_bytes(), b"m")
            self.assertEqual([p.name for p in shared.parent.iterdir()], ["k"])
            os.chmod(f, 0o666)

    def run_main(self, tmp: Path, built: dict, maps=(), link=()):
        """main in copy mode (LINK: ["--link", MOD_DATA]) on a mocked build of BUILT (rel: bytes) -> the build mock."""
        from unittest import mock
        put(tmp / "game", {".build.info": b"v1"})
        args = ["--game", str(tmp / "game"), "--data", str(tmp / "proj"), "--cache", str(tmp / "cache"), *link]
        def build(*a):
            out = tmp / "built"
            if out.exists():
                writable_tree(out)
            put(out, built)
            return out
        with mock.patch.dict(os.environ, {"PD2R_MXL": str(tmp), "PD2R_ESRGAN": str(tmp / "x.exe")}),                 mock.patch.object(I, "maps", return_value=list(maps)),                 mock.patch.object(I, "cache_key", return_value="k"),                 mock.patch.object(I, "pd2r_names", side_effect=lambda m, d: m),                 mock.patch.object(I, "d2r_extract", return_value={}),                 mock.patch.object(I, "build", side_effect=build) as b:
            I.main(args)
        return b

    def test_a_scene_changed_since_the_check_fails_warm_as_cold_and_lays_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data, img = tmp / "proj/files/data", "hd/env/model/pd2r25d/a.model"
            built = {img: b"m", "hd/env/texture/pd2r25d/t.texture": b"t", "hd/env/preset/pd2r25d/x.json": b"{}"}
            put(data, {"hd/env/preset/pd2r25d/x.json": b"{}"})
            self.assertEqual(self.run_main(tmp, built).call_count, 1)
            self.assertEqual(self.run_main(tmp, built).call_count, 0)   # complete and matching: reused
            put(data, {"hd/env/preset/pd2r25d/x.json": b"{1}"})   # a scene-only change: the key stays
            with self.assertRaises(SystemExit) as warm:
                self.run_main(tmp, built)
            self.assertIn("x.json", str(warm.exception))
            with self.assertRaises(SystemExit):   # the cold path refuses the same build
                I.check_against_git(tmp / "built", data, tmp / "keep")
            self.assertEqual((data / img).read_bytes(), b"m")   # what was laid stays
            writable_tree(tmp / "cache")

    def test_link_onto_mod_data_with_a_stale_bin_stops_before_anything_is_built(self):
        import struct
        old, cur = struct.pack("<2i", 0, 4), struct.pack("<2iI28x3I", 1, 4, 0x1234, 0, 0, 1)   # #3043: an entry short
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            put(tmp / "proj/files/data", {I.S.LOD_DESC: cur})
            put(tmp / "mod", {I.S.LOD_DESC: old})
            with self.assertRaises(SystemExit) as e:
                self.run_main(tmp, {}, link=["--link", str(tmp / "mod")])
            self.assertNotEqual(e.exception.code, 0)
            self.assertIn(str(tmp / "mod" / I.S.LOD_DESC), str(e.exception))
            self.assertFalse((tmp / "cache").exists())   # nothing built, published or linked
            put(tmp / "mod", {I.S.LOD_DESC: cur + b"pad"})   # same entries: passes
            I.check_mod_bin(tmp / "proj/files/data", tmp / "mod")

    def test_an_empty_or_partial_tree_is_built_again_and_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            img = "hd/env/model/pd2r25d/a.model"
            built = {img: b"m", "hd/env/texture/pd2r25d/t.texture": b"t"}
            shared = tmp / "cache/installed/k"
            shared.mkdir(parents=True)   # an empty key folder
            self.assertIs(I.verify_installed(shared, tmp / "proj/files/data", []), False)
            self.assertEqual(self.run_main(tmp, built).call_count, 1)
            self.assertEqual((tmp / "proj/files/data" / img).read_bytes(), b"m")
            os.chmod(shared / img, stat.S_IREAD | stat.S_IWRITE)
            (shared / img).unlink()   # damaged after publish
            self.assertIs(I.verify_installed(shared, tmp / "proj/files/data", []), False)
            self.assertEqual(self.run_main(tmp, built).call_count, 1)
            self.assertEqual((shared / img).read_bytes(), b"m")
            self.assertIs(I.verify_installed(shared, tmp / "proj/files/data", []), True)
            writable_tree(tmp / "cache")

    def test_a_tree_from_before_the_manifest_is_checked_by_its_scenes_models_then_kept(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            data, shared = tmp / "data", tmp / "installed/k"
            m = {"name": "pd2r25d/x.ds1"}
            scene = {"dependencies": {"models": [{"path": "data/hd/env/model/pd2r25d/x/a.model"},
                                                 {"path": "data/hd/env/model/stock/b.model"}]}}   # D2R's own: not ours
            put(data, {"hd/env/preset/pd2r25d/x.json": json.dumps(scene).encode()})
            put(shared, {"hd/env/model/pd2r25d/x/a_lod0.model": b"m", "hd/env/texture/pd2r25d/t.texture": b"t"})
            self.assertIs(I.verify_installed(shared, data, [m]), True)   # no rebuild of today's trees
            self.assertEqual(set(json.loads((shared / I.MANIFEST).read_text("utf-8"))["checked"]),
                             set(I.scene_rels([m])))
            self.assertIs(I.verify_installed(shared, data, [m]), True)
            put(data, {"hd/env/preset/pd2r25d/x.json": b"{}"})
            with self.assertRaises(SystemExit):
                I.verify_installed(shared, data, [m])
            (shared / I.MANIFEST).unlink()
            (shared / "hd/env/model/pd2r25d/x/a_lod0.model").unlink()
            put(data, {"hd/env/preset/pd2r25d/x.json": json.dumps(scene).encode()})
            self.assertIs(I.verify_installed(shared, data, [m]), False)   # a model the scene names is missing

    def test_a_linked_file_is_unlinked_before_it_is_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache, merged = Path(tmp) / "cache", Path(tmp) / "merged"
            put(cache, {"a": b"map a", "b": b"map b"})
            merged.mkdir()
            I.link_or_copy(cache / "a", merged / "x")
            I.link_or_copy(cache / "b", merged / "x")   # a later map's file of the same path
            self.assertEqual(((cache / "a").read_bytes(), (merged / "x").read_bytes()), (b"map a", b"map b"))

    @unittest.skipUnless(os.name == "nt", "windows-only: junctions (cmd mklink) and kernel32")
    def test_prune_keeps_the_newest_and_the_current_tree(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for i, n in enumerate(["cur", "a", "b", "c", "d", "e"]):
                put(root / n, {"f": n.encode()})
                os.chmod(root / n / "f", 0o444)
                os.utime(root / n, (1000 + i, 1000 + (0 if n == "cur" else i)))
            (root / "x.del").mkdir()
            put(root / f"k.{os.getpid()}.tmp", {"f": b"a publish in progress"})
            put(root / "k.999999999.tmp", {"f": b"its process died"})
            os.chmod(root / "k.999999999.tmp" / "f", 0o444)
            I.prune_installed(root, "cur")
            self.assertEqual(sorted(o.name for o in root.iterdir()), ["c", "cur", "d", "e", f"k.{os.getpid()}.tmp"])

    @unittest.skipUnless(os.name == "nt", "windows-only: junctions (cmd mklink)")
    def test_prune_keeps_a_tree_a_slot_junction_points_into(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            root = tmp / "cache/installed"
            for i, n in enumerate(["old", "a", "b", "c", "d", "cur"]):
                put(root / n, {I.IMAGES[0] + "/f": n.encode()})
                os.utime(root / n, (1000 + i, 1000 + i))
            (tmp / "slots/Slot3/mods").mkdir(parents=True)
            link = tmp / "slots/Slot3/mods/pd2r"
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(root / "old" / I.IMAGES[0])],
                           check=True, capture_output=True)
            try:
                with mock.patch.dict(os.environ, {"PD2R_SLOTS_DIR": str(tmp / "slots")}):
                    linked = I.linked_trees(tmp / "cache", tmp / "game", None, None)
                I.prune_installed(root, "cur", linked)
                self.assertEqual(sorted(o.name for o in root.iterdir()), ["b", "c", "cur", "d", "old"])
            finally:
                os.rmdir(link)   # the junction only

    @unittest.skipUnless(os.name == "nt", "windows-only: junctions (cmd mklink) and kernel32")
    def test_main_builds_and_checks_a_key_once_then_only_points_the_junctions(self):
        import os
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            put(tmp / "game", {".build.info": b"v1"})
            put(tmp / "built", {top + "/f": b"img" for top in I.IMAGES})
            key, made = ["k1"], []
            args = ["--game", str(tmp / "game"), "--data", str(tmp / "proj"), "--cache", str(tmp / "cache"),
                    "--link", str(tmp / "mod")]
            with mock.patch.dict(os.environ, {"PD2R_MXL": str(tmp), "PD2R_ESRGAN": str(tmp / "x.exe")}),                     mock.patch.object(I, "maps", return_value=[]),                     mock.patch.object(I, "cache_key", side_effect=lambda *a: key[0]),                     mock.patch.object(I, "pd2r_names", side_effect=lambda m, d: m),                     mock.patch.object(I, "d2r_extract", return_value={}) as extract,                     mock.patch.object(I, "build", return_value=tmp / "built") as build,                     mock.patch.object(I, "check_against_git", return_value=[t + "/f" for t in I.IMAGES]) as git,                     mock.patch.object(I, "point", side_effect=lambda *a, f=I.point: made.append(f(*a)) or made[-1]):
                I.main(args)
                I.main(args)   # the same key: no build, no check, no CASC read, the junctions current
                self.assertEqual((build.call_count, git.call_count, extract.call_count), (1, 1, 1))
                self.assertEqual(made, [2, 0])
                key[0] = "k2"
                I.main(args)
                self.assertEqual((build.call_count, git.call_count, made[-1]), (2, 2, 2))   # re-pointed
            self.assertEqual(os.path.realpath(tmp / "mod" / I.IMAGES[0]), os.path.realpath(tmp / "cache/installed/k2" / I.IMAGES[0]))
            for top in I.IMAGES:
                I.unlink(tmp / "mod" / top)

    @unittest.skipUnless(os.name == "nt", "windows-only: read-only bit and junctions (cmd mklink)")
    def test_unlink_removes_read_only_copies_and_leaves_a_junction_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            keep = tmp / "cache"
            put(keep, {"f": b"k"})
            os.chmod(keep / "f", stat.S_IREAD)
            copy = tmp / "mod" / "copy"
            put(copy, {"sub/a.model": b"x"})
            os.chmod(copy / "sub/a.model", stat.S_IREAD)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(copy / "link"), str(keep)], check=True, capture_output=True)
            I.unlink(copy)
            self.assertFalse(copy.exists())
            self.assertEqual((keep / "f").read_bytes(), b"k")
            os.chmod(keep / "f", stat.S_IWRITE)

    @unittest.skipUnless(os.name == "nt", "windows-only: junctions (cmd mklink) and kernel32")
    def test_point_junctions_each_image_folder_and_unlink_keeps_the_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, mod = Path(tmp) / "a", Path(tmp) / "b", Path(tmp) / "mod"
            for s in (a, b):
                put(s, {top + "/f": s.name.encode() for top in I.IMAGES})
            put(mod, {"hd/env/model/pd2r25d/old_copy": b"x"})   # an older install's real folder
            self.assertEqual(I.point(a, mod), 2)
            self.assertEqual(I.point(a, mod), 0)   # current: nothing to do
            self.assertTrue((mod / I.IMAGES[0]).is_junction())
            self.assertEqual((mod / I.IMAGES[0] / "f").read_bytes(), b"a")
            self.assertEqual(I.point(b, mod), 2)
            self.assertEqual((mod / I.IMAGES[1] / "f").read_bytes(), b"b")
            for top in I.IMAGES:
                I.unlink(mod / top)
                self.assertFalse((mod / top).exists())
                self.assertEqual((b / top / "f").read_bytes(), b"b")


    @unittest.skipUnless(os.name == "nt", "windows-only: junctions (cmd mklink)")
    def test_a_refused_switch_of_either_root_leaves_both_where_they_were(self):
        from unittest import mock
        real = subprocess.run
        for refuse in (1, 2):   # the model root's mklink, then the texture root's
            for before in ("junction", "copy"):
                with self.subTest(refuse=refuse, before=before), tempfile.TemporaryDirectory() as tmp:
                    a, b, mod = Path(tmp) / "a", Path(tmp) / "b", Path(tmp) / "mod"
                    for s in (a, b):
                        put(s, {top + "/f": s.name.encode() for top in I.IMAGES})
                    if before == "junction":
                        I.point(a, mod)
                    else:   # an older install's real folders
                        put(mod, {top + "/f": b"copy" for top in I.IMAGES})
                    calls = []

                    def run(cmd, *args, **kw):
                        calls.append(cmd)
                        if len(calls) == refuse:
                            return subprocess.CompletedProcess(cmd, 1, "", "refused")
                        return real(cmd, *args, **kw)
                    with mock.patch.object(I.subprocess, "run", side_effect=run), self.assertRaises(SystemExit):
                        I.point(b, mod)
                    for top in I.IMAGES:
                        self.assertEqual((mod / top / "f").read_bytes(), b"a" if before == "junction" else b"copy")
                        self.assertFalse(os.path.lexists(mod / (top + I.ASIDE)))
                        self.assertEqual((b / top / "f").read_bytes(), b"b")
                    self.assertEqual(I.point(b, mod), 2)   # then a switch that works moves both
                    for top in I.IMAGES:
                        self.assertEqual(os.path.realpath(mod / top), os.path.realpath(b / top))
                        self.assertFalse(os.path.lexists(mod / (top + I.ASIDE)))
                        I.unlink(mod / top)
                    self.assertEqual((a / I.IMAGES[0] / "f").read_bytes(), b"a")


class DefaultCacheTests(unittest.TestCase):
    def test_explicit_then_shared_then_checkout(self):
        from unittest import mock
        own = str(I.ROOT / ".cache" / "25d")
        for env, want in (({}, own), ({"PD2R_CACHE": ""}, own),
                          ({"PD2R_CACHE": "shared"}, os.path.join("shared", "25d")),
                          ({"PD2R_25D_CACHE": "mine", "PD2R_CACHE": "shared"}, "mine")):
            with mock.patch.dict(os.environ, env):
                for k in {"PD2R_25D_CACHE", "PD2R_CACHE"} - env.keys():
                    os.environ.pop(k, None)
                self.assertEqual(I.default_cache(), want)


class PreflightTests(unittest.TestCase):
    """#3090: --preflight counts the maps whose upscale step is cached, missing, or not keyable yet (no stage 1x)."""
    def test_counts_hits_misses_and_maps_with_no_stage1(self):
        import contextlib
        import io
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "maps"
            for k in ("s1a", "s1b"):
                (store / k / "out/export").mkdir(parents=True)
                (store / k / "out/export" / "a_atlas.png").write_bytes(k.encode())
                (store / k / ".done").write_text(k)
            maps_ = [{"name": n} for n in ("hit", "miss", "none")]
            ka = I.upscale_key(store / "s1a" / "out", {})
            (store / ka).mkdir()
            (store / ka / ".done").write_text(ka)
            out = io.StringIO()
            with mock.patch.object(I, "map_env", return_value={}), mock.patch.object(I, "Devices"), \
                    mock.patch.object(I, "map_key", side_effect=lambda m, *_: {"hit": "s1a", "miss": "s1b"}.get(m["name"], "gone")), \
                    mock.patch.object(I, "build_map", side_effect=AssertionError("a build step ran")), \
                    contextlib.redirect_stdout(out):
                code = I.preflight(Path(tmp), Path(tmp), {}, Path(tmp), Path(tmp), maps_, stage1=False)
            r = json.loads(out.getvalue())
            self.assertEqual(code, 1)
            self.assertEqual((r["upscale_hits"], r["misses"], r["no_stage1"]), (1, ["miss"], ["none"]))

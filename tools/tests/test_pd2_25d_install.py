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
            put(built, {"hd/env/model/mxl/a.model": b"m", "hd/env/preset/pd2r25d/x.json": b"{}"})
            put(data, {"hd/env/preset/pd2r25d/x.json": b"{}"})
            self.assertEqual(I.check_against_git(built, data, keep), ["hd/env/model/mxl/a.model"])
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
            put(out, {"hd/env/model/mxl/a.model": b"new", "hd/env/texture/mxl/t.texture": b"same", ".done": b"k"})
            put(data, {"hd/env/model/mxl/a.model": b"old", "hd/env/texture/mxl/t.texture": b"same",
                       "hd/env/model/mxl/stale.model": b"x", "hd/env/preset/keep.json": b"{}"})
            self.assertEqual(I.lay(out, data), (1, 1, 1))
            self.assertEqual((data / "hd/env/model/mxl/a.model").read_bytes(), b"new")
            self.assertFalse((data / "hd/env/model/mxl/stale.model").exists())
            self.assertTrue((data / "hd/env/preset/keep.json").exists())   # outside IMAGES: never touched
            self.assertFalse((data / ".done").exists())


if __name__ == "__main__":
    unittest.main()

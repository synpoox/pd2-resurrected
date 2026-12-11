"""link_maps (#3054): keep the tree a mod already links, else the newest finished one; never an unfinished tree."""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import link_maps as L  # noqa: E402


class Pick(unittest.TestCase):
    def tree(self, installed, name, done=True):
        t = installed / name
        (t / L.I.IMAGES[0]).mkdir(parents=True)
        if done:
            (t / L.I.MANIFEST).write_text("{}")
            time.sleep(0.02)
        return t

    def test_newest_finished_tree(self):
        with tempfile.TemporaryDirectory() as d:
            inst, mod = Path(d) / "installed", Path(d) / "mod"
            self.tree(inst, "old")
            new = self.tree(inst, "new")
            self.tree(inst, "building", done=False)
            self.assertEqual(L.pick(inst, mod), new)
            self.assertIsNone(L.pick(Path(d) / "none", mod))

    @unittest.skipUnless(os.name == "nt", "directory junctions")
    def test_keeps_the_linked_tree(self):
        with tempfile.TemporaryDirectory() as d:
            inst, mod = Path(d) / "installed", Path(d) / "mod"
            old = self.tree(inst, "old")
            self.tree(inst, "new")
            link = mod / L.I.IMAGES[0]
            link.parent.mkdir(parents=True)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(old / L.I.IMAGES[0])], check=True, capture_output=True)
            self.assertEqual(Path(os.path.realpath(L.pick(inst, mod))), Path(os.path.realpath(old)))


class StaleBin(unittest.TestCase):
    def test_a_stale_mod_bin_fails_before_any_link(self):
        import struct
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            for root, n in ((tmp / "proj/files/data", 1), (tmp / "mod", 0)):   # #3043: the mod's is an entry short
                (root / L.I.S.LOD_DESC).parent.mkdir(parents=True)
                (root / L.I.S.LOD_DESC).write_bytes(struct.pack("<2i", n, 4) + struct.pack("<I28x3I", 7, 0, 0, 1) * n)
            with mock.patch.object(L.I, "ROOT", tmp / "proj"), mock.patch.object(L.I, "point") as point:
                with self.assertRaises(SystemExit) as e:
                    L.main([str(tmp / "mod")])
            self.assertNotEqual(e.exception.code, 0)
            self.assertIn(str(tmp / "mod" / L.I.S.LOD_DESC), str(e.exception))
            point.assert_not_called()


if __name__ == "__main__":
    unittest.main()

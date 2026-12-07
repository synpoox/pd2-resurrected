import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_clean_rebuild as C  # noqa: E402


class CompareTest(unittest.TestCase):
    def test_differences_and_aliases(self):
        with tempfile.TemporaryDirectory() as tmp:
            built, tree = Path(tmp, "built"), Path(tmp, "tree")

            def put(root, rel, text):
                f = root / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_text(text)
            model, atlas = C.I.IMAGES[0], C.I.ATLASES
            put(built, f"{model}/a.model", "same")
            put(tree, f"{model}/a.model", "same")
            put(tree, f"{model}/other.model", "x")
            self.assertEqual(C.compare(built, tree, whole=False), [])
            self.assertEqual(C.compare(built, tree, whole=True), [f"{model}/other.model: not rebuilt"])
            put(built, f"{model}/a.model", "diff")   # same size, other bytes
            self.assertEqual(C.compare(built, tree, whole=False), [f"{model}/a.model: differs"])
            put(built, f"{atlas}/t/g-b_alb.texture", "atlas")
            put(tree, f"{atlas}/t/g-a_alb.texture", "atlas")
            self.assertEqual(C.atlas_aliases(built, tree),
                             {f"data/{atlas}/t/g-b_alb.texture": f"data/{atlas}/t/g-a_alb.texture"})


if __name__ == "__main__":
    unittest.main()

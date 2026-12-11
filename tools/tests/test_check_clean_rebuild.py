import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
            self.assertEqual(C.compare(built, tree), [f"{model}/other.model: not rebuilt"])
            self.assertEqual(C.compare(built, tree, ["descend"]), [])   # another map's, or shared
            put(tree, f"{model}/wallsprite/m/descend_2/r.model", "x")   # a map whose name starts the same
            put(tree, f"{atlas}/m/descend_2_floor0_alb.texture", "x")
            self.assertEqual(C.compare(built, tree, ["descend"]), [])
            mine = [f"{model}/wallsprite/m/descend/r.model", f"{model}/wallsprite/t/g-descend/w.model",
                    f"{atlas}/m/descend_floor0_alb.texture", f"{atlas}/t/g-descend_alb.texture"]
            for rel in mine:
                put(tree, rel, "x")
            self.assertEqual(C.compare(built, tree, ["descend"]), sorted(f"{r}: not rebuilt" for r in mine))
            for rel in [*mine, f"{model}/other.model", f"{model}/wallsprite/m/descend_2/r.model",
                        f"{atlas}/m/descend_2_floor0_alb.texture"]:
                (tree / rel).unlink()
            put(built, f"{model}/a.model", "diff")   # same size, other bytes
            self.assertEqual(C.compare(built, tree), [f"{model}/a.model: differs"])
            put(built, f"{atlas}/t/g-b_alb.texture", "atlas")
            put(tree, f"{atlas}/t/g-a_alb.texture", "atlas")
            self.assertEqual(C.atlas_aliases(built, tree),
                             {f"data/{atlas}/t/g-b_alb.texture": f"data/{atlas}/t/g-a_alb.texture"})

    def test_only_the_current_keys_tree_or_a_named_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            shared, game = Path(tmp, "cache"), Path(tmp, "game")
            (shared / "installed" / "stale").mkdir(parents=True)
            game.mkdir()
            (game / ".build.info").write_text("3.4")
            with mock.patch.object(C.I, "cache_key", return_value="now"):
                with self.assertRaisesRegex(SystemExit, "current key"):
                    C.pick_tree(shared, game, Path(tmp), [])
                (shared / "installed" / "now").mkdir()
                self.assertEqual(C.pick_tree(shared, game, Path(tmp), []).name, "now")
                self.assertEqual(C.pick_tree(shared, game, Path(tmp), [], shared / "installed" / "stale").name, "stale")
                with self.assertRaisesRegex(SystemExit, "no installed tree"):
                    C.pick_tree(shared, game, Path(tmp), [], shared / "gone")


if __name__ == "__main__":
    unittest.main()

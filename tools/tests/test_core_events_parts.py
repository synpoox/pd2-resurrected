"""core-events: part and counter orders are unique, and CMake globs every plugin target source (#943, #2866)."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "plugin" / "core-events"
CMAKE = (ROOT / "plugin" / "CMakeLists.txt").read_text(encoding="utf-8")


class CoreEventsParts(unittest.TestCase):
    def test_part_and_counter_orders_are_unique(self):
        text = [p.read_text(encoding="utf-8") for p in SRC.rglob("*.cpp")]
        for kind in ("PartReg", "CountersReg"):
            orders = [int(o) for t in text for o in re.findall(kind + r" \w+\((\d+),", t)]
            self.assertTrue(orders, kind)
            self.assertEqual(len(orders), len(set(orders)), kind + " order used twice")

    def test_cmake_builds_every_cpp(self):
        # Every target folder is globbed by name (#2866): a source builds when its folder's pattern is in a file(GLOB).
        globs = set(re.findall(r"[\w/-]+/\*\.cpp", " ".join(re.findall(r"file\(GLOB [^)]*\)", CMAKE))))
        for target in ("core-rules", "core-events", "core-ui"):
            for p in (ROOT / "plugin" / target).rglob("*.cpp"):
                folder = p.parent.relative_to(ROOT / "plugin").as_posix()
                self.assertIn(folder + "/*.cpp", globs, f"{folder}/{p.name} is not globbed")


if __name__ == "__main__":
    unittest.main()

"""PD2's map system plugin code is cut with nothing dangling (#964): the plugin's sources and includes."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

CORE_EVENTS = ROOT / "plugin" / "core-events"
REMOVED = ["map_stats", "map_deaths", "unique_maps", "unique_map_drops", "zhar", "map_bosses", "map_boss_ai"]


class PluginCut(unittest.TestCase):
    def test_removed_sources_are_gone_and_unnamed(self):
        for name in REMOVED:
            self.assertFalse((CORE_EVENTS / f"{name}.cpp").exists(), name)
            self.assertFalse((CORE_EVENTS / f"{name}.h").exists(), name)
        pattern = re.compile(r'#include "(%s)\.h"|core-events/(%s)\.cpp' % ("|".join(REMOVED), "|".join(REMOVED)))
        for p in list((ROOT / "plugin").rglob("*.cpp")) + list((ROOT / "plugin").rglob("*.h")) + [ROOT / "plugin" / "CMakeLists.txt"]:
            if "build" in p.relative_to(ROOT / "plugin").parts[:1]:
                continue
            self.assertIsNone(pattern.search(p.read_text(encoding="utf-8", errors="replace")), p.name)

    def test_every_cmake_source_exists(self):
        # A named source exists and every glob matches a file (#2866): a cut folder leaves no dangling pattern behind.
        cmake = (ROOT / "plugin" / "CMakeLists.txt").read_text(encoding="utf-8")
        names = re.findall(r"(?<![\w/$}-])([\w-]+/[\w/*-]+\.(?:cpp|rc))", cmake)
        self.assertIn("core-events/*.cpp", names)
        for f in names:
            self.assertTrue(any((ROOT / "plugin").glob(f)) if "*" in f else (ROOT / "plugin" / f).exists(), f)


if __name__ == "__main__":
    unittest.main()

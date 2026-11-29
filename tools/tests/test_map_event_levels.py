"""#2356: map_events.cpp Tier() counts every Cartographer slot level (slots.txt) as a map level."""
import csv
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLOTS = ROOT / "files/data/global/excel/d2rloader/cartographer/slots.txt"
SOURCE = ROOT / "plugin/core-events/map_events.cpp"


class MapEventLevelTests(unittest.TestCase):
    def test_slot_levels_match_slots_txt(self):
        with open(SLOTS, newline="", encoding="utf-8") as f:
            slots = {int(r["Level"]) for r in csv.DictReader(f, delimiter="\t")}
        body = re.search(r"SlotLevels\[\]\[2\] = \{(.*?)\};", SOURCE.read_text(encoding="utf-8")).group(1)
        levels = set()
        for first, last in re.findall(r"\{(\d+), (\d+)\}", body):
            levels.update(range(int(first), int(last) + 1))
        self.assertEqual(levels, slots)


if __name__ == "__main__":
    unittest.main()

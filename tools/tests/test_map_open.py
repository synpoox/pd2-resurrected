"""map_open.cpp's TempleSpots (#2456): each is lucionvault.ds1's negative-id object of that kind at that spot."""
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "plugin/core-events/map_open.cpp").read_text("utf-8")
DS1 = ROOT / "files/data/global/tiles/pd2r25d/lucionvault.ds1"
# 1.13c's preset table slot (150 x act + id) of each object: act I 111 ConsolationChest (397), 140 preset_placeholder_A
SLOT = {"LucionChest": 111, "SacrificeAltar": 140}


def ds1_objects(path):
    """A version 18 DS1's act and (type, id, x, y) objects."""
    data = path.read_bytes()
    ver, w, h, act, tag, files = struct.unpack_from("<6i", data)
    assert ver == 18, ver
    pos = 24
    for _ in range(files):
        pos = data.index(b"\0", pos) + 1
    walls, floors = struct.unpack_from("<2i", data, pos)
    pos += 8 + (walls * 2 + floors + 1 + (tag in (1, 2))) * (w + 1) * (h + 1) * 4
    count = struct.unpack_from("<i", data, pos)[0]
    return act, [struct.unpack_from("<4i", data, pos + 4 + i * 20) for i in range(count)]


class TempleSpots(unittest.TestCase):
    def test_spots_are_the_ds1s_objects(self):
        spots = [(o, int(x), int(y)) for o, x, y in re.findall(r"\{(LucionChest|SacrificeAltar), (\d+), (\d+)\}", SOURCE)]
        act, objects = ds1_objects(DS1)
        wanted = {(SLOT[o], x, y) for o, x, y in spots}
        found = {(150 * act + i, x, y) for t, i, x, y in objects if t == 2 and i < 0 and 150 * act + i in SLOT.values()}
        self.assertEqual(len(spots), 11)
        self.assertEqual(wanted, found)  # every spot is the DS1's, and no chest or altar of the DS1 is left out


if __name__ == "__main__":
    unittest.main()

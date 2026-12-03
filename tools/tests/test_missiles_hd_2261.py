"""#2261: D2R's HD `bone_spear_trail` unit has no VFX (vanilla Bone Spear draws spear and trail from its own `bone_spear`
model), so a missile whose client trail uses it must have a model itself, or HD draws nothing for it."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import pd2_missiles_hd as H  # noqa: E402
from pd2_table import Table, excel  # noqa: E402

EMPTY = "bone_spear_trail"


class Issue2261(unittest.TestCase):
    def test_parents_of_empty_hd_trails_have_a_model(self):
        data = ROOT / "files" / "data"
        models = json.loads((data / H.HD).read_text("utf-8-sig"))
        t = Table(excel(data) / "missiles.txt")
        subs = [t.header.index(f"CltSubMissile{i}") for i in (1, 2, 3)]
        parents = {r[0] for r in t.rows if r[0] and any(models.get(H.hd_key(r[s])) == EMPTY for s in subs if r[s])}
        self.assertTrue({"bonespear", "serpentspear", "putriddefilerdungeonspear"} <= parents)
        for name in sorted(parents):
            self.assertNotIn(models.get(H.hd_key(name), "null"), ("null", EMPTY), name)


if __name__ == "__main__":
    unittest.main()

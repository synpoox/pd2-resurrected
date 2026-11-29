"""Stash affinity's code lists (plugin/common/stash_home.h) match misc.txt (#1553)."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data_tables as D  # noqa: E402

HEADER = Path(__file__).resolve().parents[2] / "plugin" / "common" / "stash_home.h"


def lists() -> dict[str, list[str]]:
    text = HEADER.read_text(encoding="utf-8")
    found = re.findall(r"const char\* (\w+)\[\] = \{([^}]*)\}", text)
    return {name: re.findall(r'"(\w+)"', body) for name, body in found}


class StashAffinity(unittest.TestCase):
    def setUp(self):
        D.need(self)
        self.misc = {r["code"]: r for r in D.rows("misc") if r.get("code")}
        self.lists = lists()

    def tiers(self):
        return sorted(int(n[4:]) for n in self.lists if n[:4] == "Tier" and n[4:].isdigit())

    def test_tiers_are_the_tables_maps(self):  # #2383: each map stashes by its PD2 tier, its misc.txt type
        self.assertEqual(self.tiers(), [1, 2, 3, 4, 5])
        for tier in self.tiers():
            want = sorted(c for c, r in self.misc.items() if r["type"] == f"t{tier}m")
            self.assertEqual(self.lists[f"Tier{tier}"], want)
            self.assertLessEqual(len(want), 10)  # one row per base on a 10 x 10 page
        stashed = sorted(c for t in self.tiers() for c in self.lists[f"Tier{t}"])
        self.assertEqual(stashed, [f"m{n:02d}" for n in range(1, 41)])

    def test_codes_exist_once(self):
        names = [f"Tier{t}" for t in self.tiers()] + ["MapMaterials", "Bossing"]
        codes = [c for name in names for c in self.lists[name]]
        self.assertEqual(len(codes), len(set(codes)))
        for code in codes:
            self.assertIn(code, self.misc)

    def test_map_currency_stacks_to_fifty(self):
        for code in self.lists["MapMaterials"]:  # stash_home.h WithdrawMax: a stack taken out of the stash
            self.assertEqual(self.misc[code]["maxstack"], "50", code)

    def test_bossing_leaves_the_rotw_materials_tab_alone(self):
        for code in self.lists["MapMaterials"] + self.lists["Bossing"]:
            self.assertIn(self.misc[code]["AdvancedStashStackable"], ("", "0"), code)

    def test_the_stash_hotkey_sends_an_item_home(self):  # #1724: no self-check can run the plugin, so pin the wiring
        text = (HEADER.parents[1] / "core-ui" / "hotkeys.cpp").read_text(encoding="utf-8")
        self.assertIn("pd2::affinity::HomeOf(find.info.code)", text)
        self.assertIn("ItemContainer::SharedStash;", text)


if __name__ == "__main__":
    unittest.main()

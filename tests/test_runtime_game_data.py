"""Committed data contracts formerly checked during game runs."""

import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "files/data"


def _rows(table: str, key: str) -> dict:
    path = DATA / "global/excel" / f"{table}.txt"
    with path.open(encoding="latin-1", newline="") as stream:
        return {row[key]: row for row in csv.DictReader(stream, delimiter="\t", quoting=csv.QUOTE_NONE)}


class RuntimeGameData(unittest.TestCase):
    def test_teleport_policies(self):
        levels = _rows("levels", "Name")
        # PD2 mode 2 still applies in Duriel's lair. Mode 3 is mapped to 1 in D2R (#3177).
        expected = {
            "Act 2 - Duriel's Lair": "2",
            "Monastery Map": "1",
            "Realm of Terror": "1",
            "Sanctuary Of Sin Map": "1",
            "Imperial Boss Map": "1",
        }
        self.assertEqual({name: levels[name]["Teleport"] for name in expected}, expected)

    def test_chilling_armor_melee_retaliation(self):
        skills = _rows("skills", "skill")
        for name in ("Chilling Armor", "Chilling Armor SelfAura"):
            with self.subTest(skill=name):
                row = skills[name]
                self.assertEqual((row["auraevent2"], row["auraeventfunc2"]), ("damagedinmelee", "3"))

    def test_throw_fixture_missiles_have_hd_models(self):
        models = json.loads((DATA / "hd/missiles/missiles.json").read_text(encoding="utf-8-sig"))
        missiles = _rows("missiles", "Missile")
        fixtures = {
            "split-throw": {"splitthrowaxe": "throwaxe", "splitthrowaxereturn": "throwaxe"},
            "double-throw": {"doublethrowaxe": "throwaxe", "doublethrowknife": "throwknife", "doublethrowjav": "javelin"},
        }
        for name, expected in fixtures.items():
            with self.subTest(fixture=name):
                patch = ROOT / "tests/game/fixtures" / name / "patches" / f"010-{name}.json"
                ops = json.loads(patch.read_text(encoding="utf-8"))["ops"]
                self.assertEqual({op["key"] for op in ops if op["op"] == "clone_row" and op["table"] == "missiles"},
                                 expected.keys())
                self.assertEqual({op["missile"]: op["like"] for op in ops if op["op"] == "missile_hd"}, expected)
                for row, donor in expected.items():
                    self.assertIn(row, missiles)
                    self.assertNotIn(models[donor], ("", "null"), donor)
                    self.assertEqual(models[row], models[donor], row)

    def test_combustion_ring_parameters(self):
        skill = _rows("skills", "skill")["Combustion"]
        missile = _rows("missiles", "Missile")["combustion"]
        # PD2 S14 uses calc2 = par1 = 32 and the same missile movement parameters.
        self.assertEqual((skill["calc2"], skill["Param1"]), ("par1", "32"))
        self.assertEqual(tuple(missile[col] for col in ("Vel", "MaxVel", "VelLev", "Range")), ("20", "20", "", "38"))

    def test_bolt_splash_routes_and_radii(self):
        missiles = _rows("missiles", "Missile")
        expected = {
            "firebolt": ("Fire Bolt", "3"),
            "icebolt": ("Ice Bolt", "3"),
            **{f"blizzard{i}": ("Blizzard", "4") for i in range(1, 5)},
            "chillingarmorbolt": ("Chilling Armor", "4"),
        }
        for name, (skill, radius) in expected.items():
            with self.subTest(missile=name):
                row = missiles[name]
                self.assertEqual((row["Skill"], row["pSrvHitFunc"], row["sHitPar1"]), (skill, "62", radius))

    def test_blessed_hammer_routes(self):
        row = _rows("missiles", "Missile")["blessedhammer"]
        self.assertEqual((row["pSrvDoFunc"], row["pCltDoFunc"]), ("47", "80"))

    def test_ormus_roll_inputs(self):
        robe = _rows("uniqueitems", "index")["Ormus' Robes"]
        slot, = [i for i in range(1, 13) if robe[f"prop{i}"] == "sorc-skill-rand-ctc"]
        self.assertEqual(tuple(robe[f"{key}{slot}"] for key in ("par", "min", "max")), ("2", "12", "26"))

    def test_ring_corruption_roll_and_outcome_take_a_worldstone_shard(self):
        cube = _rows("cubemain", "description")
        for name, opcode in (("add corrupt factor to ring", "18"), ("ring -> destroyed (rare) (25%)", "16")):
            with self.subTest(recipe=name):
                row = cube[name]
                self.assertEqual((row["enabled"], row["op"], row["param"]), ("1", opcode, "414"))
                self.assertEqual((row["input 1"], row["input 2"]), ("ring", "wss,qty=1"))


if __name__ == "__main__":
    unittest.main()

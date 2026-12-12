"""Check the shared Rathma corpse binding against the shipped HD files."""
import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "art/monsters/rathma"
HD = ROOT / "files/data/hd/character"


class RathmaHD(unittest.TestCase):
    def test_corpse_binding(self):
        spec = json.loads((ART / "monster.json").read_bytes())
        units = json.loads((HD / "monsters.json").read_bytes())
        for name in ("rathmaBone", "rathmaBoneClone"):
            self.assertEqual(units[name], spec["unit"])
        unit = json.loads((HD / "enemy/rathmabone.json").read_bytes())
        path, = [c["state_machine_filename"] for e in unit["entities"]
                 for c in e["components"] if c["type"] == "UnitRootComponent"]
        machine = json.loads((ROOT / "files" / path).read_bytes())
        dead, = [s for s in machine["states"] if s["modeId"] == 12]
        self.assertEqual(dead["animationBindings"]["hth"], ["dead"])

        module = importlib.util.spec_from_file_location("corpse", ART / "src/corpse.py")
        corpse = importlib.util.module_from_spec(module)
        module.loader.exec_module(corpse)
        del dead["animationBindings"]["hth"]
        corpse.bind_corpse(machine, spec, [{"Name": "dead"}])
        self.assertEqual(dead["animationBindings"]["hth"], ["dead"])
        with self.assertRaisesRegex(ValueError, "DD clip"):
            corpse.bind_corpse(machine, spec, [])

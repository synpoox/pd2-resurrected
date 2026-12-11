"""Plugins reach loader-thunk entries by signature only (#3069).

These rvas_93847 entries sit in D2R's .maho section, whose thunks and slots are laid out per loader build: on loader 1.4.0
the fixed rva::SetUnitStateKey held data, and core-rules' item_skillonequip tick faulted there (Innocence).
"""
import re
import unittest
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[2] / "plugin"
# Every toolkit rvas_93847 value at or above .maho (0x3e29000)
NAMES = ["SetUnitStateKey", "EventDispatchSlot", "DamageTypeStepSlot", "CrushingBlowApplySlot"]


class LoaderThunkRvas(unittest.TestCase):
    def test_only_signature_entries(self):
        fixed = re.compile(r"(?<!sig::)\b(" + "|".join(NAMES) + r")\b")
        bad = []
        for path in PLUGIN.rglob("*"):
            if path.suffix not in (".cpp", ".h") or "tests" in path.relative_to(PLUGIN).parts:
                continue
            for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                code = line.split("//", 1)[0]
                if fixed.search(code):
                    bad.append(f"{path.relative_to(PLUGIN)}:{n}: {line.strip()}")
        self.assertEqual(bad, [], "use d2r::sig:: for loader-thunk entries")


if __name__ == "__main__":
    unittest.main()

import json
import unittest
from pathlib import Path


class LegacyStashTest(unittest.TestCase):
    def test_tab_widgets_reference_valid_dc6_frames(self):
        root = Path(__file__).resolve().parents[2]
        layout = root / "files/data/global/ui/layouts/bankexpansionlayout.json"
        widgets = json.loads(layout.read_text(encoding="utf-8"))["children"]
        checked = set()
        for widget in widgets:
            fields = widget["fields"]
            if widget["type"] != "TabBarWidget" or fields.get("filename") != r"PANEL\buyselltabs":
                continue
            checked.add(widget["name"])
            for key in ("inactiveFrames", "activeFrames", "disabledFrames"):
                with self.subTest(widget=widget["name"], state=key):
                    self.assertEqual(len(fields[key]), fields["tabCount"])
                    self.assertTrue(all(0 <= frame < 16 for frame in fields[key]), fields[key])
        self.assertEqual(checked, {"BankTabs", "pd2rMapsTabs", "pd2rBossingTabs"})

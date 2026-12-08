"""Esc > Loot Filter in every character mode (#3100). D2R's Loot Filter button is only in the RotW pause layouts
(pauselayoutgarden*); the mod's Classic/Expansion pause layouts are D2RLoader 1.4's own with that native row added, so
settings-host's PausePanelMessage:OpenLootFilter route opens Pyre's panel there too, and D2R's screen without Pyre."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LAYOUTS = ROOT / "files/data/global/ui/layouts"
OPEN = "PausePanelMessage:OpenLootFilter"
# layouts hold // and /* */ comments and trailing commas
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.S)
# the rows each layout keeps from D2RLoader 1.4's copy, Recreate Game included
KEPT = {
    "pauselayouthd.json": ["Settings", "Exit", "RecreateGame", "ReturnToGame"],
    "controller/pauselayouthd.json": ["MessageLog", "Settings", "Help", "Exit", "RecreateGame"],
}


def load(path: Path):
    text = TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith('"') else "", path.read_text("utf-8"))
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", text))


def widgets(node):
    yield node
    for child in node.get("children", []):
        yield from widgets(child)


class PauseLootFilter(unittest.TestCase):
    def test_one_loot_filter_button_and_the_loader_rows_kept(self):
        for name, kept in KEPT.items():
            with self.subTest(layout=name):
                root = load(LAYOUTS / name)
                self.assertEqual(root["name"], "PauseLayout")
                buttons = {w["name"]: w.get("fields", {}) for w in widgets(root) if w.get("type") == "ButtonWidget"}
                opens = [n for n, f in buttons.items() if f.get("onClickMessage") == OPEN]
                self.assertEqual(opens, ["LootFilter"], "exactly one Loot Filter button")
                self.assertEqual(buttons["LootFilter"].get("textString"), "@d2r:LootFilter")
                for row in kept:
                    self.assertIn(row, buttons)
                self.assertEqual(buttons["RecreateGame"].get("onClickMessage"), "PausePanelMessage:RecreateGame")
                self.assertNotIn("Chronicle", buttons, "Chronicle is RotW's own row")

    def test_controller_focus_reaches_loot_filter(self):
        root = load(LAYOUTS / "controller/pauselayouthd.json")
        nav = {w["name"]: w.get("fields", {}).get("navigation", {}) for w in widgets(root)}
        for name, links in nav.items():
            for way, target in links.items():
                self.assertIn(target["name"], nav, f"{name} {way} goes to a missing widget")
        self.assertEqual(nav["RecreateGame"]["down"]["name"], "LootFilter")
        self.assertEqual(nav["LootFilter"], {"up": {"name": "RecreateGame"}})

    def test_rotw_and_legacy_keep_their_native_layouts(self):
        # RotW already has the native button (a copy would duplicate it); D2R has no legacy loot filter screen
        for name in ("pauselayoutgardenhd.json", "controller/pauselayoutgardenhd.json", "pauselayout.json",
                     "pauselayoutgarden.json"):
            self.assertFalse((LAYOUTS / name).exists(), name)

    def test_settings_host_routes_the_native_message(self):
        source = (ROOT / "plugin/settings-host/plugin.cpp").read_text("utf-8")
        target, command = OPEN.split(":")
        self.assertIn(f'std::strcmp(event->target, "{target}") == 0 && std::strcmp(event->command, "{command}") == 0',
                      source)


if __name__ == "__main__":
    unittest.main()

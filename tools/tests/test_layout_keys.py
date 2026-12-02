"""No UI layout object names a member twice (#2624). D2R applies a repeated "text/style" over the first one (a game check
on build 93847's own video options), so a second copy hides which style a control really gets: define it once."""
import json
import re
import unittest
from pathlib import Path

LAYOUTS = Path(__file__).resolve().parents[2] / "files/data/global/ui/layouts"
# layouts hold // and /* */ comments and trailing commas: drop them outside strings, then json.loads
TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/', re.S)


def repeated_keys(text: str) -> list[str]:
    text = TOKEN.sub(lambda m: m.group(0) if m.group(0).startswith('"') else "", text)
    text = re.sub(r",(\s*[}\]])", r"\1", text)
    found = []

    def pairs(items):
        keys = [k for k, _ in items]
        found.extend(k for i, k in enumerate(keys) if k in keys[:i])
        return dict(items)

    json.loads(text, object_pairs_hook=pairs)
    return found


class LayoutKeys(unittest.TestCase):
    def test_repeated_member_is_caught(self):
        self.assertEqual(repeated_keys('{"a": {"text/style": "$S", // x\n "text/style": {"pointSize": 1},},}'),
                         ["text/style"])

    def test_no_layout_repeats_a_member(self):
        bad = [f"{p.relative_to(LAYOUTS)}: {k}" for p in sorted(LAYOUTS.rglob("*.json"))
               for k in repeated_keys(p.read_text("utf-8-sig"))]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()

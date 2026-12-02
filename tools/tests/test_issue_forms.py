"""Player issue forms stay short: one required field each, triage labels kept (#2632)."""
import pathlib
import re
import unittest

FORMS = pathlib.Path(__file__).resolve().parents[2] / ".github" / "ISSUE_TEMPLATE"
LABELS = {
    "bug.yml": ["needs-triage", "bug"],
    "feature.yml": ["needs-triage", "enhancement"],
    "pd2-parity.yml": ["needs-triage", "bug"],
    "test-report.yml": ["needs-triage"],
    "visual.yml": ["needs-triage", "bug"],
}


class IssueForms(unittest.TestCase):
    def test_forms(self):
        self.assertEqual(sorted(p.name for p in FORMS.glob("*.yml") if p.name != "config.yml"), sorted(LABELS))
        for name, labels in LABELS.items():
            text = (FORMS / name).read_text(encoding="utf-8")
            with self.subTest(name):
                self.assertIn(f"labels: {labels}".replace("'", '"'), text)
                self.assertEqual(text.count("required: true"), 1)
                ids = re.findall(r"^    id: (\S+)$", text, re.M)
                self.assertEqual(len(ids), len(set(ids)))
                self.assertLessEqual(len(ids), 5)
                self.assertNotRegex(text, r"type: (checkboxes|dropdown)")


if __name__ == "__main__":
    unittest.main()

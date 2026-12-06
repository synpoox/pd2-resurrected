"""gate.yml's docs-only flags for the toolkit's tools/docs_only.py (#2551, #2877): only pure docs changes skip table-diff.

The classifier itself is tested in the toolkit; this checks the flags this repo passes it.
"""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import pd2_table  # noqa: E402

GATE = (ROOT / ".github/workflows/gate.yml").read_text(encoding="utf-8")
FLAGS = re.findall(r'--(docs|gate-input) "([^"]+)"', GATE)
spec = importlib.util.spec_from_file_location("docs_only", pd2_table.toolkit(ROOT) / "tools" / "docs_only.py")
classifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(classifier)


def docs_only(paths):
    docs = classifier.DEFAULT_DOCS + tuple(p for k, p in FLAGS if k == "docs")
    return classifier.docs_only(paths, docs, [p for k, p in FLAGS if k == "gate-input"])


class DocsOnly(unittest.TestCase):
    def test_gate_passes_flags(self):
        self.assertIn(("docs", "changelog.d/*"), FLAGS)
        self.assertIn(("gate-input", "docs/deviations/*"), FLAGS)

    def test_docs_only(self):
        self.assertTrue(docs_only(["README.md", "docs/roadmap.md", "docs/img/x.png", "changelog.d/1-x.md", "plugin/a/README.md"]))
        self.assertTrue(docs_only(["docs/deviations-notes.md", "docs/deviationsx/a.md"]))  # not the list

    def test_gate_inputs_run_the_gate(self):
        for paths in (["files/data/x"], ["docs/deviations.md"], ["tools/x.py"], ["plugin/x.cpp"], [".github/x.yml"],
                      ["README.md", "tools/x.py"], ["docs/a.md", "docs/deviations.md"], ["Docs/Deviations.MD"],
                      ["docs/x.txt", "files/data/x.txt"],  # a rename, as git diff --no-renames lists it
                      # #2870: the deviation list folder, any file in it, any case, beside a docs change
                      ["docs/deviations/03-features-approximated-1.md"], ["docs/deviations/README.md"],
                      ["docs/deviations/_split.py"], ["Docs/Deviations/10-Gate-Patterns.MD"],
                      ["docs/roadmap.md", "docs/deviations/09-data-rows.md"]):
            with self.subTest(paths):
                self.assertFalse(docs_only(paths))

    def test_empty_runs_the_gate(self):
        self.assertFalse(docs_only([]))
        self.assertFalse(docs_only(["", "  "]))


if __name__ == "__main__":
    unittest.main()

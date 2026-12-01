"""tools/gate_docs_only.py (#2551): only pure docs changes skip the table-diff gate."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gate_docs_only import docs_only  # noqa: E402


class DocsOnly(unittest.TestCase):
    def test_docs_only(self):
        self.assertTrue(docs_only(["README.md", "docs/roadmap.md", "docs/img/x.png", "changelog.d/1-x.md", "plugin/a/README.md"]))

    def test_gate_inputs_run_the_gate(self):
        for paths in (["files/data/x"], ["docs/deviations.md"], ["tools/x.py"], ["plugin/x.cpp"], [".github/x.yml"],
                      ["README.md", "tools/x.py"], ["docs/a.md", "docs/deviations.md"], ["Docs/Deviations.MD"],
                      ["docs/x.txt", "files/data/x.txt"]):  # a rename, as git diff --no-renames lists it
            with self.subTest(paths):
                self.assertFalse(docs_only(paths))

    def test_empty_runs_the_gate(self):
        self.assertFalse(docs_only([]))
        self.assertFalse(docs_only(["", "  "]))


if __name__ == "__main__":
    unittest.main()

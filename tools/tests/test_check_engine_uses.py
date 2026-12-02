"""tools/check_engine_uses.py (#2680): fixed-address and undeclared-entry findings, the marker ratchet, the real tree, the cache file."""
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))

import check_engine_uses as cu  # noqa: E402
import pd2_table  # noqa: E402

KIT = pd2_table.toolkit(ROOT)
MARK = cu.MARKER + "\n"


def check(files):
    """Findings (rel, line, rule, text) of a scratch plugin tree {relative path: source}."""
    with tempfile.TemporaryDirectory() as tmp:
        for rel, text in files.items():
            path = Path(tmp) / "plugin" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return cu.Plugin(tmp, KIT).check()


class CheckEngineUses(unittest.TestCase):
    def test_fixed_address_fails(self):
        bad = check({"core-rules/a.cpp": "void F() { d2r::Engine<int(*)()>(d2r::rva::GetSkillRecord)(); }\n"})
        self.assertEqual([(b[0], b[2]) for b in bad], [("core-rules/a.cpp", 1)])

    def test_image_base_fails(self):
        self.assertTrue(check({"core-rules/a.cpp": "auto b = d2r::imageBase;\n"}))

    def test_undeclared_sig_fails_and_declared_passes(self):
        use = "void F() { d2r::Engine<int(*)()>(d2r::sig::GetSkillRecord)(); }\n"
        self.assertEqual(check({"core-rules/a.cpp": use})[0][2], 2)
        declared = "sigscan::Entry* const AUses[] = {&d2r::sig::GetSkillRecord};\n" + use
        self.assertEqual(check({"core-rules/a.cpp": declared}), [])

    def test_entries_fragment_of_an_included_header_declares(self):
        header = "sigscan::Entry* const HEntries[] = {&d2r::sig::GetSkillRecord};\n"
        use = '#include "h.h"\nvoid F() { d2r::Engine<int(*)()>(d2r::sig::GetSkillRecord)(); }\n'
        self.assertEqual(check({"common/h.h": header, "core-rules/a.cpp": use}), [])

    def test_marker_skips_a_file_and_a_clean_marked_file_fails(self):
        self.assertEqual(check({"core-rules/a.cpp": MARK + "auto x = d2r::rva::GetSkillRecord;\n"}), [])
        self.assertEqual(check({"core-rules/a.cpp": MARK + "int x = 1;\n"})[0][2], 3)

    def test_real_tree_passes(self):
        bad = cu.Plugin(ROOT, KIT).check()
        self.assertEqual(bad, [], "\n".join(f"plugin/{r}:{n}: {t}" for r, n, _, t in bad[:20]))

    def test_generated_cache_shape(self):
        rows = re.findall(r'^R\((\w+), 0x([0-9a-f]+), "([0-9a-f? ]+)"\)$',
                          (ROOT / "plugin" / "common" / "loader140_cache.inc").read_text(encoding="utf-8"), re.M)
        self.assertGreater(len(rows), 300)
        for name, _, text in rows:
            toks = text.split()
            self.assertEqual(len(toks), 24, name)
            self.assertGreaterEqual(sum(t != "??" for t in toks), 4, name)
        self.assertEqual(len({r[0] for r in rows}), len(rows))


if __name__ == "__main__":
    unittest.main()

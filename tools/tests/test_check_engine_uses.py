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
        declared = "sigscan::Entry* const AUses[] = {&d2r::sig::GetSkillRecord};\nPartReg r(1, 'a', I, AUses);\n" + use
        self.assertEqual(check({"core-rules/a.cpp": declared}), [])

    def test_entries_fragment_of_an_included_header_declares(self):
        header = "sigscan::Entry* const HEntries[] = {&d2r::sig::GetSkillRecord};\n"
        use = '#include "h.h"\nvoid F() { d2r::Engine<int(*)()>(d2r::sig::GetSkillRecord)(); }\n'
        self.assertEqual(check({"common/h.h": header, "core-rules/a.cpp": use}), [])

    def test_marker_skips_a_file_and_a_clean_marked_file_fails(self):
        self.assertEqual(check({"core-rules/a.cpp": MARK + "auto x = d2r::rva::GetSkillRecord;\n"}), [])
        self.assertEqual(check({"core-rules/a.cpp": MARK + "int x = 1;\n"})[0][2], 3)

    def test_fragment_must_be_spread_into_uses(self):
        header = "sigscan::Entry* const HEntries[] = {&d2r::sig::UnitDead, &d2r::sig::AiIdle};\n"
        part = '#include "h.h"\nsigscan::Entry* const PUses[] = {&d2r::sig::UnitDead};\nPartReg r(1, "p", Install, PUses);\n'
        bad = check({"common/h.h": header, "core-events/p.cpp": part})
        self.assertEqual([(b[2], "AiIdle" in b[3]) for b in bad], [(5, True)])
        full = part.replace("{&d2r::sig::UnitDead}", "{&d2r::sig::UnitDead, &d2r::sig::AiIdle}")
        self.assertEqual(check({"common/h.h": header, "core-events/p.cpp": full}), [])

    def test_orphan_uses_array_fails(self):
        bad = check({"core-events/p.cpp": "sigscan::Entry* const POrphanUses[] = {&d2r::sig::UnitDead};\n"})
        self.assertEqual([b[2] for b in bad], [5])

    def test_only_entry_lists_declare(self):
        lambda_list = "auto XUses = [] { return std::array{&d2r::sig::UnitDead}; };\nvoid F() { d2r::sig::UnitDead.address; }\n"
        self.assertEqual(check({"core-rules/a.cpp": lambda_list})[0][2], 2)

    def test_sig_namespace_import_and_scan_unique_fail(self):
        self.assertTrue(check({"core-rules/a.cpp": "using namespace d2r::sig;\n"}))
        self.assertTrue(check({"core-rules/a.cpp": "namespace s = d2r::sig;\n"}))
        self.assertTrue(check({"core-rules/a.cpp": "auto a = sigscan::ScanUnique(exeBase, 1, pat);\n"}))

    def test_named_in_image_constant_without_call_token_fails(self):
        self.assertTrue(check({"core-rules/a.cpp": "constexpr uint64_t Site = 0x493cc0;\nvoid F(uint64_t a) { a += Site; }\n"}))

    def test_never_hook_entry_cannot_be_patched(self):
        cache = "// never-hook: UnitStat\n"
        use = "sigscan::Entry* const PUses[] = {&d2r::sig::UnitStat};\nPartReg r(1, \"p\", I, PUses);\nvoid I() { PatchWrite(d2r::sig::UnitStat, 1); }\n"
        with tempfile.TemporaryDirectory() as tmp:
            for rel, text in {"common/loader140_cache.inc": cache, "core-events/p.cpp": use}.items():
                path = Path(tmp) / "plugin" / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            bad = cu.Plugin(tmp, KIT).check()
        self.assertTrue(any("never-hook" in b[3] for b in bad))

    def test_part_array_in_a_marked_file_needs_the_sentinel(self):
        marked = MARK + "auto x = d2r::rva::GetSkillRecord;\n" + 'sigscan::Entry* const PUses[] = {&d2r::sig::UnitDead};\nPartReg r(1, "p", I, PUses);\n'
        self.assertEqual(check({"core-events/p.cpp": marked})[0][2], 5)
        fixed = marked.replace("{&d2r", "{&pd2r::sig::NotPorted, &d2r")
        self.assertEqual(check({"core-events/p.cpp": fixed}), [])

    def test_unreferenced_list_does_not_declare(self):
        use = "sigscan::Entry* const JunkUses[] = {&d2r::sig::UnitDead};\nvoid F() { d2r::Engine<int(*)()>(d2r::sig::UnitDead)(); }\n"
        self.assertIn(2, {b[2] for b in check({"core-rules/a.cpp": use})})

    def test_install_defined_in_a_marked_file_needs_the_sentinel(self):
        row = 'sigscan::Entry* const PUses[] = {&d2r::sig::UnitDead};\nparts::Part g[] = {{"p", true, InstallP, nullptr, PUses}};\n'
        impl = MARK + "void InstallP() { auto x = d2r::rva::GetSkillRecord; }\n"
        bad = check({"core-rules/row.cpp": row, "core-rules/impl.cpp": impl})
        self.assertEqual([(b[0], b[2]) for b in bad], [("core-rules/row.cpp", 5)])
        fixed = row.replace("{&d2r", "{&pd2r::sig::NotPorted, &d2r")
        self.assertEqual(check({"core-rules/row.cpp": fixed, "core-rules/impl.cpp": impl}), [])

    def test_cache_masks_loader_owned_bytes(self):
        text = (ROOT / "plugin" / "common" / "loader140_cache.inc").read_text(encoding="utf-8")
        hooks = re.search(r"^// never-hook: (.*)$", text, re.M).group(1).split()
        self.assertIn("UnitStat", hooks)
        row = re.search(r'^R\(UnitStat, 0x[0-9a-f]+, "([^"]*)"\)', text, re.M).group(1).split()
        self.assertEqual(row[:4], ["??"] * 4)  # the loader's `ff 25` thunk bytes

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

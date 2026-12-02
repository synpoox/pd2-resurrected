"""Every engine address a plugin part reads goes through a declared signature entry (#2680, M-PD-07).

Loader 1.4.0 runs under a build guard Policy: d2r::imageBase stays 0, so a fixed-address read (`rva::Name`) returns null and a
call through it faults at RIP 0 (the #2697 smoke). A part reads addresses only through `d2r::sig::X` entries (or its own
`sigscan::Entry`, or an `d2r::api` field, which is a shared entry) that it declares in its `...Uses[]` array, a
`pd2r::Require({...})` list, or an `...Entries[]` fragment of a header it includes; a missing entry then turns the part
off by construction.

Checked in every plugin/**/*.{h,cpp} outside plugin/tests (a file carrying `// engine-uses: not ported (#2680)` is skipped):
  1. a fixed-address name (a toolkit rvas_93847/ constant, not offsets.h, value >= 0x1000, with a same-name D2R_SIG) is used;
     `imageBase` appears outside common/image_gate.h; an in-image hex literal (0x10000-0x3e30000) feeds a call address.
  2. `sig::X`, an own `sigscan::Entry`, or a `d2r::api.<field>` is read and X is not declared (see above).
  3. the marker is present but the file has no violation left (ratchet: remove the marker with the port).

  py -3 tools/check_engine_uses.py            check (exit 1 on any finding)
  py -3 tools/check_engine_uses.py --report   findings per plugin, per file, including the marked files
  py -3 tools/check_engine_uses.py --mark     add the marker to every unmarked file with a finding
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "// engine-uses: not ported (#2680)"
MARKER_RE = re.compile(r"^// engine-uses: not ported \(#2680\)\s*$", re.M)
IMAGE_LO, IMAGE_HI = 0x10000, 0x3E30000
# d2r::Api field -> entry (d2r.cpp BindOne): the field name with a capital first letter
API_FIELDS = ("getSkillRecord evalSkillCalc skillTargetXY skillTargetUnit createMissile missileRecord missileCount unitSeed "
              "setUnitSkillFlag applyMeleeHit unitStat unitStatNoParam summonPet setPetLevel petSkillStats addPetToParty "
              "pickSkillMissile unitDataFlag clientSkillTargetXY clientCreateMissile").split()
CALL_TOKENS = ("Engine<", "exeBase", "imageBase", "InstallInlineHook", "PatchWrite", "InstallHook", "HookBySignature")

_COMMENT_OR_STRING = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S)


def strip(text):
    """Comments and string/char literals blanked (newlines kept, so line numbers hold)."""
    return _COMMENT_OR_STRING.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def fixed_names(toolkit):
    """Names of the fixed engine addresses: rvas_93847/*.h (not offsets.h) values >= 0x1000 that have a same-name D2R_SIG or D2R_CACHE row."""
    src = Path(toolkit) / "shared" / "plugin-common" / "src"
    sigs = set(re.findall(r"^D2R_SIG\((\w+),", (src / "sig" / "shared.inc").read_text(encoding="utf-8"), re.M))
    for cache in (src / "sig").glob("cache_*.inc"):  # cache-only entries have an address and no signature
        sigs |= set(re.findall(r"^D2R_CACHE\((\w+), rva::", cache.read_text(encoding="utf-8"), re.M))
    names = set()
    for header in (src / "rvas_93847").glob("*.h"):
        if header.name == "offsets.h":
            continue
        for name, value in re.findall(r"constexpr\s+uint64_t\s+(\w+)\s*=\s*(0x[0-9a-fA-F]+)", header.read_text(encoding="utf-8")):
            if int(value, 16) >= 0x1000 and name in sigs:
                names.add(name)
    return names


def list_blocks(text):
    """Names inside every declaring list: `...Uses[]`/`...Entries[]` initialisers and pd2r::Require({...}) / Join calls."""
    out = set()
    for m in re.finditer(r"\w*(?:Uses|Entries)\b[^;{]*\{(.*?)\}\s*;", text, re.S):
        out.update(re.findall(r"&\s*(?:\w+::)*(\w+)", m.group(1)))
    for m in re.finditer(r"\bRequire\s*\(.*?\{(.*?)\}", text, re.S):
        out.update(re.findall(r"&\s*(?:\w+::)*(\w+)", m.group(1)))
    return out


class Plugin:
    def __init__(self, root, toolkit):
        self.root = Path(root)
        self.fixed = fixed_names(toolkit)
        self.files = {}
        for path in sorted((self.root / "plugin").rglob("*")):
            rel = path.relative_to(self.root / "plugin").as_posix()
            if path.suffix not in (".h", ".cpp") or rel.startswith(("tests/", "build/")):
                continue
            raw = path.read_text(encoding="utf-8", errors="replace")
            self.files[rel] = (raw, strip(raw))
        self.own = set()
        self.literals = {}  # a named constant with an in-image hex value, from any plugin file
        for _, text in self.files.values():
            self.own.update(re.findall(r"sigscan::Entry\s+(\w+)\s*[{=]", text))
            for name, value in re.findall(r"constexpr\s+(?:uint64_t|uintptr_t|size_t)\s+(\w+)\s*=\s*(0x[0-9a-fA-F]+)[uUlL]*\s*[;,]", text):
                if IMAGE_LO <= int(value, 16) <= IMAGE_HI:
                    self.literals[name] = value
        self._frag = {}

    def includes(self, rel):
        """Plugin files this one includes by quotes (same folder first, else the one file of that name)."""
        out = []
        for inc in re.findall(r'^\s*#include\s+"([^"]+)"', self.files[rel][0], re.M):
            near = (Path(rel).parent / inc).as_posix()
            same = [k for k in self.files if Path(k).name == Path(inc).name]
            if near in self.files:
                out.append(near)
            elif len(same) >= 1:
                out.append(same[0])
        return out

    def declared(self, rel, seen=None):
        """Entries a file declares: its own lists plus the Entries[] fragments of every header it includes (transitively)."""
        if rel in self._frag:
            return self._frag[rel]
        seen = seen if seen is not None else set()
        seen.add(rel)
        names = set(list_blocks(self.files[rel][1]))
        for inc in self.includes(rel):
            if inc not in seen:
                names |= self.declared(inc, seen)
        self._frag[rel] = names
        return names

    def findings(self, rel):
        """[(line, rule, text)] of one file, ignoring the marker."""
        text = self.files[rel][1]
        out = []

        def at(pos):
            return text.count("\n", 0, pos) + 1

        bare = re.search(r"using\s+namespace\s+(?:d2r::)?rva\s*;", text) is not None
        qualified = re.compile(r"\b(?:d2r::)?rva::(\w+)")
        for m in qualified.finditer(text):
            if m.group(1) in self.fixed:
                out.append((at(m.start()), 1, f"fixed address rva::{m.group(1)}"))
        if bare:
            for m in re.finditer(r"(?<![\w:.>])(" + "|".join(sorted(self.fixed, key=len, reverse=True)) + r")\b(?!\s*::)", text):
                out.append((at(m.start()), 1, f"fixed address {m.group(1)} (using namespace rva)"))
        if rel != "common/image_gate.h":
            for m in re.finditer(r"\bimageBase\b", text):
                out.append((at(m.start()), 1, "d2r::imageBase"))
        # in-image hex literals feeding a call address: directly, or through a named constant
        consts = self.literals
        for stmt in re.finditer(r"[^;{}]+", text):
            s = stmt.group(0)
            if not any(tok in s for tok in CALL_TOKENS):
                continue
            for lit in re.finditer(r"\b0x([0-9a-fA-F]+)\b", s):
                if IMAGE_LO <= int(lit.group(1), 16) <= IMAGE_HI:
                    out.append((at(stmt.start() + lit.start()), 1, f"in-image literal 0x{lit.group(1)}"))
            for name, value in consts.items():
                for use in re.finditer(r"(?<![\w.])" + name + r"\b(?!\s*=\s*0x)", s):
                    out.append((at(stmt.start() + use.start()), 1, f"in-image literal {name} = {value}"))
        # undeclared reads
        declared = self.declared(rel)
        reads = []
        for m in re.finditer(r"\bsig::([A-Z]\w*)", text):
            reads.append((m.start(), m.group(1)))
        for m in re.finditer(r"\bapi\s*\.\s*(\w+)", text):
            if m.group(1) in API_FIELDS:
                reads.append((m.start(), m.group(1)[0].upper() + m.group(1)[1:]))
        for name in self.own:
            for m in re.finditer(r"(?:Engine<[^;]*?>\(\s*|\b)" + name + r"\s*\.\s*(?:address|rva)\b|Engine<[^;>]*(?:>[^;>]*)*\(\s*" + name + r"\s*\)", text):
                reads.append((m.start(), name))
        inside = self._list_spans(text)
        for pos, name in reads:
            if name not in declared and not any(a <= pos < b for a, b in inside):
                out.append((at(pos), 2, f"undeclared entry {name}"))
        return sorted(set(out))

    @staticmethod
    def _list_spans(text):
        spans = []
        for m in re.finditer(r"\w*(?:Uses|Entries)\b[^;{]*\{(.*?)\}\s*;|\bRequire\s*\(.*?\{(.*?)\}", text, re.S):
            spans.append((m.start(), m.end()))
        return spans

    def check(self):
        """[(rel, line, rule, text)]: the findings that fail the build."""
        bad = []
        for rel, (raw, _) in self.files.items():
            marked = MARKER_RE.search(raw) is not None
            found = self.findings(rel)
            if marked:
                if not found:
                    bad.append((rel, 1, 3, "marker left on a clean file: remove `engine-uses: not ported`"))
            else:
                bad.extend((rel, line, rule, text) for line, rule, text in found)
        return bad


def toolkit_dir():
    sys.path.insert(0, str(ROOT / "tools"))
    import pd2_table
    return pd2_table.toolkit(ROOT)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--mark", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--toolkit")
    args = ap.parse_args(argv)
    plugin = Plugin(args.root, args.toolkit or toolkit_dir())
    if args.mark:
        n = 0
        for rel, (raw, _) in plugin.files.items():
            if not MARKER_RE.search(raw) and plugin.findings(rel):
                path = plugin.root / "plugin" / rel
                path.write_bytes((MARKER + ("\r\n" if "\r\n" in raw[:4000] else "\n")).encode() + path.read_bytes())
                n += 1
        print(f"marked {n} files")
        return 0
    if args.report:
        per_plugin, per_file = Counter(), {}
        for rel in plugin.files:
            found = plugin.findings(rel)
            if found:
                per_file[rel] = found
                per_plugin[rel.split("/")[0]] += len(found)
        for rel, found in sorted(per_file.items(), key=lambda kv: -len(kv[1])):
            print(f"{len(found):5d}  {rel}")
        print("findings per plugin:", dict(per_plugin), "files:", len(per_file), "total:", sum(per_plugin.values()))
        return 0
    bad = plugin.check()
    for rel, line, rule, text in bad:
        print(f"plugin/{rel}:{line}: rule {rule}: {text}")
    if bad:
        print(f"{len(bad)} engine-use findings (docs/research/loader-1.4.0: declare the entry in the part's Uses[], port rva:: to sig::)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())

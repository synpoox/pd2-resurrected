"""Generates plugin/common/loader140_cache.inc: the paired build cache of D2R's loader 1.4.0 image (#2680).

Under a build_guard::Policy, sigscan::Resolve ignores cache rows without expected bytes and caches whose coreStamp is 0, so
the toolkit's own 1.4.0 cache is inert for configured consumers. This writes one row per shared entry for the pair
(game 0x69a774a9, D2RCore 0x6b0f6e5b), with 24 expected bytes taken from the clean 1.4.0 dump, so every entry resolves from
the cache (no scan, no plugin-order scan misses). A row exists only when the entry's signature, scanned on the clean 1.4.0
dump, finds the same RVA as the 93847 cache (the compile is the same: RSDS 677feeec, age 1), or, for a cache-only entry, when
the bytes at that RVA are equal in the clean 1.3.1 and 1.4.0 dumps. A data address keeps only the bytes that are non-zero and equal in all four dumps (static tables; heap pointers and
counters differ between runs). Bytes any plugin or companion patched (the union of the 131-noplug/131-pd2r and 140-noplug/140-pd2r
dump diffs) are masked `??`; a row needs 4 fixed bytes left. Entries without a row (the loader's own moved thunks) scan.

  py -3 tools/loader140_cache.py --dumps <folder with 131-noplug-menu 131-pd2r-menu 140-noplug-menu 140-pd2r-menu> --protected <loader140_evidence.inc> [--check]
Dumps: docs/research/loader-1.4.0/scripts/memdump.py (image.bin = the image by RVA, meta.json = sections).
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "plugin" / "common" / "loader140_cache.inc"
WINDOW, MIN_FIXED = 24, 4
EXEC = 0x20000000


def protected_spans(path):
    """The loader-owned byte ranges [lo, hi) of the verified gate captures (`Protected[]` of loader140_evidence.inc)."""
    text = Path(path).read_text(encoding="utf-8")
    block = text[text.index("Protected[]"):text.index("};")]
    return [(int(a, 16), int(b, 16)) for a, b in re.findall(r"\{(0x[0-9a-fA-F]+),\s*(0x[0-9a-fA-F]+)\}", block)]


def toolkit_dir():
    sys.path.insert(0, str(ROOT / "tools"))
    import pd2_table
    return pd2_table.toolkit(ROOT)


def load(dump):
    meta = json.loads((Path(dump) / "meta.json").read_text(encoding="utf-8"))
    image = np.fromfile(Path(dump) / "image.bin", dtype=np.uint8)
    return meta, image


def parse_pattern(pattern):
    toks = pattern.split()
    return [None if t == "??" else int(t, 16) for t in toks]


def find(image, spans, pattern, histogram):
    """RVAs of every match of `pattern` in the executable spans (up to 3)."""
    toks = parse_pattern(pattern)
    fixed = [i for i, t in enumerate(toks) if t is not None]
    anchor = min(fixed, key=lambda i: histogram[toks[i]])
    hits = []
    for lo, hi in spans:
        seg = image[lo:hi]
        cand = np.flatnonzero(seg == toks[anchor]) - anchor
        cand = cand[(cand >= 0) & (cand + len(toks) <= len(seg))]
        for i in sorted(fixed, key=lambda i: histogram[toks[i]]):
            if i == anchor or not len(cand):
                continue
            cand = cand[seg[cand + i] == toks[i]]
        hits.extend(int(lo + c) for c in cand)
        if len(hits) > 2:
            break
    return hits


def target(kind, at, nxt, image, match):
    if kind == "Code":
        return match + at
    field = int(np.frombuffer(image[match + at:match + at + 4].tobytes(), dtype="<u4")[0])
    if kind == "Rip":
        signed = field - (1 << 32) if field >= 1 << 31 else field
        return match + nxt + signed
    return field + nxt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dumps", required=True)
    ap.add_argument("--protected", required=True, help="loader140_evidence.inc with the Protected[] spans")
    ap.add_argument("--check", action="store_true", help="fail when the file on disk differs from the generated one")
    args = ap.parse_args()
    src = Path(toolkit_dir()) / "shared" / "plugin-common" / "src" / "sig"
    entries = re.findall(r'^D2R_SIG\((\w+), (\w+), (\w+), (-?\d+), (-?\d+), "([^"]*)"\)', (src / "shared.inc").read_text(encoding="utf-8"), re.M)
    old = {n: int(v, 16) for n, v in re.findall(r"^D2R_CACHE\((\w+), [^,]+, (0x[0-9a-fA-F]+)\)", (src / "cache_6ab3782c.inc").read_text(encoding="utf-8"), re.M)}
    dumps = Path(args.dumps)
    meta140, c140 = load(dumps / "140-noplug-menu")
    _, p140 = load(dumps / "140-pd2r-menu")
    _, c131 = load(dumps / "131-noplug-menu")
    _, p131 = load(dumps / "131-pd2r-menu")
    sections = meta140["sections"]
    spans = [(s["rva"], s["rva"] + s["vsize"]) for s in sections if s["chars"] & EXEC]
    histogram = np.zeros(256, dtype=np.int64)
    for lo, hi in spans:
        histogram += np.bincount(c140[lo:hi], minlength=256)

    def executable(rva):
        return any(lo <= rva < hi for lo, hi in spans)

    spans_protected = protected_spans(args.protected)
    rows, skipped, never_hook = [], {"moved": [], "patched": []}, []
    for name, area, kind, at, nxt, pattern in entries:
        if name not in old:
            continue
        rva = old[name]
        if pattern:
            found = [target(kind, int(at), int(nxt), c140, m) for m in find(c140, spans, pattern, histogram)]
            if found != [rva]:
                skipped["moved"].append(name)
                continue
        elif c131[rva:rva + WINDOW].tobytes() != c140[rva:rva + WINDOW].tobytes():
            skipped["moved"].append(name)
            continue
        if rva + WINDOW > min(len(c131), len(c140), len(p131), len(p140)):
            skipped["moved"].append(name)
            continue
        clean = c140[rva:rva + WINDOW]
        same = (c131[rva:rva + WINDOW] == p131[rva:rva + WINDOW]) & (clean == p140[rva:rva + WINDOW])
        if not executable(rva):  # data: only bytes equal in all four runs and non-zero (heap pointers and counters differ)
            same &= (c131[rva:rva + WINDOW] == clean) & (clean != 0)
        if int(same.sum()) < MIN_FIXED:
            skipped["patched"].append(name)
            continue
        touched = [lo <= rva + i < hi for i in range(WINDOW) for lo, hi in spans_protected]
        owned = [any(touched[i * len(spans_protected):(i + 1) * len(spans_protected)]) for i in range(WINDOW)]
        if any(owned):  # the loader owns some of these bytes: mask them, and nobody may hook or patch the entry
            never_hook.append(name)
            same &= ~np.array(owned)
            if int(same.sum()) < MIN_FIXED:
                skipped["patched"].append(name)
                continue
        text = " ".join(f"{b:02x}" if keep else "??" for b, keep in zip(clean.tolist(), same.tolist()))
        rows.append((name, rva, text))
    out = ["// Generated by tools/loader140_cache.py from the clean D2R 1.4.0 dump (image 0x69a774a9, D2RCore 0x6b0f6e5b); do not edit.",
           f"// {len(rows)} rows ({len(never_hook)} entries touch loader-owned bytes, masked here). Not listed (they resolve by scan or stay off): {len(skipped['moved'])} moved or loader-owned, "
           f"{len(skipped['patched'])} without {MIN_FIXED} stable bytes.",
           "// never-hook: " + " ".join(never_hook),
           "// R(name, rva, expected bytes at that rva; ?? = bytes a plugin or the loader's companions patch)"]
    out += [f'R({n}, 0x{r:x}, "{t}")' for n, r, t in rows]
    text = "\n".join(out) + "\n"
    print(f"{len(rows)} rows of {len(entries)} entries; moved/loader-owned {skipped['moved']}; "
          f"unstable {skipped['patched']}")
    if args.check:
        return 0 if OUT.read_text(encoding="utf-8") == text else 1
    OUT.write_text(text, encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

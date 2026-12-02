"""Diff the executable sections of two memdump.py dumps and list the differing ranges (lane R).
  py -3 memdiff.py <dumpA> <dumpB> --out ranges.tsv [--gap 8]
A range is classed per side: jmp>MODULE (E9 / FF25 / mov rax,imm64 leaving the main module), reloc (same RVA under both
bases), else code. Self-check: py -3 memdiff.py --selftest
"""
import argparse, json, os, struct, sys


def load(d):
    meta = json.load(open(os.path.join(d, "meta.json")))
    return meta, open(os.path.join(d, "image.bin"), "rb").read()


def ranges(a, b, lo, hi, gap):
    out, start, last = [], None, None
    # compare in 64 KiB blocks first: almost all of them are equal
    for blk in range(lo, hi, 0x10000):
        end = min(blk + 0x10000, hi)
        if a[blk:end] == b[blk:end]:
            continue
        for i in range(blk, end):
            if a[i] != b[i]:
                if start is not None and i - last > gap:
                    out.append((start, last + 1))
                    start = None
                if start is None:
                    start = i
                last = i
    if start is not None:
        out.append((start, last + 1))
    return out


def module_of(meta, addr):
    for m in meta["modules"]:
        if m["base"] <= addr < m["base"] + m["size"]:
            return m["name"]
    return "outside-modules"


def classify(meta, img, s, e):
    base, main = meta["base"], meta["modules"][0]
    inside = lambda t: main["base"] <= t < main["base"] + main["size"]
    for o in range(max(s - 6, 0), s + 1):  # a patch may share its first bytes with the original code
        op = img[o]
        if op in (0xE9, 0xE8) and o + 5 <= len(img):
            t = base + o + 5 + struct.unpack_from("<i", img, o + 1)[0]
            if not inside(t):
                return ("jmp>" if op == 0xE9 else "call>") + module_of(meta, t)
        if img[o:o + 2] == b"\xff\x25" and o + 6 <= len(img):
            p = o + 6 + struct.unpack_from("<i", img, o + 2)[0]
            if 0 <= p <= len(img) - 8:
                t = struct.unpack_from("<Q", img, p)[0]
                if not inside(t):
                    return "jmp>" + module_of(meta, t)
        if img[o:o + 2] in (b"\x48\xb8", b"\x49\xbb", b"\x49\xba") and o + 10 <= len(img):
            t = struct.unpack_from("<Q", img, o + 2)[0]
            if t > 0x10000 and not inside(t) and module_of(meta, t) != "outside-modules":
                return "abs>" + module_of(meta, t)
    return "code"


def is_reloc(ma, a, mb, b, s, e):
    if e - s > 8:
        return False
    for o in range(max(e - 8, 0), s + 1):
        qa, qb = struct.unpack_from("<Q", a, o)[0], struct.unpack_from("<Q", b, o)[0]
        if qa - ma["base"] == qb - mb["base"] and 0 <= qa - ma["base"] < ma["size_of_image"]:
            return True
    return False


def diff(da, db, gap=8):
    ma, a = load(da)
    mb, b = load(db)
    rows = []
    for s in ma["sections"]:
        if not s["chars"] & 0x20000000:  # IMAGE_SCN_MEM_EXECUTE
            continue
        lo, hi = s["rva"], min(s["rva"] + s["vsize"], len(a), len(b))
        for (x, y) in ranges(a, b, lo, hi, gap):
            if ma["base"] != mb["base"] and is_reloc(ma, a, mb, b, x, y):
                ca = cb = "reloc"
            else:
                ca, cb = classify(ma, a, x, y), classify(mb, b, x, y)
            rows.append((s["name"], x, y - x, ca, cb, a[x:min(y, x + 16)].hex(), b[x:min(y, x + 16)].hex()))
    return ma, mb, rows


def selftest():
    a = bytearray(0x20000)
    b = bytearray(a)
    b[0x10010:0x10015] = b"\xe9\x00\x00\x00\x10"
    b[0x10100] = 1
    b[0x10105] = 1
    b[0x10200] = 1
    r = ranges(bytes(a), bytes(b), 0x10000, 0x20000, 8)
    assert r == [(0x10010, 0x10015), (0x10100, 0x10106), (0x10200, 0x10201)], r
    print("selftest ok")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser()
    ap.add_argument("a"); ap.add_argument("b"); ap.add_argument("--out", required=True); ap.add_argument("--gap", type=int, default=8)
    args = ap.parse_args()
    ma, mb, rows = diff(args.a, args.b, args.gap)
    with open(args.out, "w") as f:
        f.write(f"# A={args.a} stamp {ma['timestamp']} base 0x{ma['base']:x}; B={args.b} stamp {mb['timestamp']} base 0x{mb['base']:x}\n")
        f.write("section\trva\tlen\tclassA\tclassB\tbytesA\tbytesB\n")
        for r in rows:
            f.write(f"{r[0]}\t0x{r[1]:08x}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}\t{r[6]}\n")
    real = [r for r in rows if r[3] != "reloc"]
    print(f"stamps {ma['timestamp']} / {mb['timestamp']}; {len(rows)} ranges, {len(real)} non-reloc, {sum(r[2] for r in real)} bytes")
    from collections import Counter
    print("classA:", dict(Counter(r[3] for r in real)))
    print("classB:", dict(Counter(r[4] for r in real)))
    for r in sorted(real, key=lambda r: -r[2])[:10]:
        print(f"  0x{r[1]:08x} len {r[2]} {r[3]} | {r[4]}")


if __name__ == "__main__":
    main()

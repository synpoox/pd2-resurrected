"""Summarize a memdiff ranges.tsv; optionally test RVAs against it.
  py -3 rangestat.py <ranges.tsv> [--rvas name=0x123 ...] [--csv b2-core-rules-rvas.csv] [--pad 16]
A site "hits" when [rva, rva+pad) overlaps a differing range (a hook needs its first bytes unchanged)."""
import bisect, collections, csv, sys


def load(p):
    rows = csv.DictReader((l for l in open(p, encoding="utf-8") if not l.startswith("#")), delimiter="\t")
    return sorted((int(r["rva"], 16), int(r["len"]), r["classA"], r["classB"]) for r in rows)


def hit(rs, starts, rva, pad):
    i = bisect.bisect_right(starts, rva + pad - 1) - 1
    while i >= 0 and rs[i][0] + rs[i][1] > rva - 4096:  # shortcut: ranges are far shorter than 4 KiB except whole rewritten functions, checked below
        if rs[i][0] < rva + pad and rs[i][0] + rs[i][1] > rva:
            return rs[i]
        i -= 1
    j = bisect.bisect_right(starts, rva) - 1
    if j >= 0 and rs[j][0] + rs[j][1] > rva:
        return rs[j]
    return None


def main():
    a = sys.argv[1:]
    rs = load(a[0]); starts = [r[0] for r in rs]
    pad = int(a[a.index("--pad") + 1]) if "--pad" in a else 16
    bucket = lambda n: "1-8" if n <= 8 else "9-64" if n <= 64 else "65-1024" if n <= 1024 else ">1024"
    cnt, byt, reg = collections.Counter(), collections.Counter(), collections.Counter()
    for r, n, _, _ in rs:
        cnt[bucket(n)] += 1; byt[bucket(n)] += n; reg[r >> 16] += n
    print(f"{len(rs)} ranges, {sum(r[1] for r in rs)} bytes;", {k: (cnt[k], byt[k]) for k in ("1-8", "9-64", "65-1024", ">1024")})
    print("top 64K regions:", [(hex(k << 16), v) for k, v in reg.most_common(12)])
    sites = []
    if "--rvas" in a:
        for t in a[a.index("--rvas") + 1:]:
            if t.startswith("--"):
                break
            n, v = t.split("="); sites.append((n, int(v, 16)))
    if "--csv" in a:
        for r in csv.DictReader(open(a[a.index("--csv") + 1], encoding="utf-8")):
            if r["kind"] == "address":
                sites.append((r["name"], int(r["value"], 16)))
    hits = 0
    for n, v in sites:
        h = hit(rs, starts, v, pad)
        if h:
            hits += 1
            print(f"  HIT {n} {v:#x}: range {h[0]:#x} len {h[1]} {h[2]} | {h[3]}")
    if sites:
        print(f"{hits} of {len(sites)} sites overlap a differing range (pad {pad})")


if __name__ == "__main__":
    rs = [(0x100, 4, "code", "code"), (0x2000, 5000, "code", "code")]
    st = [r[0] for r in rs]
    assert hit(rs, st, 0xF8, 16) and not hit(rs, st, 0xE0, 16) and hit(rs, st, 0x3000, 16) and not hit(rs, st, 0x3400, 16)
    main()

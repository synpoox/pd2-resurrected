# usage: owned_diff.py <owned_131.tsv> <owned_140.tsv> [dump_131.exe dump_140.exe]
# Joins two loader_owned.py tables by site RVA; with both dumps also counts differing 16-byte rows of game .text.
import sys, csv, pefile
def load(p):
    return {r['site_rva']: r for r in csv.DictReader(open(p, encoding='utf-8'), delimiter='\t')}
a, b = load(sys.argv[1]), load(sys.argv[2])
for tag, x, y in (('only-131', a, b), ('only-140', b, a)):
    for k in sorted(set(x) - set(y), key=lambda v: int(v, 16)):
        print(tag, k, x[k]['kind'], x[k]['containing_func'], x[k]['core_export'], sep='\t')
for k in sorted(set(a) & set(b), key=lambda v: int(v, 16)):
    if (a[k]['kind'], a[k]['core_export']) != (b[k]['kind'], b[k]['core_export']):
        print('changed', k, a[k]['kind'], a[k]['core_export'], b[k]['kind'], b[k]['core_export'], sep='\t')
if len(sys.argv) > 4:
    t = next(s for s in pefile.PE(sys.argv[3], fast_load=True).sections if s.Name.rstrip(b'\0') == b'.text')
    lo, n = t.VirtualAddress, t.Misc_VirtualSize  # memory-layout dump: file offset == RVA
    x, y = (open(p, 'rb').read()[lo:lo + n] for p in sys.argv[3:5])
    rows = [i for i in range(0, n, 16) if x[i:i + 16] != y[i:i + 16]]
    print(f'# .text rows differing: {len(rows)} of {n // 16}; first: {[hex(lo + i) for i in rows[:20]]}', file=sys.stderr)

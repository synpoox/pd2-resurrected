"""Which game-image sites does D2RCore own? Read-only analysis of a memory-layout dump (tools/dump_image.py).

usage: py -3 loader_owned.py <dump.exe> <D2RCore.dll of the same loader version> <out.tsv>

D2RCore.dll loads at its preferred base (checked below by voting). Every 8-byte value in the dump that points
into D2RCore is a reference; it is classified as
  entry-jmp  : `jmp [rip+slot]` (FF 25) in game code, slot -> D2RCore   (function replaced / detoured at that RVA)
  call-slot  : `call [rip+slot]` (FF 15) in game code, slot -> D2RCore  (call site redirected)
  imm64      : the pointer sits inside game code (mov reg, imm64 ...)
  data-slot  : pointer in a data section with no FF 25 / FF 15 user found (function-table entry, callback, vtable)
and resolved to the nearest D2RCore export name. Nothing is written to the game or the process."""
import pefile,struct,sys,re,bisect,collections
dump,core,out=sys.argv[1:4]
pe=pefile.PE(dump,fast_load=True); d=open(dump,'rb').read(); base=pe.OPTIONAL_HEADER.ImageBase; size=len(d)
cpe=pefile.PE(core,fast_load=True); cpe.parse_data_directories(directories=[0])
cbase=cpe.OPTIONAL_HEADER.ImageBase; csize=cpe.OPTIONAL_HEADER.SizeOfImage
ex=sorted((sy.address,(sy.name or b'#%d'%sy.ordinal).decode()) for sy in cpe.DIRECTORY_ENTRY_EXPORT.symbols if not sy.forwarder)
exr=[a for a,_ in ex]
csec=lambda r: next((s.Name.rstrip(b'\0').decode() for s in cpe.sections if s.VirtualAddress<=r<s.VirtualAddress+s.Misc_VirtualSize),'?')
pd=pe.OPTIONAL_HEADER.DATA_DIRECTORY[3]
funcs=sorted(struct.unpack_from('<II',d,pd.VirtualAddress+i) for i in range(0,pd.Size,12) if struct.unpack_from('<I',d,pd.VirtualAddress+i)[0])
fstarts=[f[0] for f in funcs]; entries=set(fstarts)
secs=[(s.Name.rstrip(b'\0').decode(),s.VirtualAddress,s.VirtualAddress+s.Misc_VirtualSize,bool(s.Characteristics&0x20000000)) for s in pe.sections]
def sec(r): return next(((n,x) for n,a,b,x in secs if a<=r<b),('?',False))
# 1. all qwords pointing into D2RCore
his=sorted({(cbase+k)>>24 for k in range(0,csize,1<<24)})
pat=b'|'.join(b'...'+re.escape(struct.pack('<Q',h<<24)[3:]) for h in his)
refs={}
for m in re.finditer(pat,d,re.S):
    v=struct.unpack_from('<Q',d,m.start())[0]
    if cbase<=v<cbase+csize: refs[m.start()]=v
# 2. FF 25 / FF 15 users of slots
users=collections.defaultdict(list)
for n,a,b,x in secs:
    if not x: continue
    for m in re.finditer(rb'\xff[\x15\x25]',d[a:b],re.S):
        o=a+m.start(); slot=o+6+struct.unpack_from('<i',d,o+2)[0]
        if slot in refs: users[slot].append((o,'entry-jmp' if d[o+1]==0x25 else 'call-slot'))
rows=[]
for o,v in sorted(refs.items()):
    r=v-cbase; i=bisect.bisect_right(exr,r)-1
    name=(ex[i][1]+('' if ex[i][0]==r else f"+{r-ex[i][0]:#x}")) if i>=0 and r-ex[i][0]<0x4000 else ''
    n,x=sec(o)
    if users.get(o):
        for site,kind in users[o]:
            j=bisect.bisect_right(fstarts,site)-1; fn=funcs[j][0] if j>=0 and site<funcs[j][1] else 0
            rows.append((site,kind,int(site in entries),fn,sec(site)[0],r,csec(r),name))
    else:
        j=bisect.bisect_right(fstarts,o)-1; fn=funcs[j][0] if x and j>=0 and o<funcs[j][1] else 0
        rows.append((o,'imm64' if x else 'data-slot',0,fn,n,r,csec(r),name))
# 3. thunks that live in loader-added sections: find the game-code jmp/call rel32 that reaches them
GAME=('.text',)
thunks={r[0]:r for r in rows if r[1] in('entry-jmp','call-slot') and r[4] not in GAME}
if thunks:
    for n,a,b,x in secs:
        if n not in GAME: continue
        for m in re.finditer(rb'[\xe8\xe9]',d[a:b]):
            o=a+m.start(); t=o+5+struct.unpack_from('<i',d,o+1)[0]
            if t in thunks:
                tr=thunks[t]; j=bisect.bisect_right(fstarts,o)-1; fn=funcs[j][0] if j>=0 and o<funcs[j][1] else 0
                rows.append((o,('entry-jmp' if d[o]==0xe9 else 'call-rel')+'>'+tr[4],int(o in entries),fn,n,tr[5],tr[6],tr[7]))
    rows=[r for r in rows if r[0] not in thunks]+[(t,'thunk-unreached',0,0,r[4],r[5],r[6],r[7]) for t,r in thunks.items() if not any(x[5]==r[5] and x[4] in GAME for x in rows)]
rows.sort()
with open(out,'w') as f:
    f.write("site_rva\tkind\tat_func_entry\tcontaining_func\tsection\tcore_rva\tcore_section\tcore_export\n")
    for site,kind,e,fn,n,r,cs,name in rows: f.write(f"{site:#x}\t{kind}\t{e}\t{fn:#x}\t{n}\t{r:#x}\t{cs}\t{name}\n")
c=collections.Counter((k,n) for _,k,_,_,n,_,_,_ in rows)
print(f"dump ts {pe.FILE_HEADER.TimeDateStamp:#x} base {base:#x}; D2RCore base {cbase:#x} size {csize:#x}; refs {len(refs)}; rows {len(rows)}")
for k,v in sorted(c.items()): print(f"  {k[0]:10} in {k[1]:8} {v}")
print("  entry-jmp at .pdata function entry:",sum(1 for r in rows if r[1]=='entry-jmp' and r[2]), " distinct exports named:",len({r[7] for r in rows if r[7] and '+' not in r[7]}))

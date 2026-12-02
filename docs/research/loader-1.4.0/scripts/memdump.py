"""Read-only dump of a running game's main-module code sections plus its module map (lane R, loader 1.4.0 audit).
OpenProcess(QUERY_INFORMATION | VM_READ) + ReadProcessMemory only: nothing is written to the process.
  py -3 memdump.py --pid N --out <folder>      -> <folder>/image.bin (memory layout, offset = RVA), meta.json
"""
import argparse, ctypes, json, os, struct
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
psapi = ctypes.WinDLL("psapi", use_last_error=True)
k32.OpenProcess.restype = wintypes.HANDLE
k32.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
psapi.EnumProcessModulesEx.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), wintypes.DWORD]
psapi.GetModuleFileNameExW.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.LPWSTR, wintypes.DWORD]


class MODULEINFO(ctypes.Structure):
    _fields_ = [("base", ctypes.c_void_p), ("size", wintypes.DWORD), ("entry", ctypes.c_void_p)]


psapi.GetModuleInformation.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(MODULEINFO), wintypes.DWORD]


def read(h, addr, size):
    out, bad, n = bytearray(size), 0, ctypes.c_size_t()
    for off in range(0, size, 0x1000):
        chunk = min(0x1000, size - off)
        b = ctypes.create_string_buffer(chunk)
        if k32.ReadProcessMemory(h, ctypes.c_void_p(addr + off), b, chunk, ctypes.byref(n)) and n.value == chunk:
            out[off:off + chunk] = b.raw
        else:
            bad += 1
    return bytes(out), bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pid", type=int, required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    h = k32.OpenProcess(0x0400 | 0x0010, False, a.pid)
    if not h:
        raise SystemExit(f"OpenProcess failed ({ctypes.get_last_error()}): the process refuses a read handle")
    mods = (ctypes.c_void_p * 1024)()
    need = wintypes.DWORD()
    if not psapi.EnumProcessModulesEx(h, mods, ctypes.sizeof(mods), ctypes.byref(need), 3):
        raise SystemExit(f"EnumProcessModulesEx failed ({ctypes.get_last_error()})")
    modlist = []
    for m in mods[: need.value // ctypes.sizeof(ctypes.c_void_p)]:
        name = ctypes.create_unicode_buffer(520)
        psapi.GetModuleFileNameExW(h, m, name, 520)
        mi = MODULEINFO()
        psapi.GetModuleInformation(h, m, ctypes.byref(mi), ctypes.sizeof(mi))
        modlist.append({"base": m, "size": mi.size, "name": os.path.basename(name.value)})
    base = modlist[0]["base"]
    head, _ = read(h, base, 0x1000)
    pe = struct.unpack_from("<I", head, 0x3C)[0]
    nsec, stamp = struct.unpack_from("<H", head, pe + 6)[0], struct.unpack_from("<I", head, pe + 8)[0]
    opt = pe + 24
    size_of_image = struct.unpack_from("<I", head, opt + 56)[0]
    sec = opt + struct.unpack_from("<H", head, pe + 20)[0]
    sections = []
    for i in range(nsec):
        o = sec + 40 * i
        vsize, va = struct.unpack_from("<II", head, o + 8)
        chars = struct.unpack_from("<I", head, o + 36)[0]
        sections.append({"name": head[o:o + 8].rstrip(b"\0").decode(errors="replace"), "rva": va, "vsize": vsize, "chars": chars})
    image, bad = read(h, base, size_of_image)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "image.bin"), "wb") as f:
        f.write(image)
    meta = {"pid": a.pid, "base": base, "size_of_image": size_of_image, "timestamp": f"0x{stamp:08x}", "unreadable_pages": bad,
            "sections": sections, "modules": modlist}
    with open(os.path.join(a.out, "meta.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"pid {a.pid} main module {modlist[0]['name']} base 0x{base:x} image 0x{size_of_image:x} stamp 0x{stamp:08x} "
          f"unreadable pages {bad}, {len(modlist)} modules")
    for s in sections:
        print(f"  {s['name']:8} rva 0x{s['rva']:08x} vsize 0x{s['vsize']:08x} chars 0x{s['chars']:08x}")
    k32.CloseHandle(h)


if __name__ == "__main__":
    main()

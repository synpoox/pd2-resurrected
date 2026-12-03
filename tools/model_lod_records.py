"""The loader's saved model records for the mod's models (#2732), so D2RLoader 1.4 skips its model-prep step.

    py -3 tools/model_lod_records.py MOD_DATA [OUT]

D2RLoader 1.4 prepares every mod model that has no record in <game>/d2rloader/data/model_lod_records.json, and that
step hangs once its textures pass about 3 GiB (the 2.5D maps' are far more). This writes the records the loader would
save for each <name>_lod<k>.model below MOD_DATA/hd, read from the mod's own hd/model_lod_desc.bin and the model files,
to MOD_DATA/RECORDS (or OUT). core-rules adds the missing ones to the game's file at load (lod_records.cpp).
pd2_25d_install.py runs it after laying or linking the 2.5D images.

A record: path, model_type and per LOD: lod, file_size, file_crc (crc32 of the file past its 104-byte header, the u32 the
Granny header keeps at offset 40), mesh_flipbook and the 32-byte mesh records, all from the bin entry keyed by the
FNV-1a 32 hash of the lower-case path. One model per line so the plugin can merge them without a JSON parser.
"""
import json
import os
import re
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pd2_25d_stage import LOD_DESC, lod_entries  # noqa: E402

RECORDS = "hd/pd2r_model_lod_records.json"   # below the mod's data folder
MODEL = re.compile(r"(.+)_lod([0-4])\.model", re.I)


def fnv1a(path: str) -> int:
    h = 0x811C9DC5
    for b in path.lower().encode():
        h = ((h ^ b) * 0x1000193) & 0xFFFFFFFF
    return h


def records(data: Path) -> list:
    """The records of every model below DATA/hd that the bin has an entry for, sorted by path."""
    entries = lod_entries((data / LOD_DESC).read_bytes())
    bases = set()
    for root, _dirs, files in os.walk(data / "hd", followlinks=True):   # the 2.5D image folders may be junctions
        for f in files:
            m = MODEL.fullmatch(f)
            if m:
                bases.add("data/" + Path(os.path.relpath(os.path.join(root, m.group(1)), data)).as_posix() + ".model")
    out = []
    for path in sorted(bases):
        e = entries.get(fnv1a(path))
        if e is None:
            continue   # not in the bin: the loader prepares it itself
        mask, (_bounds, count, mtype, lods) = e[0][24], e
        ks = [k for k in range(5) if mask >> (k + 1) & 1]
        if len(ks) != count:
            raise ValueError(f"{path}: LOD mask {mask:#x} does not match {count} LODs")
        recs = []
        for k, (flip, meshes) in zip(ks, lods):
            b = (data / (path[5:-6] + f"_lod{k}.model")).read_bytes()
            recs.append({"lod": k, "file_size": len(b), "file_crc": zlib.crc32(b[104:]), "mesh_flipbook": bool(flip),
                         "meshes": [m.hex() for m in meshes]})
        out.append({"path": path, "model_type": mtype, "lods": recs})
    return out


def text(recs: list) -> str:
    return '{"models": [\n' + ",\n".join(json.dumps(r, separators=(",", ":")) for r in recs) + "\n]}\n"


def write(data: Path, out: Path = None) -> int:
    """Write DATA's records to OUT (default DATA/RECORDS) unless it already holds them; -> the record count."""
    out = out or data / RECORDS
    if not (data / LOD_DESC).is_file():
        return 0   # no mod models table (a test tree): nothing to record
    recs = records(data)
    body = text(recs)
    if not out.is_file() or out.read_text(encoding="utf-8") != body:
        tmp = out.with_name(out.name + ".tmp")
        tmp.write_text(body, encoding="utf-8", newline="\n")
        os.replace(tmp, out)
    return len(recs)


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    n = write(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) == 3 else None)
    print(f"model records: {n}")

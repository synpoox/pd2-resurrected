"""Build the 2.5D maps' floor and wall images at install (#2418), from the player's D2R files and the PD2 tiles in git.

    py -3 tools/pd2_25d_install.py --game D2R_DIR [--data PROJECT] [--cache DIR]

Git keeps each 2.5D map's DS1, preset, biome and light files, the PD2 tile files and model_lod_desc.bin. The models and
textures they draw with (files/data/hd/env/model/mxl/ and texture/mxl/, gitignored) are built here, the way MXL2012-D2R
builds its maps (docs/maps-hd.md there): from the D2R install's own files, read through CascLib (read only), never
committed. It runs before modkit build in dev installs (tools/install.ps1 -Data) and in the release workflow, which
packs the images into the release 7z: players get them from the package and never run this or Real-ESRGAN. Per map of MAPS, in order: pd2_25d_stage.py builds the 1x
scene and exports its atlases, pd2_25d_upscale.py makes them 4x (pinned Real-ESRGAN, its own content cache),
pd2_25d_stage.py builds the 4x scene, pd2_25d_light.py gives it the level's classic light (with its key-light floor
check) and verifies the overlay. The DS1 is read, never edited.

Every output that git also holds must come out equal to git's copy (model_lod_desc.bin: every entry resolves the same),
so the images on the player's machine are the ones built from the tested scene; else nothing is copied and it fails.
The images land in files/data; files there that the build did not write go. A rebuild with the same inputs (these
tools, the pins, the D2R files, the map files and tables in git) reuses CACHE/out/<key> and only copies.

Tools come from the cache: MXL2012-D2R at MXL_REV (PD2R_MXL: a checkout instead) and Real-ESRGAN (PD2R_ESRGAN: its exe
instead), downloaded once. MXL2012-D2R (https://github.com/Nugwa628/mxl2012-d2r, MIT, see NOTICE.md) does the drawing.
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import pd2_25d_stage as S  # noqa: E402
import pd2_25d_upscale as U  # noqa: E402

MXL_REV = "71a840313da4530f2bc4bf92b6513706fcf2364d"
MXL_ZIP = "https://codeload.github.com/Nugwa628/mxl2012-d2r/zip/" + MXL_REV
ESRGAN_ZIP = ("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/"
              "realesrgan-ncnn-vulkan-20220424-windows.zip", 45474481)   # U.PINS checks the files inside
# PD2's own lamp columns (s14 MonStats/MonStats2/Objects, the rows MXL scenery_lights / object_lights keep): the merged
# files/data tables carry D2R's column names and some of D2R's lamp values, so the classic light reads these
LAMPS = TOOLS / "data" / "pd2_25d_lamps"
IMAGES = ("hd/env/model/mxl", "hd/env/texture/mxl")   # below files/data: built here, gitignored
STOCK_DT1 = ("Act2/Sewer/Walls.dt1", "Act2/Sewer/Chamb.dt1", "Act2/Sewer/Items.dt1", "Act2/Sewer/Radament.dt1",
             "Act2/Outdoors/Palm.dt1", "Act2/Outdoors/Oasis.dt1", "Act2/Outdoors/Prickly.dt1", "Act2/BigCliff/CliffMesa.dt1")
# PD2 lvltypes row 13 (Ruined Cistern), Dt1Mask 65159183: files 1-4, 15, 18, 22-26, in that order
CISTERN_DT1 = [*STOCK_DT1, "PD2assets/NEW_chamb.dt1", "Act2/BigCliff/CliffLeft.dt1", "PD2assets/oasisWalkable.dt1"]
MAPS = [dict(name=f"pd2r25d/ruinedcistern{v}.ds1", dt1=CISTERN_DT1, act=2, biome="act2_sewer", level=171, stock_level=47)
        for v in ("", "v2", "v3")]   # PD2 lvlprest 1128 File1-3; stock 47 (Sewer 1 A) is D2R's own level on act2_sewer
# PD2 lvltypes 15 (Basement), Dt1Mask 1027 here: files 1, 2 and 11 (PD2's file 3). Stock 50 (Harem): D2R's Palace
# Cellar levels 52-54 follow the day cycle, so the nearest act II indoor level with a fixed ambient (#2364)
ZHAR_DT1 = ["Act2/Palace/Cellar.dt1", "Act2/Palace/CellFlr.dt1", "PD2assets/SanctuaryYellow.dt1"]
MAPS.append(dict(name="pd2r25d/zharlibrary.ds1", dt1=ZHAR_DT1, act=2, biome="act2_palace_cells", level=197, stock_level=50))
D2R_FILES = ("data/hd/model_lod_desc.bin", "data/hd/env/biome/act2_sewer.json", "data/hd/env/vis/act2_sewer_day.json",
             "data/hd/env/vis/act2_sewer_night.json", "data/global/palette/act2/pal.dat",
             *(f"{S.DONOR}_lod{n}.model" for n in range(5)),
             "data/hd/env/biome/act2_palace_cells.json", "data/hd/env/vis/act2_palace_cells_day.json",
             "data/hd/env/vis/act2_palace_cells_night.json",
             *(f"data/global/tiles/{r}" for r in STOCK_DT1 + ("Act2/BigCliff/CliffLeft.dt1", *ZHAR_DT1[:2])))


class InstallError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_install: " + msg)


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fetch_zip(url: str, dest: Path, size: int = 0) -> Path:
    """Unpack url's zip into dest once (its single top folder stripped); dest/.done marks a complete unpack."""
    if (dest / ".done").exists():
        return dest
    print(f"downloading {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "pd2r-installer"})
    with urllib.request.urlopen(req, timeout=300) as r:
        blob = r.read()
    if size and len(blob) != size:
        raise InstallError(f"{url}: {len(blob)} bytes, expected {size}")
    shutil.rmtree(dest, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        tops = {n.split("/")[0] for n in z.namelist()}
        strip = len(tops) == 1
        for info in z.infolist():
            rel = info.filename.split("/", 1)[1] if strip else info.filename
            if not rel or info.is_dir():
                continue
            out = dest / rel
            if dest.resolve() not in out.resolve().parents:
                raise InstallError(f"{url}: {info.filename} leaves the folder")
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(info))
    (dest / ".done").write_text(url + "\n", encoding="utf-8")
    return dest


def d2r_extract(game: Path, toolkit: Path | None, dest: Path) -> dict:
    """The D2R files the build reads (every excel table, D2R_FILES) and filelist.txt (every CASC name, lower case, as
    pd2_25d_stage.py filelist writes it) -> {rel: sha256}."""
    if toolkit:
        sys.path.insert(0, str(toolkit))
    from modkit.casc import Storage   # the toolkit's CascLib reader (MODKIT_CASCLIB), as modkit install uses
    st = Storage(game)
    try:
        names = sorted({n.replace("\\", "/").lower() for n, _s, _ok in st.files("*")})
        want = [n.split(":", 1)[1] for n in names
                if n.startswith("data:data/global/excel/") and n.endswith(".txt")]
        want += [r.lower() for r in D2R_FILES if "data:" + r.lower() in names]   # check_inputs names what is missing
        got = {}
        for rel in sorted(set(want)):
            data = st.read("data:" + rel)
            # the exact case of D2R_FILES (MXL reads tiles by their lvltypes case); the excel tables are lower case
            case = next((r for r in D2R_FILES if r.lower() == rel), rel)
            (dest / case).parent.mkdir(parents=True, exist_ok=True)
            (dest / case).write_bytes(data)
            got[case] = sha_bytes(data)
    finally:
        st.close()
    text = "\n".join(names) + "\n"
    (dest / "filelist.txt").write_text(text, encoding="utf-8")
    got["filelist.txt"] = sha_bytes(text.encode("utf-8"))
    return got


def cache_key(d2r: dict, data: Path, mxl_rev: str, esrgan: str) -> str:
    repo = {}
    files = [*(data / "global/excel").glob("*.txt"), data / S.LOD_DESC, *(data / "global/tiles/pd2r25d").glob("*.ds1"),
             *(data / "global/tiles/PD2assets").glob("*.dt1"), *LAMPS.glob("*.txt")]
    for f in sorted(files):
        repo[f"{f.parent.name}/{f.name}"] = sha_bytes(f.read_bytes())
    code = {f.name: sha_bytes(f.read_bytes()) for f in sorted(TOOLS.glob("pd2_25d_*.py"))}
    blob = json.dumps({"d2r": d2r, "repo": repo, "code": code, "mxl": mxl_rev, "esrgan": esrgan, "maps": MAPS},
                      sort_keys=True)
    return sha_bytes(blob.encode("utf-8"))[:24]


def run(*cmd):
    r = subprocess.run([sys.executable, *map(str, cmd)], capture_output=True, text=True)
    if r.returncode:
        raise InstallError(f"{Path(str(cmd[0])).name} {cmd[1]} failed:\n" + (r.stdout + r.stderr)[-4000:])


def build(data: Path, d2r: Path, mxl: Path, esrgan: Path, esrgan_cache: Path, work: Path) -> Path:
    """Every map of MAPS through stage 1x, upscale, stage 4x, light, verify -> WORK/all/data, the maps laid in order."""
    lod = data / S.LOD_DESC
    merged = work / "all"
    for i, m in enumerate(MAPS):
        w = work / str(i)
        ds1 = data / "global/tiles" / m["name"]
        common = ["--mxl", mxl, "--ds1", ds1, "--palette", d2r / f"data/global/palette/act{m['act']}/pal.dat",
                  "--act", m["act"], "--biome", m["biome"], "--name", m["name"], "--excel", data / "global/excel",
                  "--d2r", d2r, "--lod-base", lod]
        for rel in m["dt1"]:
            src = data / "global/tiles" / rel if rel.startswith("PD2assets/") else d2r / "data/global/tiles" / rel
            common += ["--dt1", f"{rel.lower()}={src}"]
        stage = TOOLS / "pd2_25d_stage.py"
        run(stage, "build", *common, "--out", w / "1x", "--export", w / "export")
        run(TOOLS / "pd2_25d_upscale.py", "atlas", "--mxl", mxl, "--esrgan", esrgan, "--export", w / "export",
            "--cache", esrgan_cache, "--out", w / "4x")
        run(stage, "build", *common, "--albedo", w / "4x", "--out", w / "stage")
        light = TOOLS / "pd2_25d_light.py"
        run(light, "light", "--mxl", mxl, "--stage", w / "stage", "--ds1", ds1, "--levels", data / "global/excel/levels.txt",
            "--level", m["level"], "--stock-level", m["stock_level"], "--excel", LAMPS, "--d2r", d2r,
            "--out", w / "lit")
        run(light, "verify", "--mxl", mxl, "--d2r", d2r, w / "lit")
        shutil.copytree(w / "lit/data", merged / "data", dirs_exist_ok=True)
        lod = w / "lit/data" / S.LOD_DESC   # the next map merges onto this one's table
        print(f"built {m['name']}")
    return merged / "data"


def is_image(rel: str) -> bool:
    return any(rel.startswith(p + "/") for p in IMAGES)


def check_against_git(built: Path, data: Path, keep: Path) -> list:
    """Every built file outside IMAGES equals its copy in files/data (a differing one is kept in KEEP to compare);
    -> the image rels."""
    problems, images = [], []
    for f in sorted(p for p in built.rglob("*") if p.is_file()):
        rel = f.relative_to(built).as_posix()
        if is_image(rel):
            images.append(rel)
            continue
        mine = data / rel
        if not mine.exists():
            problems.append(f"{rel}: built, but not in files/data")
        elif rel == S.LOD_DESC:
            if S.lod_entries(f.read_bytes()) != S.lod_entries(mine.read_bytes()):
                problems.append(f"{rel}: its entries differ from files/data's")
        elif f.read_bytes() != mine.read_bytes():
            problems.append(f"{rel}: differs from files/data's")
            (keep / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, keep / rel)
    if problems:
        raise InstallError("the build does not match the tested maps in git (a D2R patch or a changed table?); the "
                           f"built copies are in {keep}:\n  " + "\n  ".join(problems[:40]))
    return images


def lay(out: Path, data: Path) -> tuple:
    """Copy CACHE/out/<key> into files/data's IMAGES; drop what the build did not write. -> (copied, kept, removed)."""
    want = {f.relative_to(out).as_posix() for f in out.rglob("*") if f.is_file() and f.name != ".done"}
    copied = kept = removed = 0
    for top in IMAGES:
        for f in sorted((data / top).rglob("*")) if (data / top).exists() else ():
            if f.is_file() and f.relative_to(data).as_posix() not in want:
                f.unlink()
                removed += 1
    for rel in sorted(want):
        src, dest = out / rel, data / rel
        if dest.exists() and dest.stat().st_size == src.stat().st_size and dest.read_bytes() == src.read_bytes():
            kept += 1
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        copied += 1
    return copied, kept, removed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, help="the D2R folder whose CASC is read (never written)")
    ap.add_argument("--data", default=str(ROOT), help="the project (its files/data gets the images)")
    ap.add_argument("--cache", default=os.environ.get("PD2R_25D_CACHE")
                    or str(Path(os.environ.get("LOCALAPPDATA", Path.home())) / "pd2r" / "25d"))
    ap.add_argument("--toolkit", help="the toolkit checkout with modkit (default: modkit importable)")
    a = ap.parse_args(argv)
    data, cache = Path(a.data).resolve() / "files" / "data", Path(a.cache)
    cache.mkdir(parents=True, exist_ok=True)
    mxl = Path(os.environ["PD2R_MXL"]) if os.environ.get("PD2R_MXL") else fetch_zip(MXL_ZIP, cache / f"mxl-{MXL_REV[:12]}")
    if os.environ.get("PD2R_ESRGAN"):
        esrgan = Path(os.environ["PD2R_ESRGAN"])
    else:
        esrgan = fetch_zip(ESRGAN_ZIP[0], cache / "realesrgan-v0.2.5.0", ESRGAN_ZIP[1]) / "realesrgan-ncnn-vulkan.exe"
    with tempfile.TemporaryDirectory(prefix="pd2_25d_install_") as tmp:
        d2r = Path(tmp) / "d2r"
        key = cache_key(d2r_extract(Path(a.game), Path(a.toolkit) if a.toolkit else None, d2r), data, MXL_REV,
                        json.dumps(U.PINS, sort_keys=True))
        out = cache / "out" / key
        if not (out / ".done").exists():
            built = build(data, d2r, mxl, esrgan, cache / "esrgan", Path(tmp) / "work")
            images = check_against_git(built, data, cache / "mismatch")
            shutil.rmtree(out, ignore_errors=True)
            for rel in images:
                (out / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(built / rel, out / rel)
            (out / ".done").write_text(key + "\n", encoding="utf-8")
            for old in (cache / "out").iterdir():   # keep only this build
                if old.name != key:
                    shutil.rmtree(old, ignore_errors=True)
        else:
            print(f"2.5D images cached ({key})")
    copied, kept, removed = lay(out, data)
    print(f"2.5D images: {copied} copied, {kept} unchanged, {removed} removed -> {data}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

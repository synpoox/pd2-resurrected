"""Link a mod install to 2.5D maps that are already built (#3054): no key, no hashing, never a build.

    py -3 tools/link_maps.py MOD_DATA

The maps load on every game build and table change (#2963), so an install only needs a finished tree in
<cache>/installed: the one MOD_DATA already points at, else the newest. Building maps is pd2_25d_install.py's job.
Not named pd2_25d_*: that would change every map cache key.
"""
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pd2_25d_install as I  # noqa: E402


def pick(installed: Path, mod_data: Path) -> Path | None:
    current = mod_data / I.IMAGES[0]
    if current.is_junction():
        tree = Path(os.path.realpath(current)).parents[len(Path(I.IMAGES[0]).parts) - 1]
        if (tree / I.MANIFEST).is_file():
            return tree
    done = [t for t in installed.iterdir() if (t / I.MANIFEST).is_file()] if installed.is_dir() else []
    return max(done, key=lambda t: (t / I.MANIFEST).stat().st_mtime, default=None)


def main(argv=None) -> int:
    mod_data = Path((argv or sys.argv[1:])[0])
    tree = pick(Path(I.default_cache()) / "installed", mod_data)
    if tree is None:
        print("no built 2.5D maps: run tools/pd2_25d_install.py once", file=sys.stderr)
        return 1
    print(f"2.5D maps: {tree} ({I.point(tree, mod_data)} links made)")
    print(f"model records: {I.R.write(mod_data)} -> {mod_data / I.R.RECORDS}")   # #2732
    return 0


if __name__ == "__main__":
    sys.exit(main())

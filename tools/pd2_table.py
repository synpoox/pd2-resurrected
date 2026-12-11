"""The toolkit's table reader (shared/classic_import ids) for the tools, and the one place that finds the toolkit, sets its
environment names and D2R's data root. A rule that only reads tables imports this, not pd2_port (the mod's data), so a
change to that data does not rebuild it (#808)."""
from __future__ import annotations

import functools
import hashlib
import importlib.util
import os
import sys
from pathlib import Path


HERE = Path(__file__).resolve().parent


@functools.cache
def toolkit(root: Path) -> Path:
    """The d2rAI-toolkit folder, from the toolkit's own finder (tools/toolkit_path.py: D2R_TOOLKIT, else a walk up from
    the start folder, which works from agent worktrees; a toolkit.version that differs from the toolkit's HEAD warns,
    and fails under D2R_TOOLKIT_STRICT=1). Starts at root, else at this file (a scratch root has no toolkit above
    it). ValueError when there is none. Loading the finder needs the toolkit's path first: D2R_TOOLKIT, PYTHONPATH, or the first
    d2rAI-toolkit up the tree gives that, and the finder decides."""
    given = os.environ.get("D2R_TOOLKIT")
    env = None
    if not given:
        for entry in os.environ.get("PYTHONPATH", "").split(os.pathsep):
            path = Path(entry).resolve()
            kit = path.parent if path.name == "tools" else path
            if entry and (kit / "modkit").is_dir() and (kit / "tools" / "toolkit_path.py").is_file():
                given = str(kit)
                env = {**os.environ, "D2R_TOOLKIT": given}
                break
    for start in (root, HERE):
        kit = Path(given) if given else next((p / "d2rAI-toolkit" for p in (start, *start.parents)
                                              if (p / "d2rAI-toolkit" / "tools" / "toolkit_path.py").is_file()), None)
        finder = kit and kit / "tools" / "toolkit_path.py"
        if not finder or not finder.is_file():
            if given:
                raise ValueError(f"D2R_TOOLKIT={given} has no tools/toolkit_path.py (a toolkit older than the pin?)")
            continue
        spec = importlib.util.spec_from_file_location("toolkit_path", finder)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        try:
            return mod.find_toolkit(start, env=env)
        except mod.ToolkitNotFound:
            continue
        except mod.PinMismatch as e:
            raise ValueError(str(e)) from None
    raise ValueError(f"d2rAI-toolkit not found from {root}: set D2R_TOOLKIT or put d2rAI-toolkit beside the project")


try:
    import shared.classic_import  # noqa: F401  (PYTHONPATH has the toolkit)
except ImportError:
    sys.path.insert(0, str(toolkit(HERE.parent)))
# static, so a rule's cache key follows the toolkit module it reads (cache.toolkit_sources)
from shared.classic_import import cache  # noqa: E402
from shared.classic_import.ids import KEY, IdError, Table, excel, ident, load, read_list, write  # noqa: E402,F401

# The toolkit's cache reads MODKIT_*; this project's PD2R_* names (agents' and the runner's settings) map onto them. The
# shared cache is opt-in, as in the toolkit: no machine folder is assumed (set PD2R_CACHE to share one, #2521).
for _new, _old in (("MODKIT_SHARED_CACHE", "PD2R_CACHE"), ("MODKIT_CI_SCOPE", "PD2R_CI_SCOPE"),
                   ("MODKIT_MERGE_SLOTS", "PD2R_MERGE_SLOTS"), ("MODKIT_CI_RESERVED", "PD2R_CI_RESERVED"),
                   ("MODKIT_CACHE_GB", "PD2R_CACHE_GB")):
    if _old in os.environ:
        os.environ.setdefault(_new, os.environ[_old])
# what a rule reads that is not its code: the extract and the tools folder's other files are not in a rule's key
cache.NOT_TRACED = ("pd2-data", "tools")

# the build the port targets, in modkit's cache (MODKIT_CACHE, as modkit reads it)
D2R_DATA = Path(os.environ.get("MODKIT_CACHE") or toolkit(HERE.parent) / "d2r-data") / "93847" / "data"


def pd2_extract(root: Path = HERE.parent, baseline: Path | None = None) -> Path:
    """The PD2 baseline extract the tools read (data/ and baseline.json; tools/pd2_extract.py writes it): PD2R_PD2_DATA
    when set, else root/pd2-data when it is a real folder (pd2_extract --out, as CI does), else the shared cache's
    extract for the baseline's stamp (default root/pd2-baseline.json), else root/pd2-data. Found, never linked: a
    recursive delete of a worktree follows a pd2-data junction and empties the shared extract, so a pd2-data link is a
    ValueError (#2858)."""
    from shared.classic_import import extract  # here: pd2_table's importers need no mpq reader
    if given := os.environ.get("PD2R_PD2_DATA"):
        return Path(given)
    own, shared = root / "pd2-data", cache.root()
    if cache.is_link(own):
        raise ValueError(f"{own} is a link (#2858): remove only the link (cmd /c rmdir {own}, never rm -r) or run "
                         "tools/pd2_extract.py, which unlinks it")
    if not shared or own.is_dir():
        return own
    stamp = extract.stamp((baseline or root / "pd2-baseline.json").read_bytes())
    return shared / "extract" / hashlib.sha256(stamp).hexdigest()[:16]


def pd2_excel(root: Path = HERE.parent) -> Path | None:
    """The extract's table folder. None (pd2-data tests skip) only where no PD2 data is set up: on CI, whose unit jobs
    extract nothing, or with neither PD2R_PD2_DATA, a cache root nor root/pd2-data. ValueError otherwise: an emptied,
    missing or misconfigured extract fails loudly instead of skipping (#2858)."""
    tables = pd2_extract(root) / "data" / "global" / "excel"
    if any(tables.glob("*.txt")):
        return tables
    if not os.environ.get("PD2R_PD2_DATA") and (
            os.environ.get("GITHUB_ACTIONS") or not (cache.root() or os.path.lexists(root / "pd2-data"))):
        return None
    raise ValueError(f"no PD2 tables in {tables}: run tools/pd2_extract.py (#2858)")

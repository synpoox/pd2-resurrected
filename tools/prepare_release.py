"""Seed the toolkit's packaging changelog without editing CHANGELOG.md in a PR (#2108)."""
from datetime import date
import json
from pathlib import Path
import re
import shutil
import tempfile
import tomllib


LEGACY_MIN_LAUNCHER = "0.1.9"   # schema 3, one 7z: the launcher before packs (#2427)
# fragments only true of a pack release: a --no-packs release leaves them for the first pack release
PACK_FRAGMENTS = {"2427-content-packs.md"}


def prepare(root: Path, packs: bool = True) -> Path:
    version = json.loads((root / "mod.json").read_text("utf-8"))["version"]
    config = (root / "release.toml").read_text("utf-8")
    if not packs:   # until the first pack release ships: schema 3, which every launcher since 0.1.9 installs
        # the whole [packs] table: the toolkit refuses groups without a fallback
        config, n = re.subn(r"^\[packs\]\n.*?(?=^\[|\Z)", "", config, flags=re.M | re.S)
        config, m = re.subn(r'^min_launcher_version = "[^"]*"', f'min_launcher_version = "{LEGACY_MIN_LAUNCHER}"',
                            config, flags=re.M)
        if (n, m) != (1, 1):
            raise ValueError("release.toml must have one [packs] table and one catalog.min_launcher_version")
    repos = tomllib.loads(config)["repos"]
    changelog = (root / repos["changelog"]).read_text("utf-8")
    heading = f"### {version} ({date.today().isoformat()})\n\n"
    if not re.search(rf"^### {re.escape(version)} \(", changelog, re.M):
        start = changelog.index("### ")
        changelog = changelog[:start] + heading + changelog[start:]
    output = root / "dist"
    output.mkdir(exist_ok=True)
    (output / "release-changelog.md").write_text(changelog, "utf-8", newline="\n")
    old = f'changelog = "{repos["changelog"]}"'
    if config.count(old) != 1:
        raise ValueError("release.toml must name one changelog")
    config = config.replace(old, 'changelog = "dist/release-changelog.md"')
    fragments = Path(tempfile.mkdtemp(prefix="release-fragments-", dir=output))
    for source in (root / repos["fragments"]).glob("*.md"):
        if not packs and source.name in PACK_FRAGMENTS:
            continue
        shutil.copy2(source, fragments / source.name)
    old = f'fragments = "{repos["fragments"]}"'
    if config.count(old) != 1:
        raise ValueError("release.toml must name one fragments folder")
    config = config.replace(old, f'fragments = "{fragments.relative_to(root).as_posix()}"')
    path = output / "release-stage.toml"
    path.write_text(config, "utf-8", newline="\n")
    return path


if __name__ == "__main__":
    import sys
    print(prepare(Path(__file__).resolve().parents[1], packs="--no-packs" not in sys.argv[1:]))

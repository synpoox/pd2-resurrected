"""Print true when every changed path on stdin is docs-only, so the table-diff gate can pass at once (#2551).

Docs-only: *.md anywhere, docs/**, changelog.d/**, but never docs/deviations.md (a gate input). Empty input prints
false: when unsure, the gate runs.
"""
import sys


def docs_only(paths):
    paths = [p.strip().replace("\\", "/") for p in paths if p.strip()]
    return bool(paths) and all(
        p.lower() != "docs/deviations.md" and (p.endswith(".md") or p.startswith(("docs/", "changelog.d/"))) for p in paths
    )


if __name__ == "__main__":
    print("true" if docs_only(sys.stdin.read().splitlines()) else "false")

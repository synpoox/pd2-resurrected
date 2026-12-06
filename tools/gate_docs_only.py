"""Print true when every changed path on stdin is docs-only, so the table-diff gate can pass at once (#2551).

Docs-only: *.md anywhere, docs/**, changelog.d/**, but never the deviation list docs/deviations/** (a gate input, #2870)
or its old path docs/deviations.md (a pointer for one release). Empty input prints false: when unsure, the gate runs.
"""
import sys


def gate_input(p):
    p = p.lower()
    return p == "docs/deviations.md" or p.startswith("docs/deviations/")


def docs_only(paths):
    paths = [p.strip().replace("\\", "/") for p in paths if p.strip()]
    return bool(paths) and all(
        not gate_input(p) and (p.endswith(".md") or p.startswith(("docs/", "changelog.d/"))) for p in paths
    )


if __name__ == "__main__":
    print("true" if docs_only(sys.stdin.read().splitlines()) else "false")

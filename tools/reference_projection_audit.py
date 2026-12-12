"""Check whether the combined ordered fixture projections serialize to an upstream table."""
from itertools import permutations
from pathlib import PurePosixPath

import reference_data as ref


def projections(name, record, banks):
    for kind in ("source", "stock"):
        if kind in record:
            header, _, columns, rows = record[kind]
            yield header, columns, rows
    for bank in banks.values():
        if name not in bank["tables"]:
            continue
        header, rows, _ = bank["tables"][name]
        if header:
            columns = [i for i, col in enumerate(header) if col]
            yield header, columns, [[row[i] for i in columns] for row in rows]
        if name == "wanderingmon":
            # Also catch the older ordered link representation if it returns.
            mh, mr, _ = bank["tables"]["monstats"]
            monster_id = next((i for i, col in enumerate(mh) if col.lower() == "id"), None)
            old_links = [entry for entry in bank["wandering_refs"] if isinstance(entry, list)]
            if monster_id is not None and old_links:
                ids = {ref.digest(row[monster_id].encode("latin-1")): row[monster_id] for row in mr}
                resolved = [[ids.get(exact, "")] for _, exact, _ in sorted(old_links)]
                yield ["class"], [0], resolved


def column_keys(header):
    """Use occurrence numbers so repeated column names stay distinct."""
    counts = {}
    for column in header:
        key = column.lower()
        occurrence = counts[key] = counts.get(key, 0) + 1
        yield key, occurrence


def serialize_hashes(header, rows):
    lines = ["\t".join(row) for row in (header, *rows)]
    for newline in ("\r\n", "\n"):
        try:
            body = newline.join(lines).encode("latin-1")
        except UnicodeEncodeError:
            return
        yield ref.digest(body)
        yield ref.digest(body + newline.encode("ascii"))


def candidate_hashes(projections, source_headers):
    layouts = {tuple(header) for header, _, _ in projections if header and header[0]}
    layouts.update(tuple(header) for header in source_headers)
    for header in layouts:
        positions = {key: i for i, key in enumerate(column_keys(header))}
        slices = []
        for layout, columns, rows in projections:
            keys = list(column_keys(layout))
            mapped = [(j, positions[keys[i]]) for j, i in enumerate(columns) if keys[i] in positions]
            if mapped and (mapped, rows) not in slices:
                slices.append((mapped, rows))
        # Consider each precedence and the common prefix when upstream versions differ in length.
        for length in range(1, len(slices) + 1):
            for parts in permutations(slices, length):
                count = min(len(rows) for _, rows in parts)
                combined = [[""] * len(header) for _ in range(count)]
                for mapped, rows in parts:
                    for target, row in zip(combined, rows):
                        for j, i in mapped:
                            target[i] = row[j]
                yield from serialize_hashes(header, combined)


def check(parity, stock, source_headers=None):
    """Test each named PD2 and D2R source hash against projections from either fixture and bank."""
    source_headers = source_headers or {}
    targets = {}
    for name, record in parity["tables"].items():
        targets.setdefault(name, {})[f"PD2/{name}"] = record["source_sha256"]
        if "stock_sha256" in record:
            targets[name][f"D2R/current/{name}"] = record["stock_sha256"]
    for path, digest in stock["files"].items():
        parts = PurePosixPath(path)
        if parts.parts[:2] == ("global", "excel") and parts.suffix == ".txt":
            bank = parts.parent.name if parts.parent.name != "excel" else "current"
            name = f"D2R/{bank}/{parts.stem}"
            if targets.setdefault(parts.stem, {}).setdefault(name, digest) != digest:
                raise ValueError(f"upstream projections disagree on the source hash of {name}")
    recovered = []
    for name, hashes in sorted(targets.items()):
        columns = list(projections(name, parity["tables"].get(name, {}), stock["banks"]))
        candidates = set(candidate_hashes(columns, source_headers.get(name, ())))
        recovered.extend(path for path, digest in hashes.items() if digest in candidates)
    if recovered:
        raise ValueError("combined upstream projections reproduce complete tables: " + ", ".join(recovered))
    return sum(len(hashes) for hashes in targets.values())

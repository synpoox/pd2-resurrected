# Repository structure assessment, refreshed 2026-12-05

Part of #2856. The independent structure assessment of 2026-12-02 (baseline `next` at `80ec2251`, after the
repository audit #2597), re-checked against `next` at `97b356d0` (after the loader 1.4.0 migration, #2673/#2675;
toolkit pin `62ef396b`). Research, not a rule: nothing here is approved, and no restructuring has started.

## The finding, refreshed

The original diagnosis still holds and has grown: the cost is **a handful of shared files every lane edits**, not
misplaced folders. In the 14 days to 2026-12-05 (451 commits):

| File | Commits | Size now (2026-12-02) |
|---|---|---|
| `docs/features/core-rules.md` | 104 | 247 KB (245) |
| `docs/deviations.md` | 93 | 284 KB (267) |
| `docs/pd2/patch-table-audit.md` | 90 | 281 KB (281) |
| `plugin/CMakeLists.txt` | 75 | 464 lines (377) |
| `plugin/core-rules/item_rules.cpp` | 37 | 183 lines, the next shared installer list |

What changed since 2026-12-02:

- **Drift is fast.** The layout ratchet prototype finds 37 new violations in three days: 19 new sources in plugin target
  roots, 12 new one-DLL headers in `plugin/common`, 2 unindexed docs. Without a check, cleanup will not hold.
- **Implemented:** `skill_functions.cpp` is no longer a hotspot (#2060, #2177); the `AGENTS.md` note about its size is now the only leftover.
- **Unblocked:** no PR is open, so the CMake window exists now; the next/main cutover closed (#2449, #2450), so the
  release-notes duplication (five files) can go.
- **New enabler:** plugin DLLs are byte-reproducible (#2537 via #2746). Behaviour-neutral refactors can now prove
  neutrality by hash instead of logs.
- **Superseded:** the rule "`plugin/common` = shared by two or more DLLs" (27 of 41 headers break it). The refresh
  proposes redefining the folder instead of moving 27 headers.
- **Re-proved:** the globbed `plugin/CMakeLists.txt` (464 to 158 lines) builds all four DLLs and passes all 43 CTests at `97b356d0`.

## Top recommendations

Ranked by what they save agents and maintainers (context per lane, rebase conflicts, time to find a file):

1. **W3, layout ratchet** in the existing `unit` job, plus a `tools/README.md` index. Stops drift before any cleanup. Docs and one test.
2. **W1, stale agent rules**: `AGENTS.md` size note and cutover wording, toolkit path in Orchestrator lanes, `docs/README.md`
   index (ADR 0008, 9 missing docs), 15 dangling paths. Docs only.
3. **W2, CMake by folder**: sort the lists (one game check), then globs and one check loop (DLLs byte-identical to the
   sorted build). A new source or check stops touching the busiest plugin file.
4. **W4, split the two plugin ledgers** (`core-rules.md`, `patch-table-audit.md`) into section files by a committed script.
5. **W11 (new), item rules self-register** through the existing `PD2R_RULE` registry, as skills already do.
6. **W5, split `deviations.md`** after a small toolkit change (folder input); **W6** one release-notes tree.
7. Later, one at a time: **W9** (`skill/common.h`), **W8** (one registrar per DLL). **W7** declined.

## Owner decisions

Twelve open decisions, each with a recommendation, trade-offs and the sequence, are in
[owner-decisions.md](owner-decisions.md). The first three unblock most of the value: D1 (principle and order),
D2 (W2 now, while no PR is open) and D4 (ratchet thresholds).

## Not verified

- No game check of the prototype DLLs.
- W2b's byte identity. A direct glob build differs from today's list build in the three multi-source DLLs (link
  order), as predicted; the reordered-list build (W2a) that W2b must match was not built
  ([checks/proto-build-result.txt](checks/proto-build-result.txt)).
- The toolkit folder reader (W5), the item-rule registration (W11) and the registrar (W8) are designs, not prototypes.
- The 60 KB and 2,000-byte caps are proposals; the dangling-path rule still counts 13 scan-noise hits.
- Only the CMake-reading Python tests matter for W2; the rest of the Python suite was not run against the prototype.

## Files

| File | Content |
|---|---|
| [findings.md](findings.md) | F1 to F13 with refreshed status and evidence; new findings N1 to N6 |
| [plan.md](plan.md) | conventions, package status and priority, enforcement, proofs, conflict rules |
| [owner-decisions.md](owner-decisions.md) | D1 to D12 with recommendation, trade-offs and implementation sequence |
| [migration-map.tsv](migration-map.tsv) | old-to-new paths with current referrer counts and status |
| [checks/](checks/) | the scan scripts, the ratchet prototype and its baseline at `97b356d0`, the CMake prototype and its build result |

Reproduce from the repository root (read-only; tracked files only; seconds each):
`py -3 docs/research/architecture/assessment-2026-12/checks/check_layout.py` (ratchet against its baseline; `--write` rebuilds it),
`struct_checks.py` (links, index, stale paths, duplicates), `plugin_checks.py` (`plugin/common` users, repeated names),
`migration_map.py` (prints the map's TSV), `toolrefs.py` and `testcls.py` (which tools are named by tests).
The CMake prototype: export `plugin/`, `toolkit.version` and `tools/check_plugin_repro.py` into a scratch folder, replace
`plugin/CMakeLists.txt` with [checks/CMakeLists.proto.txt](checks/CMakeLists.proto.txt), set `D2R_TOOLKIT` to a
toolkit checkout at the pin, and run `plugin/build.ps1 -Tests`. `proto_cmake.py` regenerates a draft, but it drops
the cross-target `core-events/arena_spots.cpp` line and the per-check extras, which the committed prototype has.

# Refreshed plan: conventions, packages, proofs

One principle, unchanged from 2026-12-02: **a new feature is a new file, and edits nothing shared.** Folders move only
where that makes the principle true. Paths that D2R, D2RLoader or the toolkit read by name never move.

Packages are ranked by what they save agents and maintainers: context per lane, rebase conflicts, and time spent
finding the right file. Findings ids (F1 to F13, N1 to N6) are in [findings.md](findings.md).

## 1. Package status and new priority

| Rank | # | Package | Was | Status now | Benefit | Risk | Size |
|---|---|---|---|---|---|---|---|
| 1 | W3 | Layout ratchet test and `tools/README.md` index | rec., 2nd | Valid; promoted to first by N1 | H | L | S |
| 2 | W1 | Fix stale agent rules, dangling paths, docs index | rec., 1st | Valid, grown (F3, F9, N3) | M | L | S |
| 3 | W2 | `plugin/CMakeLists.txt` by folder globs and one check loop | rec. | Valid, worse; window open now | H | M | S |
| 4 | W4 | Split `core-rules.md` and `patch-table-audit.md` into section files | rec. | Valid | H | L | M |
| 5 | W11 | Item rules self-register through `PD2R_RULE` | — | New (N2) | M | M | M |
| 6 | W5 | Split `deviations.md`; the gate reads a folder | rec. | Valid; toolkit change still needed | H | M | M |
| 7 | W6 | One release-notes tree | owner's call | Valid; unblocked (#2449, #2450 closed) | L | L | S |
| 8 | W9 | Move one-skill sections out of `skill/common.h`; drop unused `arena_spots.h` includes | optional | Valid; cheaper to prove (N4) | M | L | M |
| 9 | W8 | One part registrar in all three DLLs | optional | Valid; W11 does the core-rules item half first | M | H | L |
| — | W7 | Move 23 one-folder `core-events` files | owner's call | Superseded by the W3 root rule; recommend decline | L | M | M |
| — | W10 | Toolkit extractions | rides along | Valid; each item rides with the package that needs it | M | M | L |

Superseded proposal: the 2026-12-02 convention "a header in `plugin/common` is included by two or more DLLs" (rule 7
below). 27 of 41 headers now break it, because a host check needs an engine-free header and `plugin/common` is on every
check's include path. Enforcing it would mean moving 27 headers and widening include paths. The refreshed
recommendation redefines the folder instead (owner decision D5).

## 2. Conventions

Rules 1 to 15 from 2026-12-02, with the refresh's changes marked.

### Shared lists

1. No hand-kept list of sources, checks or parts. CMake globs each target folder; checks register through one loop;
   parts and rules register themselves with a unique order number (`PD2R_RULE`, `PartReg`). *Refresh: item rules (N2) are the next list to remove.*
2. A Markdown ledger that many lanes append to is a folder: `<name>/README.md` as the index, one file per section. The
   old single-file path stays as a short pointer for one release.
3. No tracked Markdown file above 60 KB and no line above 2,000 bytes. Exempt: `CHANGELOG.md` and the gate-pattern table.

### Paths in text

4. A path written in a doc, comment or script exists in this repo, or names its repo on the same line.
5. A file that moves takes its references with it in the same PR.

### Plugin

6. New code goes in a feature folder under its target, `plugin/<target>/<feature>/`; the target root takes no new
   source once W2 makes folders free (today a new folder needs a CMake edit, which is why lanes add to the root).
7. *Refreshed, decision D5:* `plugin/common/` holds engine-free code a host check can include. Its first comment line
   names the DLL or DLLs that use it. Engine-dependent code stays in its target.
8. One registration mechanism per DLL, the same in all three; `plugin.cpp` names no feature (W8; W11 first).
9. Game-check commands compiled into a DLL keep the `test_` prefix and are listed in `docs/agents/game-check.md`.

### Tools and tests

10. `tools/` stays flat; the prefix is the family. `tools/README.md` lists each script in one line under its family.
11. Every `tools/*.py` is named by at least one test or carries a one-line reason in `tools/README.md`.
12. Test tiers keep their names: `tools/tests/test_<subject>.py`, `plugin/tests/<subject>_check.cpp`, `tests/game/<subject>_checks.py`.

### Docs

13. `docs/README.md` links every doc outside `adr/`, `research/` and `release-notes/`; a research folder gets one line.
14. Release notes are written once, to `release/notes/<version>.md`.
15. `AGENTS.md` holds rules that are true today and fits in about 600 words; detail lives in the linked file.

## 3. Enforcement: the ratchet (W3)

One test, `tools/tests/test_layout.py`, in the existing `unit` job. It records today's violations in a baseline and
fails only on a new one; a fixed one must be dropped from the baseline. No new required check.

| Rule | Check | Today at `97b356d0` |
|---|---|---|
| 3 | Markdown size and line cap | 6 files |
| 4 | dangling path | 30 hits: 17 real, 13 scan noise to remove from the rule first |
| 13 | doc missing from the index | 9 |
| 6 | source in a target root | 153 files frozen (enable after W2; until then it would only block lanes that have no folder) |
| 7 | `plugin/common` header without an owner line | depends on D5 |

Prototype: [checks/check_layout.py](checks/check_layout.py) with a fresh baseline
[checks/check_layout.baseline.json](checks/check_layout.baseline.json). Before it lands: drop plugin-relative
`tests/*_check.cpp` paths and placeholder words from rule 4, and add one negative case (a planted violation fails).

## 4. Package details

### W3. Ratchet and tools index

Done when: `test_layout.py` runs in `unit` with its baseline and one negative case; `tools/README.md` lists every script
(55 today) by family. Proof: green on an unchanged tree, red on the planted case. Docs plus one test: no game check.

### W1. Stale rules and paths

- `AGENTS.md`: drop "(360 KB)"; state the development branch is `next` (cutover done); one line that Orchestrator
  lanes set `D2R_TOOLKIT` (N3); move detail out until it is near 600 words.
- `docs/README.md`: ADR range 0001 to 0008; index the 9 missing docs; one line for `research/loader-1.4.0/`.
- Fix the 15 non-ADR real dangling paths, or name the repo on the line. Comment-only plugin edits ride with the next
  change to each file, unless a lane takes them as one comment-only PR.
- Move `docs/agents/next-main-cutover.md` (finished plan) and `docs/agents/contributor-qualification.md` (runbook) to
  `docs/process/`, references in the same PR (D7).

Proof: `git grep` of each old path is empty; the ratchet's counts fall and nothing new appears. Docs only.

### W2. CMake by folder (two PRs)

Prototype re-run at `97b356d0`, in scratch: 464 lines to 158; all four DLLs build from globs
([checks/proto-build-result.txt](checks/proto-build-result.txt)). The 2026-12-02 loop needed three more per-check
extras for checks added since (`image_gate_check`, `altar_page_check`, `player_store_check`); the prototype now carries
them as `PD2R_CHECK_EXTRA_<name>` lines plus one SQLite link line. The prototype is
[checks/CMakeLists.proto.txt](checks/CMakeLists.proto.txt).

1. **W2a, sort.** Reorder each hand list into exactly the order W2b's globs produce (CMake sorts each glob's result;
   the cross-target and toolkit sources stay first, glob groups follow in the prototype's `target_sources` order).
   Behaviour-neutral but changes link order, so DLL hashes change once.
   Proof: 42 checks pass, the `installs` report line and each DLL's parts status line match.
2. **W2b, glob.** Replace the sorted lists with globs and the check blocks with the loop. A glob links in the same
   sorted order, so the DLLs must be **byte-identical** to W2a's (N4). Update the three Python tests that read the
   CMake file (`test_core_events_parts.py` must accept the glob; `test_maps_cut.py` becomes vacuous for listed sources;
   `test_rule_registry.py` passes as is).

Static initialisers run in link order inside a DLL; `PD2R_RULE` sorts by order number, so the registry is unaffected.
W2a is where any order dependence would surface; its game check (one brief check, required for code changes) covers it.

### W4. Ledger splits

`docs/features/core-rules/` (8 section files; the two 70 KB sections split again by class) and `docs/pd2/patch-table/`
(6 section files; the two 90 to 112 KB sections split by H3 group). A committed script does the split so it can be
re-run on the merge day; old paths stay as pointers. Proof: row count and sorted-line comparison before and after.
No tool or test reads either file.

### W11. Item rules self-register (new)

`InstallItemRules` stops naming each rule; each file in `core-rules/item/` registers its installer with an order number
through the registry `core-rules/skill/` already uses. Install order is pinned by the numbers, equal to today's call order.
Proof: the `installs` report and every item rule's status words match before and after; one brief game check (equip an
item with an item-event rule, use a charm). The same move for `core-rules/missile/` if it has a central list.

### W5. Deviation list split

Toolkit first: `shared/classic_import/diff.py` `deviations()` and `tools/check_deviations.py` accept a folder and read
its section files in sorted order (the parser already works line by line). Then a pin bump, then the PD2R split into
`docs/deviations/` with the old path as pointer. `tools/pd2_diff.py`, `tools/gate_docs_only.py` (the docs-only
exception becomes the folder), `gate.yml`, `test_deviation_tables.py` and `test_gate_docs_only.py` follow.
Proof: the `table-diff` report for one commit is identical with file input and folder input.

### W6. One release-notes tree

`tools/prepare_release.py` stops writing `docs/release-notes/`; the five duplicates (0.2.7 to 0.3.2) go; older notes
stay as an archive. `test_prepare_release.py`, `docs/process/maintainer-release.md` and `docs/README.md` follow.

### W9. `skill/common.h`

Each one-skill section moves to its rule file or a group header; 43 or so skill files drop the unused `arena_spots.h`
include. Proof: DLLs byte-identical before and after (declarations move; object code must not change). No game check
is needed if the hashes match; one brief check otherwise.

### W8. One registrar

After W2 and W11: `core-ui` and the rest of `core-rules` register parts like `skill/` and `item/`; `core-events`
`parts.cpp` wrappers go. Needs the registrar in toolkit `shared/plugin-common` (or a PD2R-wide header, D8). Install
order, off-switch words and status lines compared from logs; one game check per DLL; `InstallMercGear` stays outside (#1627).

## 5. Conflict rules with active work

Open PRs: none at `97b356d0`. Ready-for-agent queue: 17 issues, most of them plugin multiplayer work (#2130 to #2137,
#2191), plus #2849, #2852, #2143.

| Shared file | Package | Rule |
|---|---|---|
| `plugin/CMakeLists.txt` | W2 | land W2a and W2b back to back while no plugin PR is open; a later PR takes `next`'s file whole when it rebases |
| `docs/features/core-rules.md`, `docs/pd2/patch-table-audit.md` | W4 | split by script on a declared day; an open PR re-adds its row to the section file |
| `docs/deviations.md` | W5 | never while a gate-affecting PR is in review; identical-report proof |
| `core-rules/item_rules.cpp`, `core-rules/item/` | W11 | not beside an open item-rule PR |
| `plugin/common/*`, `core-rules/*`, `core-ui/*` | W8, W9 | one at a time, never beside an open PR on the same DLL |
| `AGENTS.md`, `docs/README.md` | W1, W3 | small PRs, merged the day they open |
| `toolkit.version` | W5, W8, W10 | one bump per PR, never with a move |

Restructuring uses at most one lane while remediation is active. A relocation PR contains only the move and its
references; a behavioural PR moves nothing. Every package is one squash commit, revertible alone.

## 6. Verification per package

| # | Proof the change is neutral | Game check |
|---|---|---|
| W3 | green on unchanged tree; planted violation fails | none |
| W1 | `git grep` of each old path empty; ratchet counts fall | none (docs) |
| W2a | 42 of 42 checks; `installs` line and parts status lines match | one brief check |
| W2b | DLLs byte-identical to W2a; Python suite green | none if hashes match |
| W4 | row count and sorted-line comparison; pointers resolve | none (docs) |
| W11 | `installs` report and item rule status words match | one brief check |
| W5 | `table-diff` report identical for file and folder input | none (gate input) |
| W6 | release tests green; rehearsal writes one notes file | none |
| W9 | DLLs byte-identical | none if hashes match |
| W8 | install order, off-switch words, status lines match from logs | one per DLL |

Data-only edits never appear here: no package touches `files/data/`, saves, slots, caches or `main`.

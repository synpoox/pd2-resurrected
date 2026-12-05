# Refreshed plan: conventions, packages, proofs

One principle, unchanged from 2026-12-02: **a new feature is a new file, and edits nothing shared.** Folders move only
where that makes the principle true. Paths that D2R, D2RLoader or the toolkit read by name never move.

Packages are ranked by what they save agents and maintainers: context per lane, rebase conflicts, and time spent
finding the right file. Finding ids (F1 to F13, N1 to N6) are in [findings.md](findings.md). Nothing here starts
before the owner answers the matching decision in [owner-decisions.md](owner-decisions.md).

## 1. Package status and new priority

| Rank | # | Package | Was | Status now | Benefit | Risk | Size |
|---|---|---|---|---|---|---|---|
| 1 | W3 | Layout ratchet test and `tools/README.md` index | rec., 2nd | Valid; promoted to first by N1 | M | L | S |
| 2 | W1 | Fix stale agent rules, dangling paths, docs index | rec., 1st | Valid, grown (F3, F9, N3) | M | L | S |
| 3 | W2 | `plugin/CMakeLists.txt` by folder globs and one check loop | rec. | Valid, worse; no plugin PR open on 2026-12-05 | H | M | S |
| 4 | W4 | Split `core-rules.md` and `patch-table-audit.md` into section files | rec. | Valid | H | L | M |
| 5 | W11 | Item rules register themselves in an item-phase registry | — | New (N2) | M | M | M |
| 6 | W5 | Split `deviations.md`; the gate reads a folder | rec. | Valid; toolkit change still needed | H | M | M |
| 7 | W6 | One release-notes tree | owner's call | Valid; unblocked (#2449, #2450 closed) | L | L | S |
| 8 | W9 | Move one-skill sections out of `skill/common.h`; drop unused `arena_spots.h` includes | optional | Valid; extra proof by hash (N4) | M | M | M |
| 9 | W8 | One part registrar in all three DLLs | optional | Valid; after W11 | M | H | L |
| — | W7 | Move 23 one-folder `core-events` files | owner's call | Valid; recommend decline (D9 open) | L | M | M |
| — | W10 | Toolkit extractions | rides along | Valid; sequenced in section 4 | M | M | L |

Superseded proposal: the 2026-12-02 rule "a header in `plugin/common` is included by two or more DLLs" (rule 7 below).
26 of 41 files there have one DLL user, because a host check needs an engine-free header and `plugin/common` is on
every check's include path. The refresh recommends redefining the folder instead of moving them (D5).

## 2. Conventions

Rules 1 to 15 from 2026-12-02, with the refresh's changes marked.

### Shared lists

1. No hand-kept list of sources, checks or parts. CMake globs each target folder; checks register through one loop;
   parts and rules register themselves with a unique order number. *Refresh: item rules (N2) are the next list.*
2. A Markdown ledger that many lanes append to is a folder: `<name>/README.md` as the index, one file per section. The
   old single-file path stays as a short pointer for one release.
3. No tracked Markdown file above 60 KB (Git blob bytes) and no line above 2,000 bytes. Exempt: `CHANGELOG.md` and the gate-pattern table.

### Paths in text

4. A path written in a doc, comment or script exists in this repo, or names its repo on the same line.
5. A file that moves takes its references with it in the same PR.

### Plugin

6. New code goes in a feature folder under its target, `plugin/<target>/<feature>/`. *Refresh:* enforced only after
   W2, and then only for the target roots the globs cover. W2 as prototyped globs named folders, so a new feature
   folder costs one glob pattern in `plugin/CMakeLists.txt` (see W2 for the recursive option).
7. *Refresh, D5:* `plugin/common/` holds engine-free code that a host check can include. A new file's first comment
   line names the DLL or DLLs that use it. Existing files are grandfathered and gain the line when next edited.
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

| Rule | Check | Today at `97b356d0` | When enforced |
|---|---|---|---|
| 3 | Markdown size and line cap | 6 files | first W3 PR |
| 4 | dangling path | 30 hits: 17 real, 13 scan noise | first W3 PR, after the noise is removed from the rule |
| 13 | doc missing from the index | 9 | first W3 PR |
| 6 | source in a target root | 153 files frozen | after W2, for globbed roots only |
| 7 | new `plugin/common` file without an owner line | 0 (existing files grandfathered) | after D5 |

Prototype: [checks/check_layout.py](checks/check_layout.py) with a fresh baseline
[checks/check_layout.baseline.json](checks/check_layout.baseline.json). Its rule 7 still uses the retired two-DLL
criterion and its size rule reads checkout bytes; both change before it lands. Also before it lands: drop
plugin-relative `tests/*_check.cpp` paths and placeholder words from rule 4, and add one negative case.

## 4. Package details

### W3. Ratchet and tools index

Done when: `test_layout.py` runs in `unit` with its baseline and one negative case; `tools/README.md` lists every script
(55 today) by family. Proof: green on an unchanged tree, red on the planted case.

### W1. Stale rules and paths

- `AGENTS.md`: drop "(360 KB)"; state the development branch is `next` (cutover done); one line that Orchestrator
  lanes set `D2R_TOOLKIT` (N3, D10); move detail out until it is near 600 words.
- `docs/README.md`: ADR range 0001 to 0008; index the 9 missing docs; one line for `research/loader-1.4.0/`.
- Fix the 15 non-ADR real dangling paths, or name the repo on the line. Comment-only plugin edits ride with the next
  change to each file, unless a lane takes them as one comment-only PR.
- Move `docs/agents/next-main-cutover.md` (finished plan) and `docs/agents/contributor-qualification.md` (runbook) to
  `docs/process/`, with their references (D7).

Proof: `git grep` of each old path is empty; the ratchet's counts fall and nothing new appears. Docs only.

### W2. CMake by folder (two PRs)

Prototype re-run at `97b356d0`, in scratch: 464 lines to 158; all four DLLs build from globs and 43 of 43 CTests pass
(42 native checks plus `plugin_repro_check`) ([checks/proto-build-result.txt](checks/proto-build-result.txt)). The
2026-12-02 loop needed three more per-check extras for checks added since (`image_gate_check`, `altar_page_check`,
`player_store_check`); the prototype carries them as `PD2R_CHECK_EXTRA_<name>` lines plus one SQLite link line
([checks/CMakeLists.proto.txt](checks/CMakeLists.proto.txt)).

1. **W2a, reorder.** Reorder each hand list into exactly the order W2b's globs produce (CMake sorts each glob's result;
   the cross-target and toolkit sources stay first, glob groups follow in the prototype's `target_sources` order).
   Behaviour-neutral, but link order changes, so DLL hashes change once.
2. **W2b, glob.** Replace the reordered lists with globs and the check blocks with the loop. Its DLLs should be
   byte-identical to W2a's (N4), which is extra evidence on top of the standing gates. Update the three Python tests
   that read the CMake file (`test_core_events_parts.py` must accept the glob; `test_maps_cut.py` becomes vacuous for
   listed sources; `test_rule_registry.py` passes as is).

Scope of the promise: the prototype globs named folders (`core-rules/`, `item/`, `missile/`, `skill/`, the three
`core-events` folders, `core-ui/` and `stash_affinity_parts/`). A new source in one of them edits nothing; a new
feature folder adds one glob pattern. An alternative is `GLOB_RECURSE` per target folder, so new folders cost nothing;
it is not prototyped, and it needs a safeguard that every tracked `.cpp` lands in exactly one target (today
`core-events/arena_spots.cpp` is also built into core-rules on purpose). The root rule (rule 6) follows whichever is chosen.

Static initialisers run in link order inside a DLL; `PD2R_RULE` sorts by order number, so the skill registry is
unaffected. W2a is where any other order dependence would surface.

### W4. Ledger splits

`docs/features/core-rules/` (8 section files; the two 70 KB sections split again by class) and `docs/pd2/patch-table/`
(6 section files; the two 90 to 112 KB sections split by H3 group). A committed script does the split so it can be
re-run on the merge day; old paths stay as pointers. Proof: row count and sorted-line comparison before and after.
No tool or test reads either file. If the split script is committed under `tools/`, the PR is not docs-only and takes
the standing brief game check; kept beside the split docs, it stays docs-only.

### W11. Item rules self-register (new)

The skill registry cannot take item rules (N2): it installs inside the `skills` part, under the skills switch. W11
adds a separate item-phase registry, for example a `PD2R_ITEM_RULE(fn, order)` list that only `InstallItemRules`
reads:

- `InstallItemRules` keeps the shared setup (thread and data-table services, the report builder) and then installs
  the item list, sorted by order number, inside the `items` part and under its switch. The `skills`, `arena`,
  `items` part order in `core-rules/plugin.cpp` does not change.
- Coupled steps register as one entry, in today's order: the curse hook and the boss-curse hook together
  (`g_bossCurseOriginal` stays as is), the item-aura tick and the equip callback together, the replenish pair together.
- Order numbers reproduce today's call order, so the report text is unchanged.

Proof: with both switches on, with `skills` off and `items` on, and with `skills` on and `items` off, the `installs`
report, the item rule count (`ItemRuleCount`) and every item rule's status words match the list-based build; the
part order in the log is unchanged. One brief game check (equip an item with an item-event rule, use a charm).
Out of scope: `core-rules/missile/`, which needs its own assessment.

### W5. Deviation list split

Toolkit first: `shared/classic_import/diff.py` `deviations()` and `tools/check_deviations.py` accept a folder and read
its section files in sorted order (the parser already works line by line). Then a pin bump, then the PD2R split into
`docs/deviations/` with the old path as a pointer. `tools/pd2_diff.py`, `tools/gate_docs_only.py` (the docs-only
exception becomes the folder), `gate.yml`, `test_deviation_tables.py` and `test_gate_docs_only.py` follow.
Proof: the `table-diff` report for one commit is identical with file input and folder input.

### W6. One release-notes tree

`tools/prepare_release.py` stops writing `docs/release-notes/` (`DOC_NOTES`); the five duplicates (0.2.7 to 0.3.2) go;
older notes stay as an archive. References that follow in the same PR, all still present at `97b356d0`:
`test_prepare_release.py:121` (asserts the second copy), the release PR body text in `.github/workflows/release-pr.yml:137`
("review the player notes in release/notes/ and docs/release-notes/"), the `release.toml:32` comment ("originals in
docs/release-notes"), the `test_launcher_notes.py:44` comment, `docs/process/maintainer-release.md` and `docs/README.md`.

### W9. `skill/common.h`

Each one-skill section moves to its rule file or a group header; about 43 skill files drop the unused `arena_spots.h`
include. Proof: build, 42 native checks, DLLs byte-identical before and after (declarations move, object code must not
change), and one brief game check as for any code change. Starts only when the ready-for-agent plugin queue is empty
or the owner calls a window.

### W8. One registrar

After W2 and W11, on the PD2R-first path (D8): generalize the PD2R registry into one header the three DLLs share;
`core-ui` and the rest of `core-rules` register parts like `skill/` and `item/`; the `core-events` `parts.cpp`
wrappers go. No toolkit change and no pin bump inside W8. Several PRs, one DLL each, each one squash commit.
Install order, off-switch words and status lines compared from logs; one game check per DLL; `InstallMercGear` stays
outside the parts list (#1627). Starts only when the ready-for-agent plugin queue is empty or the owner calls a window.
Upstreaming the registrar to toolkit `shared/plugin-common` is a later W10 item.

### W10. Toolkit extractions, sequenced

Each item: a toolkit PR with its test, then a PD2R pin bump PR, then a PD2R PR that deletes the local copy.

| Item | Local copy | When |
|---|---|---|
| Folder input for the deviation list | (new code) | before W5 |
| Layout ratchet rules 3, 4, 13 | `test_layout.py` | after W3 has run for a release |
| Unlisted-companion prune | `tools/stray_companions.ps1` | any time; independent |
| CI pin helper | `tools/ci_toolkit.ps1` | any time; touches 3 workflows |
| Docs-only gate classifier | `tools/gate_docs_only.py` | after W5 (its exception changes there) |
| Release helpers | `tools/release_rehearsal.py`, `tools/release_validate.py`, `tools/install_target.py` | now unblocked (#2450 closed); after W6 |
| Fork approval helpers | `tools/fork_owner_approval.py`, `tools/ci_runner_guard.ps1` | only after the A10 (#2607) follow-ups are settled |
| Part registrar | W8's shared header, `plugin/core-events/part_registry.{h,cpp}` | one release after W8 |

## 5. Conflict rules with active work

Snapshot of 2026-12-05 at `97b356d0`: one open PR, #2855 (data and tests only, no plugin file); 17 ready-for-agent
issues, most of them plugin multiplayer work (#2130 to #2137, #2191), plus #2849, #2852, #2143. Re-check open PRs and
the queue on the day each package starts.

| Shared file | Package | Rule |
|---|---|---|
| `plugin/CMakeLists.txt` | W2 | W2a and W2b back to back while no plugin PR is open; a later PR takes `next`'s file whole when it rebases |
| `docs/features/core-rules.md`, `docs/pd2/patch-table-audit.md` | W4 | split by script on a declared day; an open PR re-adds its row to the section file |
| `docs/deviations.md` | W5 | never while a gate-affecting PR is in review; identical-report proof |
| `core-rules/item_rules.cpp`, `core-rules/item/` | W11 | not beside an open item-rule PR |
| `plugin/common/*`, `core-rules/*`, `core-ui/*` | W8, W9 | only when the ready-for-agent plugin queue is empty or the owner calls a window; one at a time |
| `AGENTS.md`, `docs/README.md` | W1, W3 | small PRs, merged the day they open |
| `toolkit.version` | W5, W10 | one bump per PR, never with a move |

Restructuring uses at most one lane while remediation is active. A relocation PR contains only the move and its
references; a behavioural PR moves nothing. Every PR is one squash commit, revertible alone; a package may be several PRs.

## 6. Verification per package

Every PR also passes the standing merge gate (`AGENTS.md`): CI `table-diff` and `unit` green on the final head, and
MERGEABLE. "Native checks" means the 42 `plugin/tests/*_check.cpp`; CTest runs 43 with `plugin_repro_check`.

| # | Proof the change is neutral | Game check |
|---|---|---|
| W3 | green on unchanged tree; planted violation fails | one brief check (standing rule: any non-data code change) |
| W1 | `git grep` of each old path empty; ratchet counts fall | none (docs) |
| W2a | 43 of 43 CTests; `installs` line and parts status lines match | one brief check |
| W2b | 43 of 43 CTests; Python suite green; DLLs byte-identical to W2a's as extra evidence | one brief check |
| W4 | row count and sorted-line comparison; pointers resolve | none if docs-only (see W4) |
| W11 | three switch combinations: `installs` report, item count, status words, part order match | one brief check |
| W5 | `table-diff` report identical for file and folder input | one brief check (gate tools change) |
| W6 | release tests green; rehearsal writes one notes file | one brief check (tool change) |
| W9 | 43 of 43 CTests; DLLs byte-identical as extra evidence | one brief check |
| W8 | install order, off-switch words, status lines match from logs | one per DLL |

No package touches `files/data/`, saves, slots, caches or `main`.

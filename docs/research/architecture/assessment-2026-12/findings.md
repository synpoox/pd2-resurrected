# Findings, refreshed against `next` at `97b356d0`

The 2026-12-02 assessment (baseline `80ec2251`, toolkit pin `d94198a9`) is re-checked here against `next` at `97b356d0`
(2026-12-05, after the loader 1.4.0 migration #2673/#2675; toolkit pin `62ef396b`). 110 commits and 561 files landed
between the two. None of them is a restructuring of the kind the assessment proposed.

Status per finding:

- **Valid**: still true; numbers refreshed.
- **Valid, worse**: still true and measurably grown since 2026-12-02.
- **Implemented**: fixed by later work (commit or PR cited).
- **Superseded**: replaced by a different fix or a changed premise (what replaced it is named).
- **Stale**: no longer true or no longer worth carrying (reason given).

Every number below comes from the scripts in [checks/](checks/), `git log` and `git ls-files` at `97b356d0`.
"14 days" means 2026-11-21 to 2026-12-05 (451 commits).

## Summary

| # | Finding | Class | Status |
|---|---|---|---|
| F1 | Three Markdown ledgers of 247 to 284 KB | Defect, high | Valid, worse |
| F2 | `plugin/CMakeLists.txt` lists every source and check by hand | Defect, high | Valid, worse |
| F3 | Agent rules and docs carry stale paths | Defect, low cost | Valid, worse |
| F4 | Release notes written to two trees | Inconsistency | Valid, now unblocked |
| F5 | `core-events` half foldered | Inconsistency, low | Valid |
| F6 | Three ways to register a part | Inconsistency | Valid |
| F7 | `plugin/common` holds one-DLL headers | Inconsistency | Valid, worse |
| F8 | `skill/common.h` still holds per-skill sections | Defect, medium | Valid |
| F9 | Docs placement | Inconsistency, low | Valid |
| F10 | Test suite layout; gate entry point has no unit test | Justified, one gap | Valid |
| F11 | Reusable code that lives in PD2R, not the toolkit | Inconsistency, medium | Valid |
| F12 | Things that look wrong and are fine | Justified | Valid |
| F13 | Branches and worktrees outside the tree | Reported | Valid, worse |
| — | `skill_functions.cpp` as a hotspot | (was in the churn table) | Implemented (#2060, #2177) |
| N1 | Structural drift is fast: 37 new violations in 3 days | Defect | New |
| N2 | `item_rules.cpp` is the next shared installer list | Defect, medium | New |
| N3 | The toolkit-finder line in `AGENTS.md` fails from Orchestrator worktrees | Defect, low cost | New |
| N4 | Plugin DLLs are byte-reproducible now | Enabler | New (#2537 via #2746) |
| N5 | Loader 1.4.0 research tree: 37 files, 1 MB | Preference | New |
| N6 | CI time is not a bottleneck | Justified | New |

## Shared-file churn

Files touched most often outside `files/` and `changelog.d/`:

| File | 14 days | Since 2026-12-02 | Size now (was) |
|---|---|---|---|
| `docs/features/core-rules.md` | 104 | 17 | 247 KB (245) |
| `docs/deviations.md` | 93 | 24 | 284 KB (267) |
| `docs/pd2/patch-table-audit.md` | 90 | 8 | 281 KB (281) |
| `plugin/CMakeLists.txt` | 75 | 22 | 464 lines (377) |
| `plugin/core-rules/skill_functions.cpp` | 42 | 0 | 12 KB; every commit predates 2026-11-28 |
| `plugin/core-rules/item_rules.cpp` | 37 | 8 | 183 lines |
| `plugin/core-ui/plugin.cpp`, `plugin/core-rules/plugin.cpp` | 23 each | 7 each | central `g_parts[]` |
| `plugin/core-rules/skill/common.h` | 20 | — | 814 lines (814) |

The four top files carry the same share they did on 2026-12-02. The plan's core idea still holds: **a new feature is
a new file and edits nothing shared** (`changelog.d/` remains the proof: one file per change, no conflicts).

## F1. Three Markdown ledgers (Valid, worse)

- `docs/deviations.md` grew 17 KB in three days (267 to 284 KB). `core-rules.md` 245 to 247 KB. `patch-table-audit.md` unchanged at 281 KB.
- Lines above 2,000 bytes: 8, 20 and 10. Each file is roughly 60,000 to 70,000 tokens if read whole.
- Section seams are where they were (H2 sizes now):
  - `deviations.md`: Gate patterns 112 KB, Features and data 96 KB, Engine rules 66 KB, Data rows 2 KB.
  - `core-rules.md`: Skill functions 72 KB, Server rules 68 KB, Item rules 33 KB, Start functions 32 KB, Missile functions 14 KB, Work items 10 KB, Cube ops 10 KB.
  - `patch-table-audit.md`: Records outside the parsed range 112 KB, Patch records by feature 92 KB, Installer table writes 53 KB, the rest 13 KB.
- Readers: `deviations.md` is still the gate input (`tools/pd2_diff.py`, toolkit `shared/classic_import/diff.py`
  `deviations()`, `tools/gate_docs_only.py`, `gate.yml`). The toolkit reader at pin `62ef396b` still reads one file.
  It reads table lines only, so a folder reader is a small change: read each section file in sorted order.
- Referrers by path: `deviations.md` 25 plugin, 7 tools, 29 docs, 2 CI/config files; `core-rules.md` 9 plugin and 4 docs;
  `patch-table-audit.md` none by full path.

## F2. `plugin/CMakeLists.txt` hand lists (Valid, worse)

- 464 lines (was 377). 148 hand-listed `.cpp` paths outside the existing globs, and 42 native checks (was 32), each a 4-to-5-line block.
- Every listed source is on disk and every non-globbed source on disk is listed (core-rules 47, core-events 37, core-ui 20
  own-folder sources), so a glob changes no source set today.
- The precondition the assessment wanted (a window with no open plugin PR) exists now: #2637 and #2653 merged, and no PR is open.
- Since 2026-12-02, #2627 (PR #2634) made every native check required in CI, and the file already ends with a guard that
  globs `tests/*_check.cpp` to fail on an unregistered check. That guard is the loop's natural home.
- Re-proved in scratch at `97b356d0`: see [checks/proto-build-result.txt](checks/proto-build-result.txt).
- The hand lists are in append order, not sorted. A glob links in sorted order, so a direct swap changes link order and the
  DLL bytes. N4 gives a cleaner proof: sort first, then glob (see [plan.md](plan.md), W2).

## F3. Stale agent rules and paths (Valid, worse)

- `AGENTS.md` still says `skill_functions.cpp` is "(360 KB)"; it is 12,340 bytes since #2060/#2177.
- `AGENTS.md` Branches section still says "`main` until the next/main cutover, #2449, then `next`". #2449 and #2450 are
  closed and `.d2r-project.toml` has `default_branch = "next"`.
- `AGENTS.md` is 886 words (was 828). The toolkit budgets its own `AGENTS.md` template at 500 tokens (`tools/context_budget.py`).
- `docs/README.md` says ADRs run 0001 to 0007; 0008 exists.
- Dangling paths (`check_layout.py`): 30 hits. 17 are real: the same list as 2026-12-02 (recounted: 17, not 16; two
  are ADR 0005 history and stay). 13 are scan noise: plugin-relative `tests/*_check.cpp` paths (11),
  `tests/curse/AI` prose and the `tools/NAME` placeholder. None of the real ones was fixed; the 4 new hits are noise.
  - removed tools: `tools/pd2_ids.py` (`native_zhar.cpp`), `tools/pd2_cutmaps.py` (`docs/cartographer/contracts.md`), `merge/z-maps-cut.txt` (`docs/deviations.md`)
  - moved docs: `docs/research/map-events-audit.md` (3 plugin files), `docs/research/w37-server-rules.md` (2 plugin files), `docs/cartographer/migration.md` (ADR 0006)
  - other repos' paths with no repo named: `tools/model_lod_desc.py` (`NOTICE.md`), `tools/maps_upscale.py`, `docs/maps-hd.md`,
    `tools/build_casclib.ps1`, `release/package_release.py`, `docs/SKILL-DISCOVERY-CONFIG.md`

## F4. Release notes in two trees (Valid, now unblocked)

- Five versions (0.2.7 to 0.3.2) are byte-identical in `release/notes/` and `docs/release-notes/` (was four).
- `tools/prepare_release.py` still writes both (`DOC_NOTES`).
- The blocker is gone: #2449 and #2450 (next/main cutover, first automated stable release) are closed.

## F5. `core-events` half foldered (Valid)

- Root: 77 files (was 74). The include-graph ownership is unchanged: 28 root units are shared; 11 units (23 files) are
  used by one feature folder only (7 ubers, 4 maps, 1 generic). [migration-map.tsv](migration-map.tsv) lists them.
- One new root file since 2026-12-02 (`altar_page.{h,cpp}`). A "root takes no new file" rule (W3) still gives most of
  the value without a move.

## F6. Three ways to register a part (Valid)

- `core-rules/skill/`: `PD2R_RULE` self-registration, 59 uses. #2635 (PR #2638) made Core Rules game checks read the
  `PD2R_SLOT`/`PD2R_RULE` registry, so the self-registration path now also feeds tests.
- `core-rules` root and `core-ui`: `g_parts[]` in `plugin.cpp` (23 commits each in 14 days).
- `core-events`: `PartReg` in per-folder `parts.cpp`.
- The toolkit at `62ef396b` still has no registrar in `shared/plugin-common` (only `parts.h`).

## F7. `plugin/common` means two things (Valid, worse)

- 27 of its 41 headers are used by one DLL only (was 15 of 28). 12 were added in three days, mostly from the multiplayer
  and persistence work: `character_time_reply.h`, `charm_relay.h`, `combat_stats.h`, `cube_leftover.h`, `loader_slots.h`,
  `lod_records.h`, `player_store.{h,cpp}`, `set_home.h`, `socket_stack.h`, `stash_toml.h`, `warlord_rules.h`.
- They land there because a native check needs an engine-free header and `plugin/common` is on every check's include path.
  Without a written rule, every lane makes the same choice.

## F8. `skill/common.h` per-skill sections (Valid)

- Unchanged: 814 lines, 20 commits in 14 days, about 30 one-skill banner sections.
- 46 skill files include `arena_spots.h`; a symbol grep finds arena use in 3 (A02-02 said 2).
- N4 now allows a byte-identical proof for this split (declarations move, object code does not change).

## F9. Docs placement (Valid)

- `docs/agents/next-main-cutover.md` (2,173 words) is now a finished plan: the cutover closed. It is still listed in `docs/README.md`
  among agent conventions. `docs/agents/contributor-qualification.md` is still a runbook in the rules folder.
- `docs/testing/TESTING.md`, `docs/features/core-rules-inventory.md` and `docs/cartographer/contracts.md` are where they were.
- Unindexed docs outside `adr/` and `research/`: 9 (was 7). New: `docs/player-persistence.md`, `docs/upstream-requests/drafts.md`.
- A third folder shuffle is still not recommended (#1283 and #2199 already reorganized docs). Fix the index and move the two `agents/` runbooks only.

## F10. Test layout (Valid)

- `tools/tests/`: 138 files (was 128). The three tiers keep their names and stay.
- Still named by no test: `pd2_diff.py` (the gate entry point; CI runs it on every PR), `pd2_tables.py`, `pd2_skilldesc.py`,
  `pd2_standins.py`, `make_stash_glow.py`, `make_pad_stash_art.py`.

## F11. Toolkit boundary (Valid)

All nine files are still in PD2R: `plugin/core-events/part_registry.{h,cpp}`, `tools/stray_companions.ps1` (now also
names retired companion configs, #2687), `tools/ci_toolkit.ps1`, `tools/gate_docs_only.py`, `tools/install_target.py`,
`tools/release_rehearsal.py`, `tools/release_validate.py`, `tools/fork_owner_approval.py`, `tools/ci_runner_guard.ps1`.
The toolkit pin moved (`d94198a9` to `62ef396b`) without a folder reader, a registrar or an unlisted-companion prune.

## F12. Justified layout (Valid)

No change. `files/data/`, flat `tools/`, root contract files, `merge/`, game-check fixtures, shipped `test_` commands, and
the host-double check pattern all stay. Long cohesive files (`map_events.cpp`, `stash_tabs.cpp`, `inventory_lock.cpp`,
`loot_rules.cpp`, `pd2_25d_install.py`, `pd2_25d_stage.py`) are not split without a defect.

## F13. Outside the tree (Valid, worse)

116 remote branches (was 114): 50 `pr/*`, 28 `review/*`, 3 `ticket/*`, the rest one-offs. 54 worktrees on the owner
machine (was 44). Housekeeping, not part of this plan.

## `skill_functions.cpp` (Implemented)

The 2026-12-02 churn table listed it (45 commits in 14 days). Every one of those commits predates 2026-11-28: #2060
(self-registration) and #2177 (one file per rule) removed the shared list, and the file has had no commit since. The
only leftover is the stale size in `AGENTS.md` (F3).

## N1. Drift is fast (New)

Run against the 2026-12-02 baseline, the ratchet prototype finds 37 new violations in three days and 5 fixed:

| Rule | 2026-12-02 baseline | Now | New |
|---|---|---|---|
| Markdown over 60 KB or a line over 2,000 bytes | 6 | 6 | 0 |
| Dangling path | 26 | 30 | 4 (noise) |
| Doc missing from `docs/README.md` | 7 | 9 | 2 |
| Source file in a plugin target root | 139 | 153 | 19 |
| One-DLL header in `plugin/common` | 15 | 27 | 12 |

New root sources: `core-rules/` `character_time`, `chat_commands`, `lan_identity`, `lan_progress`, `lod_records`,
`player_persistence`, `set_home`; `core-ui/` `legacy_cel_cache`, `legacy_point_buttons`; `core-events/` `altar_page`.
Without a check, every cleanup is undone at this rate. This moves W3 (the ratchet) to the front of the plan.

## N2. `item_rules.cpp` is the next shared list (New)

`InstallItemRules` in `plugin/core-rules/item_rules.cpp` calls every item rule's installer in turn; 37 commits in 14
days, 9 in the last 7 (#2689, #2694, #2717, #1866 among them). `AGENTS.md` already says item rules live in
`plugin/core-rules/item/`, but each one still edits this file. The `PD2R_RULE` registry in `core-rules/skill/registry.h`
is PD2R's own code and already in the same DLL: item rules can register through it with no toolkit change. This is
the #2060 pattern applied one folder over, and much smaller than W8.

## N3. Toolkit finder fails in Orchestrator worktrees (New)

The `AGENTS.md` one-liner that prints the toolkit path relies on `D2R_TOOLKIT` or a `d2rAI-toolkit` folder up the tree.
Orchestrator lane worktrees live outside the repository tree, so without `D2R_TOOLKIT` it raises
`d2rAI-toolkit not found`. Every lane that follows the rule spends a few calls rediscovering the toolkit. Pinned toolkit
worktrees already exist in the shared cache. Fix: the lane environment sets `D2R_TOOLKIT`, and `AGENTS.md` says so in one line.

## N4. Reproducible DLLs (New, enabler)

#2537 closed on 2026-12-03 via #2746: two fresh checkouts build byte-identical DLLs. The 2026-12-02 plan ruled out byte
comparison because builds were not reproducible. Now a behaviour-neutral refactor (W2 after a sort step, W7, W9) can
prove neutrality by DLL hash, which is stronger and cheaper than comparing logs or a game check.

## N5. Loader 1.4.0 research tree (New, preference)

`docs/research/loader-1.4.0/`: 37 files, about 1 MB, including CSV/TSV extracts and five analysis scripts; 24 of its
docs are not in `docs/README.md`. The migration is closed (#2673, #2675). Agents that grep `docs/` hit it often.
One index line pointing at its README is enough; moving it is churn.

## N6. CI time is not a bottleneck (New, justified)

Successful runs on `next`, last 40: `tests` median 146 s (max 230 s), `gate` median 22 s. Native checks run in about 2 s.
No package targets CI speed; context size and shared-file conflicts cost more lane time than CI does.

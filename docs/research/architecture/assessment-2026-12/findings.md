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
"14 days" means 2026-11-21 to 2026-12-05 (451 commits). File sizes are Git blob bytes at the named commit (`git cat-file -s`),
1 KB = 1,000 bytes, for both dates; a Windows checkout with CRLF line endings reads a little larger.

## Summary

| # | Finding | Class | Status |
|---|---|---|---|
| F1 | Three Markdown ledgers of 246 to 283 KB | Defect, high | Valid, worse |
| F2 | `plugin/CMakeLists.txt` lists every source and check by hand | Defect, high | Valid, worse |
| F3 | Agent rules and docs carry stale paths | Defect, low cost | Valid, worse |
| F4 | Release notes written to two trees | Inconsistency | Valid, now unblocked |
| F5 | `core-events` half foldered | Inconsistency, low | Valid; move recommended against (D9) |
| F6 | Three ways to register a part | Inconsistency | Valid |
| F7 | `plugin/common` holds one-DLL headers | Inconsistency | Valid, worse |
| F8 | `skill/common.h` still holds per-skill sections | Defect, medium | Valid |
| F9 | Docs placement | Inconsistency, low | Valid |
| F10 | Test suite layout; gate entry point has no unit test | Justified, one gap | Valid |
| F11 | Reusable code that lives in PD2R, not the toolkit | Inconsistency, medium | Valid |
| F12 | Things that look wrong and are fine | Justified | Valid |
| F13 | Branches, worktrees and Cartographer naming outside the plan | Reported | Valid, worse |
| — | `skill_functions.cpp` as a hotspot | (was in the churn table) | Implemented (#2060, #2177) |
| N1 | Structural drift is fast: 21 new violations of the rules that stay in 3 days (net +16) | Defect | New |
| N2 | `item_rules.cpp` is the next shared installer list | Defect, medium | New |
| N3 | The toolkit-finder line in `AGENTS.md` fails from Orchestrator worktrees | Defect, low cost | New |
| N4 | Plugin DLLs are byte-reproducible now | Enabler | New (#2537 via #2746) |
| N5 | Loader 1.4.0 research tree: 37 files, 1 MB | Preference | New |
| N6 | CI time is not a bottleneck | Justified | New |

## Shared-file churn

Files touched most often outside `files/` and `changelog.d/`:

| File | 14 days | Since 2026-12-02 | Size now (was) |
|---|---|---|---|
| `docs/features/core-rules.md` | 104 | 17 | 246 KB (245) |
| `docs/deviations.md` | 93 | 24 | 283 KB (266) |
| `docs/pd2/patch-table-audit.md` | 90 | 8 | 280 KB (279) |
| `plugin/CMakeLists.txt` | 75 | 22 | 464 lines (377) |
| `plugin/core-rules/skill_functions.cpp` | 42 | 0 | 12,136 bytes; every commit predates 2026-11-28 |
| `plugin/core-rules/item_rules.cpp` | 37 | 8 | 183 lines |
| `plugin/core-ui/plugin.cpp`, `plugin/core-rules/plugin.cpp` | 23 each | 7 each | central `g_parts[]` |
| `plugin/core-rules/skill/common.h` | 20 | — | 814 lines, 41,915 bytes (unchanged) |

The four top files carry the same share they did on 2026-12-02. The plan's core idea still holds: **a new feature is
a new file and edits nothing shared** (`changelog.d/` remains the proof: one file per change, no conflicts).

## F1. Three Markdown ledgers (Valid, worse)

- `docs/deviations.md` grew 17 KB in three days (266 to 283 KB). `core-rules.md` 245 to 246 KB. `patch-table-audit.md` 279 to 280 KB.
- Lines above 2,000 bytes: 8, 20 and 10. Each file is roughly 60,000 to 70,000 tokens if read whole.
- Section seams are where they were (H2 sizes now):
  - `deviations.md`: Gate patterns 112 KB, Features and data 96 KB, Engine rules 66 KB, Data rows 2 KB.
  - `core-rules.md`: Skill functions 72 KB, Server rules 68 KB, Item rules 33 KB, Start functions 32 KB, Missile functions 14 KB, Work items 10 KB, Cube ops 10 KB.
  - `patch-table-audit.md`: Records outside the parsed range 112 KB, Patch records by feature 92 KB, Installer table writes 53 KB, the rest 13 KB.
- Readers: `deviations.md` is still the gate input (`tools/pd2_diff.py`, toolkit `shared/classic_import/diff.py`
  `deviations()`, `tools/gate_docs_only.py`, `gate.yml`). The toolkit reader at pin `62ef396b` still reads one file.
  It reads table lines only, so a folder reader is a small change: read each section file in sorted order.
- Referrers, two counts. By full path (`git grep -l docs/deviations.md`): `deviations.md` 25 plugin, 7 tools, 29 docs, 2
  CI/config files; `core-rules.md` 9 plugin, 4 docs; `patch-table-audit.md` none. [migration-map.tsv](migration-map.tsv) counts
  the bare file name too (relative links such as `../features/core-rules.md`), so it reports more: `core-rules.md` 15 docs,
  `deviations.md` 38 docs. A move must fix both kinds; the map's count is the one to plan with.

## F2. `plugin/CMakeLists.txt` hand lists (Valid, worse)

- 464 lines (was 377). 148 hand-listed `.cpp` paths outside the existing globs, and 42 native checks (was 32), each a 4-to-5-line block.
- Every listed source is on disk and every non-globbed source on disk is listed (core-rules 47, core-events 37, core-ui 20
  own-folder sources), so a glob changes no source set today.
- The precondition the assessment wanted (a window with no open plugin PR) existed on 2026-12-05: #2637 and #2653 merged,
  and the only open PR, #2855, touches data and tests. It must be re-checked the day W2 starts.
- Since 2026-12-02, #2627 (PR #2634) made every native check required in CI, and the file already ends with a guard that
  globs `tests/*_check.cpp` to fail on an unregistered check. That guard is the loop's natural home.
- Re-proved in scratch at `97b356d0`: see [checks/proto-build-result.txt](checks/proto-build-result.txt).
- The hand lists are in append order, not sorted. A glob links in sorted order, so a direct swap changes link order and the
  DLL bytes. N4 gives extra evidence: reorder first, then glob, and compare hashes (see [plan.md](plan.md), W2).

## F3. Stale agent rules and paths (Valid, worse)

- `AGENTS.md` still says `skill_functions.cpp` is "(360 KB)"; it is 12,136 bytes since #2060/#2177.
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

- Root: 74 files at both commits (73 `.cpp`/`.h`, 40 stems): `altar_page.{h,cpp}` arrived and `entity_pool.{h,cpp}` left.
  The include-graph ownership is unchanged: 28 root stems are shared; 12 stems (23 files) are
  used by one feature folder only (7 ubers, 4 maps, 1 generic; the 2026-12-02 text said 11). [migration-map.tsv](migration-map.tsv) lists them.
- One new root stem since 2026-12-02 (`altar_page`), one removed (`entity_pool`). A "root takes no new file" rule (W3,
  after W2) still gives most of the value without a move.

## F6. Three ways to register a part (Valid)

- `core-rules/skill/`: `PD2R_RULE` self-registration, 59 uses. #2635 (PR #2638) made Core Rules game checks read the
  `PD2R_SLOT`/`PD2R_RULE` registry, so the self-registration path now also feeds tests.
- `core-rules` root and `core-ui`: `g_parts[]` in `plugin.cpp` (23 commits each in 14 days).
- `core-events`: `PartReg` in per-folder `parts.cpp`.
- The toolkit at `62ef396b` still has no registrar in `shared/plugin-common` (only `parts.h`).

## F7. `plugin/common` means two things (Valid, worse)

- The scan flags a file in `plugin/common` when fewer than two DLLs include it directly (one or zero; `.cpp` files count).
  27 of its 41 files are flagged (was 15 of 28): 26 used by one DLL, and `player_store.cpp`, which no file includes (it is
  built as its own library). 12 were added in three days, mostly from the multiplayer and persistence work: `character_time_reply.h`, `charm_relay.h`, `combat_stats.h`, `cube_leftover.h`, `loader_slots.h`,
  `lod_records.h`, `player_store.{h,cpp}`, `set_home.h`, `socket_stack.h`, `stash_toml.h`, `warlord_rules.h`.
- They land there because a native check needs an engine-free header and `plugin/common` is on every check's include path.
  Without a written rule, every lane makes the same choice. D5 recommends retiring this two-DLL criterion, so these hits
  are evidence about the folder's real use, not violations the plan would enforce.

## F8. `skill/common.h` per-skill sections (Valid)

- Unchanged: 814 lines, 20 commits in 14 days, about 30 one-skill banner sections.
- 46 skill files include `arena_spots.h`; a symbol grep finds arena use in 3 (A02-02 said 2).
- N4 adds byte-identical DLLs as extra evidence for this split (declarations move, object code does not change).

## F9. Docs placement (Valid)

- `docs/process/next-main-cutover.md` (then in the agents folder; moved by #2864; 2,173 words) is now a finished plan: the cutover closed. It is still listed in `docs/README.md`
  among agent conventions. `docs/process/contributor-qualification.md` is still a runbook in the rules folder.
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
machine (was 44). Housekeeping, not part of this plan (D11).

Cartographer naming after its retirement (#2367) survives in test names and source comments. Disposition: not
planned. Each such test still passes, so each guards something; a name is fixed when its file is next edited, and
only a dangling path (F3) is fixed in W1.

## `skill_functions.cpp` (Implemented)

The 2026-12-02 churn table listed it (45 commits in 14 days). Every one of those commits predates 2026-11-28: #2060
(self-registration) and #2177 (one file per rule) removed the shared list, and the file has had no commit since. The
only leftover is the stale size in `AGENTS.md` (F3).

## N1. Drift is fast (New)

Run against the 2026-12-02 baseline, the ratchet prototype reports 37 new hits in three days and 5 fixed. Not all of
them are violations the plan would keep:

| Rule | 2026-12-02 baseline | Now | New hits | Of which real under the refreshed plan |
|---|---|---|---|---|
| Markdown over 60 KB or a line over 2,000 bytes | 6 | 6 | 0 | 0 |
| Dangling path | 26 | 30 | 4 | 0: all four are scan noise |
| Doc missing from `docs/README.md` | 7 | 9 | 2 | 2 |
| Source or header in a plugin target root | 139 | 153 | 19 | 19 (enforced only after W2, see plan.md) |
| `plugin/common` file with fewer than two DLL users | 15 | 27 | 12 | 0: D5 retires this criterion |

Gross: **21** new violations of rules the plan keeps (19 root files, 2 unindexed docs). Five root files were removed in
the same days, so the net increase is **16** (14 root files, 2 unindexed docs). Separately, 12 `plugin/common` files
show the old two-DLL rule never held. New root files: `core-rules/` `character_time`, `chat_commands`, `lan_identity`,
`lan_progress`, `lod_records`, `player_persistence`, `set_home`; `core-ui/` `legacy_cel_cache`, `legacy_point_buttons`;
`core-events/` `altar_page`.

What the first W3 PR would have prevented in these three days: the 2 unindexed docs, and any new oversized doc or
real dangling path. The 19 root files would only be blocked once W2 gives lanes a folder that needs no CMake edit.

## N2. `item_rules.cpp` is the next shared list (New)

`InstallItemRules` in `plugin/core-rules/item_rules.cpp` calls every item rule's installer in turn; 37 commits in 14
days, 9 in the last 7 (#2689, #2694, #2717, #1866 among them). `AGENTS.md` already says item rules live in
`plugin/core-rules/item/`, but each one still edits this file.

The `PD2R_RULE` registry cannot simply be reused. `core-rules/plugin.cpp` installs separate parts in order
(`skills`, then `arena`, then `items`), each behind its own off switch, and `InstallSkillFunctions` installs every
`PD2R_RULE` entry inside the `skills` part. Item entries added there would install in the skills phase, under the
skills switch. `InstallItemRules` also does shared setup first (thread and data-table services, the report builder)
and keeps coupled steps together (the curse hook before the boss-curse hook). A fix needs an item-phase registry
that `InstallItemRules` consumes after its setup, with coupled steps registered as one entry (plan.md, W11).

## Retained candidate: `g_bossCurseOriginal` (Valid, retained)

The 2026-12-02 removal list kept it "until the hook contract is checked". It is still write-only: defined in
`item/curses.cpp` ("never called"), declared in `item/shared.h`, written as the trampoline out-parameter in
`item_rules.cpp`. Disposition: retain. The hook API needs somewhere to write the original; W11 carries it unchanged.

## N3. Toolkit finder fails in Orchestrator worktrees (New)

The `AGENTS.md` one-liner that prints the toolkit path relies on `D2R_TOOLKIT` or a `d2rAI-toolkit` folder up the tree.
Orchestrator lane worktrees live outside the repository tree, so without `D2R_TOOLKIT` it raises
`d2rAI-toolkit not found`. Every lane that follows the rule spends a few calls rediscovering the toolkit. Pinned toolkit
worktrees already exist in the shared cache. Fix: the lane environment sets `D2R_TOOLKIT`, and `AGENTS.md` says so in one line.

## N4. Reproducible DLLs (New, enabler)

#2537 closed on 2026-12-03 via #2746: two fresh checkouts build byte-identical DLLs. The 2026-12-02 plan ruled out byte
comparison because builds were not reproducible. Now a behaviour-neutral refactor (W2 after a reorder step, W7, W9) can
add a DLL hash comparison to its evidence. It does not replace the standing CTests, `unit`, `table-diff` or the brief
game check that `AGENTS.md` requires for code changes.

## N5. Loader 1.4.0 research tree (New, preference)

`docs/research/loader-1.4.0/`: 37 files, about 1 MB, including CSV/TSV extracts and five analysis scripts; 24 of its
docs are not in `docs/README.md`. The migration is closed (#2673, #2675). Agents that grep `docs/` hit it often.
One index line pointing at its README is enough; moving it is churn.

## N6. CI time is not a bottleneck (New, justified)

Successful runs on `next`, last 40: `tests` median 146 s (max 230 s), `gate` median 22 s. Native checks run in about 2 s.
No package targets CI speed; context size and shared-file conflicts cost more lane time than CI does.

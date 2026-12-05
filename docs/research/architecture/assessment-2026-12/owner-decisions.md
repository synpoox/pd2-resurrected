# Owner decisions

Every open question from the 2026-12-02 assessment and this refresh, in one place. Nothing below has started. Each
decision names a recommendation; "approve" means a lane may open the issue and PR for it. Package details are in
[plan.md](plan.md); evidence is in [findings.md](findings.md).

## Summary

| # | Decision | Recommendation |
|---|---|---|
| D1 | Principle and package order | Approve; restructuring takes at most one lane |
| D2 | W2 window for `plugin/CMakeLists.txt` | Take it now: no PR is open; W2a then W2b |
| D3 | W5: toolkit folder reader for the deviation list | Approve, after W4 has proved the split script |
| D4 | Ratchet thresholds and scope | 60 KB, 2,000 bytes; target-root rule only after W2 |
| D5 | What `plugin/common/` means | Redefine as engine-free, host-checkable code with an owner line |
| D6 | W11: item rules self-register | Approve after W2 |
| D7 | Docs placement | Move the two `docs/agents/` runbooks; no other folder moves |
| D8 | W9 and W8 | W9 after W2; W8 after W11 with a PD2R registrar first |
| D9 | W6 and W7 | W6 yes (unblocked); W7 decline |
| D10 | Toolkit path in Orchestrator lanes | Set `D2R_TOOLKIT` in the lane environment |
| D11 | Branch and worktree prune | A separate housekeeping lane |
| D12 | Tracking issues | One epic and one issue per approved package, filed after D1 |

## D1. Principle and package order

Recommendation: approve "a new feature is a new file and edits nothing shared", and the order W3, W1, W2, W4, W11, W5,
W6, then W9 and W8.

- For: the four busiest files (three ledgers and the CMake file) took 93 to 104 commits each in 14 days and are the
  main source of rebase conflicts and large reads. `changelog.d/` and `core-rules/skill/` show the pattern works here.
- Against: about ten PRs over two to three weeks; each lane that splits a shared file needs a quiet window on it.
- Cap: one restructuring lane while remediation is active; remediation always wins a conflict.

## D2. W2 window

Recommendation: run W2 now, as two back-to-back PRs (W2a sort the hand lists; W2b globs and one check loop).

- For: no PR is open at `97b356d0`. Every plugin PR edits this file today (75 commits in 14 days). The prototype builds
  all four DLLs and passes 43 of 43 CTests at `97b356d0`.
- Against: W2a needs one brief game check (link order changes once). W2b has none if its DLLs are byte-identical to W2a's.
- Alternative: one PR with the globs and a game check, no byte proof. Cheaper by one PR, weaker proof.

## D3. W5 toolkit change

Recommendation: approve a toolkit PR that lets `deviations()` and `tools/check_deviations.py` read a folder of section
files (sorted order), then a pin bump, then the PD2R split. Schedule it after W4, so the split script is already proven.

- For: `docs/deviations.md` is the busiest PD2R file after `core-rules.md` (93 commits in 14 days, 284 KB, +17 KB in three days).
- Against: it is the gate input; it needs a toolkit PR and a pin bump, and the proof is an identical `table-diff` report.
- Alternative: split everything except the Gate patterns table (112 KB), which stays one file the gate reads. No
  toolkit change; the file stays above the cap.

## D4. Ratchet thresholds and scope

Recommendation: 60 KB per Markdown file, 2,000 bytes per line; `CHANGELOG.md` and the gate-pattern table exempt;
`docs/research/` exempt from the dangling-path rule; the target-root rule frozen in the baseline but enforced only after W2.

- For: 60 KB is roughly 15,000 tokens, one comfortable read. The 37 violations added in three days (N1) show a written
  rule alone does not hold.
- Against: one test and one baseline file to maintain; a lane that adds a violation must fix it or argue it into the baseline.
- Alternative caps: 100 KB (fewer splits later, double the read) or 40 KB (more section files).

## D5. What `plugin/common/` means

The 2026-12-02 rule ("shared by two or more DLLs") is broken by 27 of 41 headers, 12 of them added in three days.

| Option | Cost | Effect |
|---|---|---|
| a. Enforce two-or-more DLLs | move 27 headers; add target folders to check include paths | `common/` small and true to its name |
| b. **Redefine (recommended):** engine-free code a host check can include; its first line names the DLL(s) using it | one comment line per header; no moves | matches what every lane already does; ownership is greppable |
| c. Leave undocumented | none | drift continues; agents guess |

Trade-off of b: `common/` keeps growing as a mixed folder. A later per-DLL subfolder (`common/<dll>/`) is possible
without changing the rule.

## D6. W11: item rules self-register

Recommendation: approve after W2. Each `core-rules/item/*.cpp` registers its installer through the existing
`PD2R_RULE` registry; `InstallItemRules` stops naming them.

- For: `item_rules.cpp` is now the most-edited plugin list after the CMake file (37 commits in 14 days, 9 in the last
  7). No toolkit change: the registry is PD2R's own and already in the DLL.
- Against: a code change with one brief game check; install order must be pinned by order numbers equal to today's order.

## D7. Docs placement

Recommendation: move `docs/agents/next-main-cutover.md` (finished: #2449, #2450 closed) and
`docs/agents/contributor-qualification.md` (a runbook) to `docs/process/`, with their references, inside W1.
Do not fold `docs/testing/` or `docs/cartographer/`: fix their stale lines in place.

- For: `docs/agents/` then holds only standing rules an agent loads.
- Against: two moves; docs were already reorganized twice (#1283, #2199), so nothing more.

## D8. W9 and W8

Recommendation: W9 (split `skill/common.h`, drop unused `arena_spots.h` includes) after W2; its proof is byte-identical
DLLs, now possible (#2537). W8 (one registrar for all parts) after W11, as a PD2R header that generalizes
`skill/registry.h`; upstream it to toolkit `shared/plugin-common` once it has run for a release.

- For W9: 84 files include an 814-line header; a skill lane reads its rule file instead.
- Against W8: the largest change in the plan, install order across three DLLs, one game check per DLL.
  Upstreaming first (the 2026-12-02 order) blocks it on a toolkit PR; the PD2R-first order breaks the
  "reusable logic goes to the toolkit" rule for one release.

## D9. W6 and W7

Recommendation: W6 yes, W7 decline.

- W6: five release-note files are written twice; the cutover that blocked it is done. Small, one tool and its test.
- W7: moving 23 `core-events` files is churn in an active area; the W3 root rule stops the root growing, which is most of the benefit.

## D10. Toolkit path in Orchestrator lanes

Recommendation: the Orchestrator project environment sets `D2R_TOOLKIT` to the toolkit checkout (`plugin/build.ps1`
already points a lane at the pinned worktree from there), and `AGENTS.md` gains one line saying so (W1).

- For: lane worktrees sit outside the repository tree, so the `AGENTS.md` finder one-liner fails there (N3).
- Against: one machine-level setting the owner maintains; contributors are unaffected.

## D11. Branches and worktrees

116 remote branches (50 `pr/*`, 28 `review/*`) and 54 worktrees. Recommendation: one housekeeping lane, outside this
plan, that deletes merged branches and removes finished worktrees with the toolkit remover.

## D12. Tracking issues

Recommendation: after D1, one lane files an epic and one issue per approved package (drafts in the 2026-12-02 epic, to
be refreshed with this plan's numbers), with `ready-for-agent` only on approved ones. Until then the tracking issue for
this assessment is the only one.

## Implementation sequence

| Step | Packages | Runs beside remediation | Gate to the next step |
|---|---|---|---|
| 1 | W3, then W1 (includes D7 and D10 text) | yes: docs and one test | ratchet green in `unit` |
| 2 | W2a, then W2b | while no plugin PR is open | 42 checks, game check on W2a, W2b byte-identical |
| 3 | W4 | yes, on a declared merge day | row counts match; pointers in place |
| 4 | W11 | not beside an open item-rule PR | `installs` report matches; game check |
| 5 | toolkit folder reader, pin bump, then W5 | yes, toolkit first | identical `table-diff` report |
| 6 | W6 | yes | release tests |
| 7 | W9, then W8 | one at a time, not beside a PR on the same DLL | byte-identical (W9); logs and game checks (W8) |
| any | W10 items | with the package that needs each | pin bump merged |

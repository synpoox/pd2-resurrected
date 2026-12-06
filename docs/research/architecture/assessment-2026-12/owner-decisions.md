# Owner decisions

Every open question from the 2026-12-02 assessment and this refresh, in one place. Nothing below has started. Each
decision names a recommendation. The owner answers on #2856. One filing rule (D12): a package's issue is filed, with
`ready-for-agent`, once the owner has approved D1 and that package's own decision there; other decisions may stay open. Package details are in [plan.md](plan.md); evidence is in
[findings.md](findings.md).

## Summary

| # | Decision | Recommendation |
|---|---|---|
| D1 | Principle and package order | Approve; restructuring takes at most one lane |
| D2 | W2 window for `plugin/CMakeLists.txt` | Next day with no open plugin PR (true on 2026-12-05); W2a then W2b |
| D3 | W5: toolkit folder reader for the deviation list | Approve, after W4 has proved the split script |
| D4 | Ratchet thresholds and scope | 60 KB, 2,000 bytes; root rule only after W2 |
| D5 | What `plugin/common/` means | Redefine as engine-free, host-checkable code; owner line on new files |
| D6 | W11: item rules in an item-phase registry | Approve after W2 |
| D7 | Docs placement | Move the two `docs/agents/` runbooks; no other folder moves |
| D8 | W9 and W8 | W9 after W2; W8 after W11, PD2R-first; both wait for the plugin queue or a window |
| D9 | W6 and W7 | W6 yes (unblocked); W7 decline |
| D10 | Toolkit path in Orchestrator lanes | Set `D2R_TOOLKIT` in the lane environment |
| D11 | Branch and worktree prune | A separate housekeeping lane that honors every kept ref |
| D12 | Tracking issues | A package is filed once D1 and its own decision are approved |

## D1. Principle and package order

Recommendation: approve "a new feature is a new file and edits nothing shared", and the order W3, W1, W2, W4, W11, W5,
W6, then W9 and W8.

- For: the four busiest files (three ledgers and the CMake file) took 75 to 104 commits each in 14 days and are the
  main source of rebase conflicts and large reads. `changelog.d/` and `core-rules/skill/` show the pattern works here.
- Against: about a dozen PRs over two to three weeks; each lane that splits a shared file needs a quiet window on it.
- Cap: one restructuring lane while remediation is active; remediation always wins a conflict.

## D2. W2 window

Recommendation: run W2 as two back-to-back PRs (W2a reorder the hand lists into glob order; W2b globs and one check
loop) on a day with no open plugin PR. On 2026-12-05 the only open PR, #2855, touches data and tests only, so the
window existed; it must be re-checked the day W2a starts.

- For: every plugin PR edits this file today (75 commits in 14 days). The prototype builds all four DLLs and passes
  43 of 43 CTests at `97b356d0`.
- Against: two PRs, each with the standing brief game check. W2b's byte identity with W2a is extra evidence, not a waiver.
- Scope: a new source in a globbed folder edits nothing; a new feature folder still adds one glob pattern, unless the
  owner prefers `GLOB_RECURSE` per target (not prototyped; needs a one-target-per-file safeguard).
- Alternative: one PR with globs and a game check, no byte comparison. One PR fewer, weaker evidence.

## D3. W5 toolkit change

Recommendation: approve a toolkit PR that lets `deviations()` and `tools/check_deviations.py` read a folder of section
files (sorted order), then a pin bump, then the PD2R split. Schedule it after W4, so the split script is proven.

- For: `docs/deviations.md` is the second-busiest PD2R file (93 commits in 14 days, 283 KB, +17 KB in three days).
- Against: it is the gate input; it needs a toolkit PR and a pin bump, and the proof is an identical `table-diff` report.
- Alternative: split everything except the Gate patterns table (112 KB), which stays one file the gate reads. No
  toolkit change; that file stays above the cap.

## D4. Ratchet thresholds and scope

Recommendation: 60 KB per Markdown file (Git blob bytes), 2,000 bytes per line; `CHANGELOG.md` and the gate-pattern
table exempt; `docs/research/` exempt from the dangling-path rule. The first W3 PR enforces size, real dangling paths
and the docs index; the target-root rule is enforced after W2 for globbed roots only; the `plugin/common` rule follows D5.

- For: 60 KB is roughly 15,000 tokens, one comfortable read. 21 new violations of the kept rules in three days (net +16, N1)
  show a written rule alone does not hold.
- Against: one test and one baseline file to maintain; a lane that adds a violation must fix it or argue it into the baseline.
- Alternative caps: 100 KB (fewer splits later, double the read) or 40 KB (more section files).

## D5. What `plugin/common/` means

The 2026-12-02 rule ("shared by two or more DLLs") never held: 26 of 41 files have one DLL user today.

| Option | Cost | Effect |
|---|---|---|
| a. Enforce two-or-more DLLs | move 26 headers; add target folders to check include paths | `common/` small and true to its name |
| b. **Redefine (recommended):** engine-free code a host check can include | one comment line per new file | matches what every lane already does; ownership is greppable |
| c. Leave undocumented | none | drift continues; agents guess |

Under b, existing files are grandfathered: each gains its owner line when it is next edited, and the ratchet checks
new files only. Trade-off: `common/` keeps growing as a mixed folder; a later `common/<dll>/` split stays possible.

## D6. W11: item rules in an item-phase registry

Recommendation: approve after W2. Item rules register in their own registry that `InstallItemRules` reads after its
shared setup, inside the `items` part and under its switch. The skill registry is not reused: it installs in the
`skills` part (N2). Coupled steps (curse and boss curse, aura tick and equip callback, the replenish pair) register as
one entry each.

- For: `item_rules.cpp` is the most-edited plugin list after the CMake file (37 commits in 14 days, 9 in the last 7).
  No toolkit change.
- Against: a code change with one brief game check; proof needs three switch combinations and an unchanged report
  and item count (plan.md, W11).
- Alternative: defer W11 and fold it into W8. Fewer PRs; the hottest plugin list stays shared longer.

## D7. Docs placement

Recommendation: move the agents folder's `next-main-cutover.md` (finished: #2449, #2450 closed) and
`contributor-qualification.md` (a runbook) to `docs/process/` (done: #2864), with their references, inside W1.
Do not fold `docs/testing/`, `docs/cartographer/` or `docs/features/core-rules-inventory.md`: fix their stale lines in place.

- For: `docs/agents/` then holds only standing rules an agent loads.
- Against: two moves; docs were already reorganized twice (#1283, #2199), so nothing more.

## D8. W9 and W8

Recommendation:

- W9 (split `skill/common.h`, drop unused `arena_spots.h` includes) after W2. Byte-identical DLLs are extra evidence;
  the standing brief game check stays.
- W8 (one registrar) after W11, on one path: **PD2R first**. Generalize the PD2R registry into one header the three
  DLLs share, one PR per DLL. Upstream it to toolkit `shared/plugin-common` one release later, as a W10 item with its
  own toolkit PR, pin bump and deletion PR.
- Both start only when the ready-for-agent plugin queue is empty or the owner calls a window (the 2026-12-02 condition, kept).

Trade-offs: W9 saves every skill lane a read of an 814-line header that 84 files include. W8 is the largest change in
the plan (install order across three DLLs, one game check per DLL). PD2R-first avoids blocking on a toolkit PR, but
for one release the registrar lives outside the toolkit. The alternative, toolkit-first, keeps that rule but adds a
toolkit PR and a pin bump before any PD2R change.

## D9. W6 and W7

Recommendation: W6 yes, W7 decline.

- W6: five release-note files are written twice; the cutover that blocked it is done. One tool, its test, one
  workflow text and two comments (plan.md, W6).
- W7: moving 23 `core-events` files is churn in an active area; the root rule (after W2) stops the root growing, which
  is most of the benefit. If declined, the W7 rows in the migration map stay as reference only.

## D10. Toolkit path in Orchestrator lanes

Recommendation: the Orchestrator project environment sets `D2R_TOOLKIT` to the toolkit checkout (`plugin/build.ps1`
already points a lane at the pinned worktree from there), and `AGENTS.md` gains one line saying so (W1).

- For: lane worktrees sit outside the repository tree, so the `AGENTS.md` finder one-liner fails there (N3).
- Against: one machine-level setting the owner maintains; contributors are unaffected.

## D11. Branches and worktrees

116 remote branches (50 `pr/*`, 28 `review/*`) and 54 worktrees. Recommendation: one housekeeping lane, outside this
plan, that deletes branches whose PR is merged or closed and removes finished worktrees with the toolkit remover.

It never deletes:

- the protected branches `main` and `next`;
- anything matching `[branches].keep` in `.d2r-project.toml`: `research/*`, `issue-assets`, `handoff/*`, `backup/*`, `pd2-import`;
- `pd2-import` in any case (`AGENTS.md`: never merge, never delete);
- a `research/*` branch whose non-doc files are not on `next` until it is tagged `archive/research/<name>` (`AGENTS.md`);
- a branch with an open PR, or a branch or worktree a running session uses.

The lane posts its delete list before acting. Trade-offs: fewer stale refs for agents to trip over in `git branch -r`
and less disk on the owner machine, against the small risk of removing a ref someone still wanted, which the list
and the keep rules guard. Sequence: its own row below; independent of every package and of any pin bump.

## D12. Tracking issues

Recommendation, one rule: a package's issue is filed once the owner has approved D1 (the principle) and that package's
own decision on #2856. Filing and implementation start from that approval; decisions not yet answered do not block
it. One lane files an epic at the first approval and adds one issue per approved package, refreshing the 2026-12-02
drafts with this plan's numbers and proofs. Approved packages get `ready-for-agent`; declined ones are recorded on
#2856 and not filed.

| Package | Decision that approves it |
|---|---|
| W3 | D1 and D4 |
| W1 | D1, with D7 and D10 for their parts |
| W2 | D1 and D2 |
| W4 | D1 |
| W11 | D1 and D6 |
| W5 | D1 and D3 |
| W6, W7 | D1 and D9 |
| W8, W9 | D1 and D8 |
| W10 items | D1 and the decision of the package each rides with |

- For: issues carry only approved scope; no tracker noise for declined packages; no package waits on an unrelated decision.
- Against: the epic grows as approvals arrive, so its list is never complete up front.

## Implementation sequence

| Step | Packages | Starts when | Gate to the next step |
|---|---|---|---|
| 0 | owner approves D1 and a package's decision on #2856; its issue is filed (D12) | now | that package's issue exists |
| 1 | W3, then W1 (with D7 and D10 text) | its issue is filed | ratchet green in `unit` |
| 2 | W2a, then W2b | its issue is filed, and no open plugin PR that day | 43 CTests, game check each, W2b byte-identical to W2a |
| 3 | W4 | its issue is filed; a declared merge day | row counts match; pointers in place |
| 4 | W11 | its issue is filed; no open item-rule PR | three switch combinations match; game check |
| 5 | toolkit folder reader, pin bump, then W5 | its issue is filed | identical `table-diff` report |
| 6 | W6 | its issue is filed | release tests; game check |
| 7 | W9, then W8 (one DLL per PR) | its issue is filed; plugin queue empty or owner window | per plan.md section 6 |
| any | W10 items | per plan.md W10 table | pin bump merged before each deletion |
| any | D11 housekeeping | owner approves D11 | delete list posted; kept refs untouched |

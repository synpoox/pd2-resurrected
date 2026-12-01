# next/main cutover plan

Audit and runbook for [#2445](https://github.com/synpoox/pd2-resurrected/issues/2445) (epic [#2444](https://github.com/synpoox/pd2-resurrected/issues/2444)).
After cutover, `next` is the default development branch; `main` takes only owner-approved release and hotfix promotions.
Nothing here is live: no branch, ruleset, default-branch or publishing change is made before the owner approves #2449.

## Baseline (2026-12-01)

| Item | Value |
|---|---|
| `origin/main` head | `54d2b0b8` chore(release): prepare PD2R 0.3.1-alpha (#2573) |
| Latest release | `v0.3.1-alpha` = `54d2b0b8` (Latest, published 2026-12-01); `v0.3.0-alpha` = `1804444d`; both are ancestors of main |
| CI on `54d2b0b8` | `table-diff`, `unit`, release `build` and `publish`: all success |
| Open PRs | none |
| Pending on main | `chore/fold-0.3.1-alpha` (changelog fold, no PR yet); 6 `changelog.d/` fragments unreleased |

The cutover baseline is the main head after the 0.3.1 fold merges and lanes drain, re-recorded in #2449 on the day.
`next` is created at exactly that SHA, so both branches start identical and no history is rewritten.

## Current settings (read-only inventory)

| Setting | Now | Cutover impact |
|---|---|---|
| Default branch | `main` | Flip to `next` in #2449 |
| Classic branch protection on `main` | none (404) | none |
| Ruleset `table diff` (27018002) | `~DEFAULT_BRANCH`: no deletion, no force push, required `table-diff` + `unit`; admin role bypass | **Follows the default**: after the flip it guards `next` and `main` loses its required checks. Needs an explicit `main` ruleset first |
| Ruleset `Rule` (26579812) | deletion + non-fast-forward, `include: []` | Targets no branch (inert). Delete or give it real targets |
| Merge methods | squash only; merge commit and rebase off | Release promotion needs merge commits enabled |
| `delete_branch_on_merge` | on | A `next` -> `main` PR must not delete `next`: the `next` deletion rule must exist before the first promotion |
| Remote branches | `main`, `pd2-import` (orphan, keep), 7 `ticket/*`, 2 `fix/*`, 2 `docs/*`, `chore/fold-0.3.1-alpha`, `ticket/2572-release-0.3.1`, `handoff/orchestrator-2026-11-30` | Unmerged ones rebase or retarget onto `next` |
| Local worktrees | ~30, many `prunable` scratch review trees | Prune via toolkit `tools/worktree_remove.ps1`; live lanes rebase onto `origin/next` |

## Audit: what assumes `main`

| File | Assumption | Change | Ticket |
|---|---|---|---|
| `.github/workflows/gate.yml` | `push: branches: [main]`; concurrency group literal `'main'` | dev branch in both | #2446 |
| `.github/workflows/tests.yml` | `push: branches: [main]` | add `next` | #2446 |
| `.github/workflows/gate-control.yml` | comments name main's ruleset | wording only | #2446 |
| `.github/workflows/release.yml` | runs only from `default_branch` | **Must pin to `main` (not the default) before the flip**, or a release could run from `next`; add the promotion trigger | #2448 |
| `.github/workflows/hosted.yml` | dispatch only | none now; required-check activation | #2525 |
| `AGENTS.md` | research findings fold "on main" | "on the development branch" | #2446 |
| `CONTRIBUTING.md` | "branch from `main`" (2x) | `next` | #2446 |
| `docs/agents/game-check.md`, `game-slots.md`, `maintainer.md` | "main" as the integrated branch | `next` where it means development | #2446 |
| `docs/process/maintainer-release.md` | PD2 import "on a ticket branch from main"; release steps on main | import from `next`; release via promotion | #2446 (import), #2447 (prep), #2448 (publish) |
| `tools/prepare_release.py`, `release.toml`, `changelog.d/` fold | prepares and folds on main | release PR prepared on `next`; metadata stays on `next` | #2447 |
| `.github/ISSUE_TEMPLATE/config.yml` | `blob/main/CONTRIBUTING.md` link | keep (stable docs) or `next`: owner call | #2446 |
| `tools/pd2_merge.py` | doc comment: CI scope `main` | pd2r gate sets no scope; wording only | #2446 |
| Toolkit `hooks/stale_branch.sh` (+ test) | SessionStart warns when HEAD lacks `origin/main` | read the project's development branch; false warnings once `main` has promotion merges `next` lacks | #2446 (toolkit side) |
| Toolkit `tools/worktree_remove.ps1` | `-DeleteBranch` checks ancestry of `origin/main` | development branch (falls back to merged-PR check today, so safe but noisy) | #2446 (toolkit side) |
| Toolkit `modkit/lane.py`, `templates/d2r-project.example.toml` | `default_branch` already configurable, default `main` | PD2R sets `next` in its project config; other projects unchanged | #2446 |
| Toolkit `docs/ai-workflow.md`, `README.md` | lanes start from `origin/main`, squash into main | name "the development branch" | #2446 (toolkit side) |
| Toolkit `templates/workflows/{gate,tests,release}.yml` | `branches: [main]`, default-branch release guard | parameterize; keep `main` default | #2446 / #2448 (toolkit side) |
| Toolkit `shared/classic_import/cache.py` | CI scope regex `main\|pr-N` | allow the dev branch scope if PD2R adopts scopes | #2446 (low) |
| Toolkit `tools/check_public.py` | `origin/HEAD` first, then `origin/main` | none: follows the default | - |
| Rulesets, default branch, merge methods | as above | proposals below | #2449, #2525 |
| Launcher feed (`synpoox/resurrected-launcher`) | written by `release.yml` publish via `LAUNCHER_FEED_TOKEN` | no branch reference; only fed from `main` promotions | #2448 |

## Branch model

- Tickets: `ticket/<n>-<slug>` from `origin/next`, squash-merged into `next` (unchanged gates: `table-diff`, `unit`, review, game check).
- Release: #2447 prepares version + changelog fold as a squash PR into `next`; the release PR `next` -> `main` merges
  with a **merge commit** (no squash, no rebase), so `main` gains one merge commit whose tree equals the validated `next` SHA.
- Hotfix: `hotfix/<n>-<slug>` from `main`, PR into `main` (merge commit), then a `main` -> `next` sync PR (merge commit).
- After a promotion, `next` lacks only the promotion merge commit: fast-forward `next` to `main` if it has not moved, else a sync PR.
- `pd2-import` stays an isolated orphan branch; never merged, never deleted.

## Ruleset proposals (owner applies in #2449)

Export first: `gh api repos/synpoox/pd2-resurrected/rulesets/<id> > ruleset-<id>.json` for every ruleset.

1. New ruleset `main release`: include `refs/heads/main`; deletion, non-fast-forward, required `table-diff` + `unit`,
   pull request required, allowed merge method `merge` only; bypass: admin role only.
2. Edit `table diff` (stays `~DEFAULT_BRANCH`, so it covers `next` after the flip): add pull-request rule with allowed
   methods `squash` and `merge` (merge only for sync PRs).
3. Repository: enable merge commits (`allow_merge_commit: true`); the per-branch method rules keep tickets squash-only in practice.
4. Delete or retarget the inert `Rule` ruleset.
5. Fork-PR required checks and exact-SHA trusted validation: #2525, after this cutover.

## Runbook (#2449, one maintenance window)

| Step | Action | Rollback |
|---|---|---|
| 0 | Drain lanes; no PR open (or a retarget list made); record final `origin/main` SHA and its green CI; export rulesets | nothing changed |
| 1 | Merge #2446 (branch-aware CI/docs, still on main) and #2448's `release.yml` pinned to `main` with publishing still off | revert PRs |
| 2 | `git push origin <baseline-sha>:refs/heads/next` | delete `next` (admin bypass); main untouched |
| 3 | Apply ruleset proposal 1 (main), then 3 and 4 | restore exported JSON via `gh api -X PUT`; disable merge commits |
| 4 | Set default branch to `next` (`table diff` now guards `next`) | set default back to `main` |
| 5 | Apply proposal 2; check a dry PR against `next` gets required checks | restore exported JSON |
| 6 | Retarget open PRs: `gh pr edit <n> --base next`; lanes rebase onto `origin/next`; prune stale worktrees with `worktree_remove.ps1` | `gh pr edit <n> --base main` |
| 7 | Verify: ticket PR into `next` publishes nothing; `release.yml` refuses `next`; `main` refuses squash and direct push | steps above |
| 8 | Enable automatic publication (#2448) only after its dry runs pass; first real release is #2450 | turn the trigger off; manual recovery path stays |

Each step is independent and reversible; no step rewrites history on `main` or `next`.

## Owner approvals needed

1. The baseline SHA on cutover day (expected: main after the 0.3.1 fold).
2. Promotion by merge commit and enabling merge commits on the repository.
3. Hotfix flow (merge into `main`, sync PR back to `next`).
4. Ruleset proposals 1-4 and the default-branch flip, in one maintenance window.
5. Whether the issue-form link and public docs links point at `main` (stable) or `next`.
6. Turning on automatic publication after #2448's dry runs.

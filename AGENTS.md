# pd2-resurrected: agent rules

Stable rules only. Details live in the linked files: open one only when the task needs it.
Toolkit paths below are relative to the toolkit checkout: `D2R_TOOLKIT`, else the first `d2rAI-toolkit` folder up the tree.
From the mod root or any worktree, `py -3 -c "import sys, pathlib; sys.path.insert(0, 'tools'); import pd2_table; print(pd2_table.toolkit(pathlib.Path.cwd()))"` prints it.

## Issues and PRs

- Work tracker: GitHub Issues via `gh`. Labels and conventions: `docs/agents/issue-tracker.md`, `docs/agents/triage-labels.md`.
- `ready-for-agent` means approved: run it, even if the text still says "waiting for review".
- Issues are short: goal + "Done when". Scope goes in the lane prompt, not the issue.
- Next lane = oldest open issue.
- A PR body opens with `Closes #<n>` (or `Part of #<n>`). No issue yet: open one first.
- A PD2 bug we fix also gets `pd2-origin` and a row in `docs/pd2/origin-bugs.md`.
- `docs/roadmap.md`'s Issue column links the issue and is never rewritten after a merge (no PR links).
- File side findings as issues (state + bug/enhancement labels, real sub-issue/blocked_by links). Restate owner reports neutrally.
- Controller PRs update `docs/controller.md`; binds mirror PD2 or D2R native binds, never invented.
- Claims: skip any issue assigned to anyone other than the owner (`synpoox`) or labelled `good first issue`/`help wanted` unless the owner hands it out. See `docs/agents/triage-labels.md`.
- Fork PRs: no import, `trusted/pr-<n>` push or dispatch until `py -3 tools/fork_owner_approval.py <n> --sha <reviewed sha>` exits 0 (owner's `owner-approved` label). Agents never add, remove or re-add `owner-approved`. See `docs/agents/fork-validation.md`.
- Default five-label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

## Merge gate

- Every PR: CI `table-diff` and `unit` green on the final head, and MERGEABLE. On a docs-only PR (`.md`, docs, `changelog.d/`,
  but not `docs/deviations.md`) `table-diff` passes in seconds. Owner-side steps: [docs/agents/maintainer.md](docs/agents/maintainer.md).
  Runners offline: run `tools/pd2_diff.py` locally and paste the report for the final commit.
- Order: push, open the PR, then review (Opus) and game check in parallel, then fixes, then squash-merge.
- Data-only edits (tables/JSON in `files/data/`) merge on review + CI. No game check, even if a reviewer asks.
- Any other code change gets one brief game check before merge.
- After merge, delete the branch on the remote and locally.

## Changelog

- Never edit `CHANGELOG.md` in a PR. Add `changelog.d/<issue>-<slug>.md`: one plain sentence, under ~100 chars.
- Format: toolkit `templates/changelog.d/README.md`.

## Branches

- The development branch is the repo's default branch, `[project].default_branch` in `.d2r-project.toml`
  (`main` until the next/main cutover, #2449, then `next`). Ordinary work branches from `origin/<development branch>` and
  targets it; once it is `next`, `main` takes only release and hotfix promotions, and agents never merge into,
  or arm auto-merge on, a PR targeting `main` (promotions are owner-merged only).
- `research/*`: findings fold into `docs/research` on the development branch, then the branch is deleted
  (tag `archive/research/<name>` first if non-doc files stay off it).
- `pd2-import`: orphan branch of raw PD2 imports (ADR 0007). Never merge, never delete.
- Remove a worktree only with toolkit `tools/worktree_remove.ps1` (why: [maintainer.md](docs/agents/maintainer.md)).

## Mod data

- `files/data/` tables are the source (ADR 0007). Edit the table or JSON there; never add a JSON patch.
- `install.ps1 -Data .` installs it. No `generated/` folder in a worktree.
- Fix generated output at its source (generator, `merge/` rule or table) and regenerate in the same PR; never hand-edit it.
- Ids: say whether an id is PD2's or PD2R's (levels: `docs/features/map-system.md`, Level ids). A PR that adds or
  moves ids is covered by a test that reads the committed `files/data/` tables and fails on a collision.
- **D2R JSON keys are case-sensitive.** Key `data/hd/character/monsters.json` by the exact monstats `Id`
  (`hellbovineMap`, not `hellbovinemap`). Lower-case only where D2R's own file does (uniques, sets).
- Glossary: `GLOSSARY.md`. Decisions: `docs/adr/`.
- Shared local builds and extracts (StormLib, CascLib, MXL tools, PD2 MPQ and D2R extracts): `docs/agents/local-tools.md`. Check it before building or extracting.

## Plugin code

- New core-rules rule = one file `plugin/core-rules/skill/<rule>.cpp`: define `Install<Rule>(context, report, reportSize)`,
  end with `PD2R_RULE(Install<Rule>, <next free multiple of 10>)`. No other file changes.
- Item rules live in `plugin/core-rules/item/` and missile functions in `plugin/core-rules/missile/`; each folder's `shared.h`
  holds the names its files share.
- Do not add to `plugin/core-rules/skill_functions.cpp` (360 KB). Never read it whole:
  `grep -n` for the function, then read only that range.
- Use the PluginSDK (toolkit `third_party/PluginSDK`, `include/D2RLPlugin/`) before any native hook.
  Hook D2R code only when no service covers it, and say why in the code. Byte patches go through MutationService.
- New hooks resolve by unique byte signature (toolkit `shared/plugin-common` scanner), never a fixed RVA. Reviewers block fixed RVAs.
- Plugins keep the ADR 0004 image check: on an unknown PE stamp they load, log it, and leave every part off.
- PD2 DLL row ids: look them up by name in `pd2-data/s14-alliance` raw tables, never in merged `files/data` or `pd2-import`.
- Odd or harsh ports read from static code need live PD2 evidence or the owner's OK before merge (#1914).
- No per-event disk logging (it kills FPS): remove or hot-gate test log lines before the PR.

## Maintainer rules (owner machine, game checks, lanes)

Reverse engineering (Ghidra), game checks (slots, level 99 Hell character, pre-approved), lane and model routing, worktree removal and the owner-side merge steps live in [docs/agents/maintainer.md](docs/agents/maintainer.md). Agents follow them; contributors do not need them. Setup for outside contributors: [CONTRIBUTING.md](CONTRIBUTING.md).

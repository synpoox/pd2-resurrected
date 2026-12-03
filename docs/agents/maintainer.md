# Maintainer and agent rules

Rules that need the owner's machine, game slots, runners or AI orchestration. Moved here from `AGENTS.md` (#2526); `AGENTS.md` still points agents at this file. External contributors need none of it: see [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Merge gate (owner side)

- Docs-only PRs (`.md`, docs, `changelog.d/`, but not `docs/deviations.md`): `table-diff` passes at its first step (#2551); they merge like any other PR once `table-diff` and `unit` are green.
- Runners offline: run `tools/pd2_diff.py` locally and paste the report for the final commit.
- Order: push, open the PR, then review (Opus) and game check in parallel, then fixes, then squash-merge.
- After merge, delete the branch on the remote and locally.

## Worktrees and local tools

- Remove a worktree only with toolkit `tools/worktree_remove.ps1`
  (`git worktree remove` / `rm -r` follow the `pd2-data` junction and delete it).
- No `generated/` folder in a worktree; `pd2-data` is the only junction.
- Shared local builds and extracts: [local-tools.md](local-tools.md).
- Release, PD2 import, runners: [../process/maintainer-release.md](../process/maintainer-release.md).

## Reverse engineering

- Ghidra per toolkit `knowledge/engine-re.md`; capstone only for quick byte checks.
- D2R: `C:\ghidra-work\project\D2R.gpr`. PD2: `C:\ghidra-work\pd2-project\PD2.gpr`
  (`ProjectDiablo.dll`, 1.13c `D2Game/D2Client/D2Common.dll`).
- Query: toolkit `tools/ghidra_query.ps1 <Script.java> [-Project PD2 -Program D2Game.dll] <args>`.

## Game checks

Pre-approved: run them without asking. Only when a check is due (see AGENTS.md Merge gate), run the toolkit `d2r-in-game-testing`
skill plus `docs/agents/game-check.md` (this repo's differences). Grep `docs/console-commands.md` and toolkit
`knowledge/cheat-commands.md` for the command you need; don't read them whole.
Toolkit `knowledge/cheat-commands-all.md` holds commands the slim list lacks: never read it whole,
grep it for the one command needed and read only those lines.

Fixed rules:
- Slots: Slot2-5 only. Name the slot every time; never `lock any`.
- Character: level 99 (reuse an existing save), Hell, no mercenary unless the check requires it. Warp with `goto <level>`; prefer console over clicks.
- Stop only after 5 minutes with no progress; then unlock and open a `ready-for-human` issue with the steps left.
- Tooltips and monster name plates are the owner's.
- Report in words. Never commit, push or upload a screenshot, to any branch.

## Lanes (orchestrator)

- Follow the toolkit `d2r-orchestrator` skill.
- Models: implementers Sonnet; reviewers and researchers Opus. Opus implements only significant RE (Ghidra, new hook
  sites, PD2 DLL ports), or a lane after 2 Sonnet runs with zero progress. Serious regression checks run on Opus.
- Hand out only the owner's tickets. Small controller side findings go straight to the lane queue.
- Bugs: root cause from code and the issue first, before any game run.
- Lane prompts are self-contained: goal, files, done-when, these rules by reference. No shared "common" file to re-read.
  Game-check briefs name the slot, the save, the required check and how to trigger it, every command, and the one proof.
- Lanes message main with the PR URL as soon as the PR opens; the reviewer starts then, not at the lane's report.
- Scratch scripts are named `l<issue>_*`; never run another lane's script.
- Lane reports: PR URL, CI state, one line per check result. No logs, diffs or file dumps.

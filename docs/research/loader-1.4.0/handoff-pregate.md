> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

# Loader 1.4.0 pre-gate work: handoff

> Done 2026-12-02: results on #2666. This is history; the current brief is [handoff-gate.md](handoff-gate.md).

For a fresh session. Written 2026-12-02 at the end of the audit. The audit changed no product code; this is the first
implementation step. Everything here merges on the current line (loader 1.3.1-beta). None of it moves PD2R to loader 1.4.0.

## 1. Goal

Two outcomes, nothing else:

1. PD2R is harmless on a loader it does not know: every native part stays off and nothing faults (today: access violation two
   seconds after joining a game on 1.4.0).
2. A game slot on loader 1.4.0-beta can be started, driven and stopped by an agent, so the cutover gate can run later.

Out of scope, do not start: the gate (M-PD-20), the diagnostic build, the stamp change to `0x69a774a9`, ABI 5, the SDK pin
`27491ca`, `decideAura`, companion changes, release notes for the cutover, anything in d2r-tools or the launcher, any upstream
issue or comment.

## 2. Owner decisions on record (2026-12-02)

| Decision (migration-options.md section 7) | Answer |
|---|---|
| 2: pre-gate work | Approved. This handoff. |
| 3 and 13: trust line and which slot is the 1.4.0 target | Approved 2026-12-02: Slot5, test slot only. Do not ask again. |
| 8: companions in the first 1.4.0 release | Yes: ship only what loads cleanly; six dropped as deviations. Cutover work, not yours. |
| 20: releases on 1.3.1 until the cutover | Continue, bug fixes and hotfixes only. No new features, no PD2 parity work. |
| 24: interim notice | Not needed (launcher patch note and Discord cover it). M-PD-01's notice half is dropped. |
| 22: image-check rule | Approved (keep fail-closed, add the loader identity check, stamp per consumer). Cutover work: in pre-gate you only make the existing check fail closed. |
| 5, 10, 11, 14, 18, 21, 23 | Defaults approved 2026-12-02. None is pre-gate work. |
| 12: upstream posts | Done by the audit session (comments on #16 and #20, new issues #22 and #23). Post nothing more. |

## 3. Work items

Full text (goal, done when, evidence IDs) is in [epic.md](epic.md) section 2 under the same IDs. Acceptance lines are in
[epic.md](epic.md) section 4, "Phase 0". The IDs are placeholders, not issue numbers.

| ID | Repository (base branch) | What | Needs a 1.4.0 slot | Blocked by |
|---|---|---|---|---|
| M-TK-02 | d2rAI-toolkit (`main`) | Slot setup refuses a loader change without a flag; slot lock does not copy the harness into a 1.4.0 slot; save tools refuse an unknown version word | no | nothing |
| M-TK-03 | d2rAI-toolkit (`main`) | plugin-common engine access returns "unavailable" at image base 0; thunk helpers write nothing; unit test | no | nothing |
| M-PD-02 | pd2-resurrected (`next`) | The altar page is registered whenever core-events loads | no | nothing |
| M-TK-01 | d2rAI-toolkit (`main`) | `start` recognises the 1.4.0 "Startup complete" line and the 1.3.1 line; `stop` verifies the process is gone; smoke asserts plugin count, crash and monitor reports, exit code | yes (target half) | nothing |
| M-PD-04 | pd2-resurrected (`next`) | Toolkit pin bump to the commit with M-TK-02 and M-TK-03 | no | M-TK-02, M-TK-03 |
| M-PD-05 | pd2-resurrected (`next`) | Native parts stay off and harmless on an unknown image; a failed patch disables its part instead of ending the game. **This is open issue #2614: extend it, do not open a second one** | yes | M-PD-04, M-TK-01 |
| M-PD-21 | pd2-resurrected (`next`) | Name the companion behind exit code `0xC0000409` on 1.4.0 (Bind And Summon, Buff HUD or Pyre Loot Filter). Menu only, one or two starts. No code change expected | yes | M-TK-01 |
| M-TH-01 | d2r-test-harness (`main`) | Pointer and button input without writing into D2RCore. Time box: one day of spike, four days in all. If no route exists: stop, record the runs, tell the owner (the gate then runs with the owner at the controls) | yes | M-TK-01 |

Order: start M-TK-02, M-TK-03, M-PD-02 and the control half of M-TK-01 at once, in parallel lanes. Everything else waits for
the 1.4.0 slot.

## 4. Issues: create these first, and only these

Nothing exists in any tracker yet except #2614. Repo rule: a PR opens with `Closes #<n>`, so the issues come first.

- **One parent issue** in pd2-resurrected: "Loader 1.4.0 pre-gate: PD2R is harmless on an unknown loader and a 1.4.0 slot is
  testable". Body: the goal of section 1, the out-of-scope line, a link to this file. Labels: `enhancement`, `area:qa`. Not
  `ready-for-agent` (nobody works the parent).
- **Children**, short bodies (goal plus "Done when", copied from epic.md), linked to the parent with the sub-issues API
  (`docs/agents/issue-tracker.md`). If a cross-repository link is refused, put `Part of synpoox/pd2-resurrected#<parent>` at the
  top of the child and list it in the parent body.

| ID | Repository | Labels |
|---|---|---|
| M-PD-02 | pd2-resurrected | `bug`, `area:plugin`, `ready-for-agent` |
| M-PD-04 | pd2-resurrected | `enhancement`, `area:plugin`, `blocked` |
| M-PD-05 | pd2-resurrected | existing #2614: keep its labels, make it a child, widen its "Done when" |
| M-PD-21 | pd2-resurrected | `bug`, `area:qa`, `blocked` |
| M-TK-01 | d2rAI-toolkit | `enhancement`, `ready-for-agent` |
| M-TK-02 | d2rAI-toolkit | `bug`, `ready-for-agent` |
| M-TK-03 | d2rAI-toolkit | `bug`, `ready-for-agent` |
| M-TH-01 | d2r-test-harness | `enhancement` |

- Use only labels that exist in each repository. Create no labels. Swap `blocked` for `ready-for-agent` when the blocker
  clears. Add blocker edges with the native dependencies API where both issues are in one repository.
- **Separation from the cutover:** create no gate or cutover issue (M-PD-20, M-TK-04 to 06, M-PD-06 to 17, M-DT, M-LA). They
  get their own parent after the gate passes and the owner decides (decision 21). Every pre-gate title starts with
  "Loader 1.4.0 pre-gate:". Do not reuse the title in epic.md section 1: that one is the cutover epic.

## 5. Rules

- Each repository's `AGENTS.md` and the toolkit `d2r-orchestrator`, `d2r-project-conventions` and `d2r-in-game-testing` skills
  apply. One worktree per branch under `repos\lanes`. Implementers on Sonnet, reviewers on Opus.
- pd2-resurrected PRs target `next`: CI `table-diff` and `unit` green, Opus review, one brief game check for code, then
  squash-merge. Never merge into `main`, never set `owner-approved`, publish no release.
- Engine addresses by signature, never a new fixed RVA. No speculative offsets. Do not weaken or bypass the loader's integrity
  checks. On an unknown image the rule stays: load, log, every part off (ADR 0004).
- Game checks: one game lane at a time, slots only, never the owner's two installs or real saves. Control = Slot4 (1.3.1).
  Starting town only; disposable characters.
- A 1.4.0 slot:
  - How to make Slot5 the target, and how to put it back: [README.md](README.md) checkpoint "end of phase R3" and
    [lanes/r-runtime.md](lanes/r-runtime.md) (slot-state block). Backups: `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1`
    (`restore_slot.ps1 -Slot 5`).
  - It needs `trusted_mods = ["PD2Resurrected"]` in the slot's `d2rloader\config\d2rloader.toml`. **Write it only after the
    owner says yes.** Without it the start stops at a dialog. Approved for Slot5 on 2026-12-02; any other slot needs a new yes.
  - Until M-TK-02 and M-TH-01 land, move `test-harness.dll` out of the slot's `d2rloader\plugins` after every lock; with it the
    game stops (`0xE0D2C001`).
  - Saves written by 1.4.0 are version 6 and loader 1.3.1 refuses them. Work on save copies; restore from the backup before
    the slot goes back to 1.3.1.
  - The off-list file (`core-maps-off.txt`) is a test-slot tool only. It never ships.
- Evidence already gathered: [report.md](report.md) (summary), [lanes/r-runtime.md](lanes/r-runtime.md) (R2-2 join fault, R3-1
  exit fault and harness), [lanes/b1-plugins.md](lanes/b1-plugins.md) (B1-01 to B1-03), [lanes/e-tooling.md](lanes/e-tooling.md)
  (E-03, E-07), toolkit `shared/plugin-common/build_guard.h`. Read the lines an item cites; do not re-audit.
- Message the owner only on a blocker, in one line. Anything for the owner to read goes on a pushed branch with a direct link.

## 6. Done

Every "Phase 0" line in [epic.md](epic.md) section 4 has its evidence (log, screenshot or hash) in the PR or issue, except the
interim notice (dropped). Then: one comment on the parent issue with the results and what the gate still needs, Slot5 state
written down, and stop. Do not start the gate.

## 7. Prompt for the fresh session

```text
You are the orchestrator for the "Loader 1.4.0 pre-gate" work on PD2 Resurrected.

Read first, in this order:
1. docs/research/loader-1.4.0/handoff-pregate.md in pd2-resurrected, branch next (your brief; follow it)
2. epic.md in the same folder: section 2 for the items named in the handoff, section 4 "Phase 0" for acceptance
3. AGENTS.md of pd2-resurrected, d2rAI-toolkit and d2r-test-harness, and the toolkit skills d2r-orchestrator,
   d2r-project-conventions and d2r-in-game-testing

Then:
- Create the parent issue and its children exactly as section 4 of the handoff says (labels, sub-issue links, #2614 reused).
  Create no gate or cutover issue.
- Start M-TK-02, M-TK-03, M-PD-02 and the control half of M-TK-01 in parallel lanes (implementers on Sonnet, reviewers on
  Opus), each in its own worktree from the repository's development branch (`next` for pd2-resurrected, `main` for the others).
- The owner approved trusted_mods for PD2Resurrected in Slot5, the 1.4.0 test slot (2026-12-02). Write the line when you
  set the slot up; do not ask again. Any other slot needs a new yes.
- Follow each repository's merge gate. Never merge into main, never publish a release, never post upstream.
- Finish as section 6 of the handoff says, then stop. Do not start the gate.

Scope limit: fail-closed behaviour and test tooling only. No stamp change, no ABI 5, no SDK pin change, no cutover work.
Message the owner only on a blocker, one line.
```

> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

> **Superseded 2026-12-02 by [handoff-migration.md](handoff-migration.md)** (implementation-first migration; the gate is now acceptance).

# Loader 1.4.0 gate: handoff

The brief for the orchestrator of the cutover gate, M-PD-20 ([#2677](https://github.com/synpoox/pd2-resurrected/issues/2677),
gate parent [#2674](https://github.com/synpoox/pd2-resurrected/issues/2674), epic
[#2673](https://github.com/synpoox/pd2-resurrected/issues/2673)). It follows [handoff-pregate.md](handoff-pregate.md), whose work
is done.

## 1. Goal

Learn, before the branch leaves 1.3.1, whether PD2R with its engine parts on is correct on loader 1.4.0, and hand the owner a gate
report so the owner can decide the cutover (decision 21: on the gate, no date; the go is the owner's).

Pass criteria and the result table: [migration-options.md](migration-options.md) section 6.3 (G-1 to G-8). Item text:
[epic.md](epic.md) section 2, M-PD-20. Wave G in epic.md section 3.

Out of scope: merging any cutover code. The diagnostic build and the ABI 5 probe are throwaway branches, never merged, deleted
after the gate. No release, no pin change on `next`, no stamp change on `next`.

## 2. State at the start (2026-12-02)

Pre-gate parent [#2666](https://github.com/synpoox/pd2-resurrected/issues/2666): every child closed.

| Item | Result |
|---|---|
| M-TK-01 toolkit #381 | `start`, `stop` and exit codes work on 1.4.0 and 1.3.1 |
| M-TK-02 toolkit #382 | slot setup refuses a loader change without `--allow-loader-change`; save tools refuse unknown version words. They refuse version 6 (`0x44520006`, written by 1.4.0) |
| M-TK-03 toolkit #383 | `d2r::Engine` returns nullptr on an unknown image or an unresolved entry |
| M-TH-01 harness #9 | on loader 1.4 or later the harness swaps only the import tables of the game image and the plugins, never D2RCore; clicks reach menu buttons on both loaders. Toolkit #387 (PR #388) copies it into 1.4.x slots again |
| M-PD-02 #2667 | the altar page is registered whenever core-events loads |
| M-PD-04 #2668 | toolkit pin at `069bf25a8fcb` |
| M-PD-05 #2614 | on an unknown image every native part stays off with its reason; the merc gear stop stays (data-loss guard). Test-only off-list word `image` refuses a known image, for control runs |
| M-PD-21 #2669 | the exit code `0xC0000409` at close is Bind And Summon, on 1.4.0 and 1.3.1 alike, no dialog; saves complete with the parts off (#2672 check A); G-4 and G-8 re-check them with the parts on |

Phase 0 acceptance (epic section 4): all recorded in the PRs above. One deviation: the control smoke does not exit cleanly, because
of Bind And Summon (#2669), on 1.3.1 as before. No PD2R release was made for phase 0 (the owner releases).

## 3. Slots

| Slot | Loader | Role | Notes |
|---|---|---|---|
| Slot5 | 1.4.0-beta | gate target | `trusted_mods` at line 301 of `d2rloader\config\d2rloader.toml`; `test-harness.dll` (#10 build) in `d2rloader\plugins`; backup `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (untouched); PR-run backups in `backups\pd2672`; saves version 6 |
| Slot3 | 1.4.0-beta | second 1.4.0 slot (TCP/IP check, parallel lanes) | converted 2026-12-02 with the owner's yes (`setup 3 --allow-loader-change`); trust line at 301; #10 harness; `next` plugins installed without `-Data` (companions not reinstalled); backup `backups\loader140-Slot3-1.3.1` with `restore_slot.ps1`; testsor save now version 6 |
| Slot4 | 1.3.1 | control | keep on 1.3.1 until the cutover |
| Slot2 | 1.3.1 | hotfixes on the 1.3.1 line (decision 20) | |

- Shared harness `C:\D2RTestSlots\harness\test-harness.dll` is the d2r-test-harness #10 build; the old one is in
  `backups\harness-pre10`. Slot2 and Slot4 still hold older copies, harmless on 1.3.1; replace them before a slot moves to 1.4.0.
- Config: `MODKIT_TESTING_CONFIG=C:\D2RTestSlots\modkit-testing-pd2.toml`, `MODKIT_PROJECT=pd2-resurrected`. Lock with `--wait 0`.
- The owner approved more PD2R slots on 1.4.0, each with the trust line (decision 13). Keep one 1.3.1 control.
- The off list (`<id>-off.txt`, word `image`, or part words) is a test-slot tool only.

## 4. How to run the gate

Order (epic section 3, wave G), one game lane at a time per slot:

1. Diagnostic build on a throwaway branch from `next`: expected stamp `0x69a774a9`, addresses re-found by signature (no new fixed
   RVA), parts on. Then G-1 to G-3 on Slot5, the same steps on Slot4.
2. ABI 5 probe on its own throwaway branch (SDK `27491ca` in a scratch pin): G-7.
3. G-4 to G-6 and G-8, paired with the control. G-4 compares saves: the toolkit save tools refuse version 6, so either compare by
   inspection in game (as 6.3 allows) or extend the tools as a separate toolkit issue first.
4. Beside the gate, on branches that do not merge: the code of M-TK-04 (toolkit #389) and M-TK-05 (toolkit #390).

Then write the gate report, name the result row of the 6.3 result table, and post it on #2677 with a link for the owner.

## 5. Rules

- Each repository's `AGENTS.md` and the toolkit skills `d2r-orchestrator`, `d2r-project-conventions` and `d2r-in-game-testing`.
  One worktree per branch under `repos\lanes`. Implementers on Sonnet; research, gate runs and reviews on Opus.
- Nothing from the gate merges into `next`. Toolkit and harness PRs that the gate needs (tooling only, not M-TK-04 or M-TK-05) follow their gate:
  Opus review, green CI, squash into their `main`. Never merge into pd2-resurrected `main`, never set `owner-approved`, publish no
  release, post nothing upstream.
- Do not weaken or bypass the loader's integrity checks. A fault or integrity stop on a PD2R write gets one day to be isolated
  to a part (6.3).
- Game checks: slots only, never the owner's installs or saves; work on save copies. PD2R slots may leave town for the gate's
  checks (G-3 run, G-4 and G-6 maps, G-5 combat); after two or three failed tries out of town, ask the owner in one line. Tooltips and monster name plates are
  the owner's to judge.
- Message the owner only on a blocker, in one line.

## 6. Done

G-1 to G-8 recorded with evidence against the control, the result row named, the gate report on #2677 linked for the owner, the
diagnostic and probe branches deleted (their records kept), slot state written down. Then stop: the cutover waits for decision 21.

## 7. Prompt for the fresh session

```text
You are the orchestrator for the "Loader 1.4.0 gate" (M-PD-20, #2677) on PD2 Resurrected.

Read first, in this order:
1. docs/research/loader-1.4.0/handoff-gate.md in pd2-resurrected, branch next (your brief; follow it)
2. migration-options.md section 6.3 (G-1 to G-8 and the result table), and epic.md section 2 (M-PD-20, M-TK-04, M-TK-05) and
   section 3 (wave G)
3. AGENTS.md of pd2-resurrected, d2rAI-toolkit and d2r-test-harness, and the toolkit skills d2r-orchestrator,
   d2r-project-conventions and d2r-in-game-testing

Then:
- Build the diagnostic build and the ABI 5 probe on throwaway branches; run G-1 to G-3, then G-7, then G-4 to G-6 and G-8 on
  Slot5 (1.4.0) against Slot4 (1.3.1 control). Slot3 is a second 1.4.0 slot. One game lane per slot at a time.
  PD2R slots may leave town for the gate's checks; after two or three failed tries out of town, ask the owner in one line.
- Beside it, write the code of M-TK-04 and M-TK-05 on branches that do not merge.
- Research, gate runs and reviews on Opus; implementers on Sonnet.
- Nothing from the gate merges into next. Never merge into pd2-resurrected main, never publish a release, never post upstream.
- Finish as section 6 of the handoff says: gate report on #2677 for the owner, then stop. The cutover waits for decision 21.

Message the owner only on a blocker, one line.
```

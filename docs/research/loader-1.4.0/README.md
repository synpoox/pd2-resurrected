# D2RLoader 1.4.0-beta compatibility audit: handoff

## Current scope (2026-12-03)

The game build is the same as on loader 1.3.1 and the fixed RVAs are identical, so the migration keeps the old fixed RVAs ([#2703](https://github.com/synpoox/pd2-resurrected/pull/2703)): the image gate sets imageBase once it accepts the pinned image plus any loader 1.4.x. Dropped: the gate, decision 21, converting addresses to signatures (that is #1080, separate), the engine-uses checker and per-part game checks. A port is proven by the console log showing every part installed with no fault. The parts still off and their issues are listed in [#2689](https://github.com/synpoox/pd2-resurrected/issues/2689); the epic is [#2680](https://github.com/synpoox/pd2-resurrected/issues/2680). The documents below that describe the dropped plan are kept as a record.


Audit only: no production fixes, no merges, no releases. Started 2026-12-02. Branch `research/loader-1.4.0-audit`
(same branch name in d2r-tools and d2rAI-toolkit worktrees). Lanes write only their own files; the orchestrator commits.

## Environments (fingerprint)

| Role | Loader (D2RCore.dll / D2RLoader.exe) | D2R.exe | Where |
|---|---|---|---|
| Target | 1.4.0-beta (2026-12-01) | 3.4.95032 | owner's main game copy (read-only for this audit) |
| Baseline | 1.3.1-beta (2026-09-23) | 3.3.93847 | second game copy (read-only for this audit) |
| Control slots | 1.3.1-beta | 3.4.95032 | game slots 2-11 (same game build as the target: the clean loader control) |

SDK: toolkit `third_party/PluginSDK` is pinned at `03a5af9` (v0.3.0+5, 2026-10-14). Upstream head is `27491ca`
(2026-12-01, ABI 5). Reference clone: `repos/lanes/PluginSDK-upstream`.

Revisions audited: pd2-resurrected `next` 562385d9 (toolkit pin 1c5ae85), d2r-tools `main` ac4b552b, d2rAI-toolkit `main` 1c5ae85.

## Lane register

| Lane | Scope | Evidence file | Status |
|---|---|---|---|
| A1 | Upstream SDK diff, ABI 5, changelog | [change-index.md](change-index.md) (SDK part) | done (static: ABI 4 plugins are layout-compatible with 1.4.0; open questions Q1-Q11 in the file) |
| A2 | Loader binary diff (D2RCore, D2RLoader, loader folder) | [lanes/a2-binary.md](lanes/a2-binary.md) | done static (CI-BIN-01..14; loader-owned site table a2-loader-owned-131.tsv; 1.4.0 RVAs need lane R image dump; scripts in scripts/) |
| B1 | PD2R plugins: core-events, core-ui, settings-host, placements, common, companions manifest | [lanes/b1-plugins.md](lanes/b1-plugins.md) | done static + compile (B1-01..; builds and 34/34 tests pass at pin and HEAD; runtime requests pending) |
| B2 | PD2R core-rules (all rules, hooks, patches) | [lanes/b2-core-rules.md](lanes/b2-core-rules.md) | done static (B2-01..B2-09, 5 CSV inventories; not yet mapped to A2/B1 IDs; runtime requests R1-R4 pending) |
| B3 | PD2R data, softcode, strings, assets, config, install layout | [lanes/b3-data.md](lanes/b3-data.md) | done static + offline (B3-01..B3-07; not mapped to A2 IDs; runtime requests pending) |
| C | d2r-tools plugins and companion tools | d2r-tools `docs/reverse-engineering/loader-1.4.0/` + [lanes/c-companions.md](lanes/c-companions.md) | done static + compile (C-01..; all 11 build at pin and HEAD; runtime requests RR-01..RR-08 pending) |
| D | Saves, custom pages, stash, TCP/IP, compatibility checks | [lanes/d-saves-mp.md](lanes/d-saves-mp.md) | done static (D-01..D-12; runtime requests R-D1..R-D5 pending in lane R) |
| E | Toolkit, test harness, plugin template, packaging, launcher, CI | toolkit `knowledge/` + [lanes/e-tooling.md](lanes/e-tooling.md) | done static + offline (E-01..E-12; toolkit tests 1151 pass; template builds at pin and HEAD; runtime requests pending) |
| R | Runtime differential (one game lane at a time) | [lanes/r-runtime.md](lanes/r-runtime.md) | done: phases R1 to R3. PD2R plugins ran on 1.4.0 (image guard, join fault, one-way saves, ABI probes, exit-fault bisect); feature sweep blocked by the harness (R-BLOCK-2); Slot5 back on 1.3.1, unlocked |
| V | Independent reviewers | [lanes/v-review-1.md](lanes/v-review-1.md), [lanes/v-review-2.md](lanes/v-review-2.md), [lanes/v-review-3.md](lanes/v-review-3.md) | done (three reviews; v-review-3 covers the decision documents; corrections are authoritative where they cite sources) |
| C2 | Third-party companions PD2R ships (gap found by review 2) | [lanes/c2-third-party-companions.md](lanes/c2-third-party-companions.md) | done static + log evidence (C2-01..C2-09; 11 companions classified; runtime requests RR-C2-01..09 pending) |
| U | Remediation by approach, upstream SDK capability gaps (drafts only, nothing submitted) | [remediation-classes.md](remediation-classes.md), [upstream-requests.md](upstream-requests.md) | done: revision U3 (reconciled with the upstream tracker, owner policy and third review applied; nothing posted) |
| M | Migration feasibility: stay on 1.3.1 / migrate now / staged / defer (owner asked 2026-12-02; no assumption that 1.4.0 support is right) | [migration-options.md](migration-options.md), [epic.md](epic.md) | done: revision M3 (single-loader gated cutover per owner policy 2026-12-02; owner decisions listed in the file) |

## Central files

- [change-index.md](change-index.md): loader/SDK technical change index (Lane A owns; all lanes read).
- [matrix.md](matrix.md): compatibility matrix (orchestrator consolidates).
- [findings.md](findings.md): shared findings index, one line each with evidence link.
- [report.md](report.md): consolidated report, remediation epic, execution order.

## Checkpoints

- 2026-12-02: fingerprint done, worktrees made, lanes started.
- 2026-12-02 lane R: Slot4 (control, loader 1.3.1) and Slot5 (target, to be swapped to 1.4.0) locked by `loader140-R`. Backups
  `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (loader files, config, data, saves, plugins) and `loader140-Slot4-1.3.1` (saves,
  plugins). Put Slot5 back on 1.3.1: `powershell -ExecutionPolicy Bypass -File C:\D2RTestSlots\backups\loader140-Slot5-1.3.1\restore_slot.ps1 -Slot 5`
  (game closed, lock held). Details and current state: [lanes/r-runtime.md](lanes/r-runtime.md).
- 2026-12-02 lane R, end of phase R1: Slot5 is on loader **1.4.0-beta** (same PD2R build as Slot4, plugins in place, `trusted_mods`
  empty so a start shows the trust prompt, `test-harness.dll` kept out of the slot in the backup folder's `staged-out\`). Slot4 is
  on 1.3.1, saves restored, lock released. Slot5 stays locked by `loader140-R`; no game is running. Slot11 was on 1.4.0 for one run and is restored to 1.3.1 and
  unlocked (backup `loader140-Slot11-1.3.1`). Open blockers R-BLOCK-1 (trust decision for Slot5) and R-BLOCK-2 (test harness and
  `start` do not work on 1.4.0) are in the lane file.
- 2026-12-02: owner approved the trust line for the test slot; `trusted_mods = ["PD2Resurrected"]` written to Slot5's loader config; lane R phase 2 running (plugins on 1.4.0).
- 2026-12-02 lane R, end of phase R2: Slot5 **stays on loader 1.4.0-beta with the trust line**, harness plugin still out, test saves
  of Slot4 and Slot5 restored from their backups, probe plugins and the off-list file removed, no game running, **both locks
  released**. Slot5 is not usable for normal checks until restored (`restore_slot.ps1 -Slot 5`) or the harness works on 1.4.0.
  Results (R2-1 to R2-8) in lanes/r-runtime.md: menu reached with all 17 plugins; join fault B1-01 confirmed; saves are one-way
  (1.3.1 hides a 1.4.0-saved character and rejects the 1.4.0-saved shared stash for every character); ABI 4 plugins can query
  the new services on 1.4.0.
- 2026-12-02 lane R, end of phase R3: **Slot5 is back on loader 1.3.1** (`restore_slot.ps1 -Slot 5`, files, config, plugins with
  the harness and saves equal the backup, one harness start passed, lock released); the trust line went with the restored config.
  To make it a 1.4.0 target again: lock it, copy the target install's `D2RLoader.exe` (also as `D2RLoader-s5.exe`), `D2RCore.dll`
  and `d2rloader.mpq` over the slot's, move `test-harness.dll` out of `d2rloader\plugins` (again after every new lock), start once
  so 1.4.0 migrates the config, then the `trusted_mods` line **needs the owner's approval again**. Exit code `0xC0000409` on
  close (R2-EXIT-1) is not from the PD2R plugins: it sits in Bind And Summon, Buff HUD or Pyre Loot Filter (R3-1).
- 2026-12-02: owner asked to reconcile upstream-requests.md with issues already filed at the upstream SDK tracker (read-only; nothing posted); lane U running it.
- 2026-12-02: owner policy: PD2R targets one loader version and promises no compatibility across loader or mod versions (alpha). Plan rewritten as a gated clean cutover to 1.4.0 (migration-options.md M3, epic.md); matrix, findings and report updated with runtime phases R2 and R3.
- Owner reading order: [migration-options.md](migration-options.md) (decision), [epic.md](epic.md), [upstream-requests.md](upstream-requests.md), [report.md](report.md). Nothing is filed, merged or sent upstream.
- 2026-12-02: owner answers recorded (decisions 2, 8, 20, 24 settled; 3, 13, 22 and upstream posts open). Pre-gate work is approved; brief and prompt for a fresh session: [handoff-pregate.md](handoff-pregate.md). No issue exists yet in any tracker; the pre-gate session creates its own parent and children, no gate or cutover issue.
- 2026-12-02: owner approved the trust line for Slot5 (decisions 3, 13), the image-check rule (22) and upstream posting (12). Posted: comments on upstream #16 and #20, new upstream issues #22 and #23. Held until a run with the engine parts on: the #14 comment and UR-6.
- 2026-12-02: owner approved the defaults of all remaining open decisions. This folder is folded into the development branch; the one-file evidence branches in d2r-tools (docs/reverse-engineering/loader-1.4.0) and d2rAI-toolkit (knowledge/loader-1.4.0.md) are pushed as research/loader-1.4.0-audit. Next step: the pre-gate session, [handoff-pregate.md](handoff-pregate.md).
- 2026-12-02: pre-gate done (#2666, every child closed). The issue tree for the whole migration exists: epic #2673, gate #2674 (M-PD-20 #2677), cutover #2675, after release #2676. Slot3 is a second 1.4.0 slot. Next step: the gate session, [handoff-gate.md](handoff-gate.md).
- 2026-12-02: owner directive: adoption of 1.4.0-beta at ABI 5 is approved; implementation-first. Decision 21 and the standalone gate are superseded; G-1 to G-8 are acceptance criteria. PRs go to `migration/loader-1.4.0`. Current brief: [handoff-migration.md](handoff-migration.md); [handoff-gate.md](handoff-gate.md) is superseded.

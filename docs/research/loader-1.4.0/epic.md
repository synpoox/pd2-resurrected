> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

# Loader 1.4.0 remediation epic (Lane M, proposal, not filed)

Request `loader140-M`, revision M3 (owner policy of 2026-12-02, third review, runtime phase R3). **A proposal for the owner. No
issue, label, dependency or upstream message has been created.** It only becomes work if the owner chooses a path in
[migration-options.md](migration-options.md) section 7. Root causes are the `RC-nn` rows of
[remediation-classes.md](remediation-classes.md); upstream items are in [upstream-requests.md](upstream-requests.md); review
findings `V3-nn` are in [lanes/v-review-3.md](lanes/v-review-3.md); finding IDs come from the lane files and from lane K's
[matrix.md](matrix.md), [findings.md](findings.md) and [report.md](report.md).

> **Superseded in part, 2026-12-02.** The owner approved adoption of loader 1.4.0-beta at ABI 5 and chose an implementation-first
> migration on `migration/loader-1.4.0`. Text below about a gate, "gate passed", decision 21 or "after the go" is history; G-1 to G-8
> are acceptance criteria. Current brief: [handoff-migration.md](handoff-migration.md).

Evidence labels: **runtime** = seen in a game slot with the audited build (lane R); **log** = a log of another build; **static**;
**third-party**.

## 0. What changed in revision M3

Owner policy: PD2R is in alpha, promises no compatibility between loader versions or between its own versions, and targets exactly
one loader. The epic is now a clean cutover to loader 1.4.0-beta behind a gate.

| Change | Reason |
|---|---|
| Dropped: M-PD-19 (two-loader check set), M-LA-02 (multi-version fixtures), M-LA-03 (launcher save copy) | policy: one loader; one-way saves are a release-note line |
| Merged: M-PD-18 into M-PD-07 and M-PD-11 (old code and entries go at the cutover) | policy: no 1.3.1 line remains after the cutover |
| M-TK-04, M-PD-06, M-DT-04: manifests at ABI 5; no query and size-check helper | policy; 1.3.1 refuses ABI 5 (runtime R2-6), which is now wanted |
| M-TK-05: expected stamp `0x69a774a9`, fail-closed kept, value set per toolkit consumer, plus a loader identity check. The debug-record design is gone | V3-02, V3-03; the stamp lives in a shared toolkit header (static) |
| M-TK-06, M-PD-12, M-LA-01: one loader value, no list | policy |
| M-PD-14, M-PD-15: no second path for 1.3.1. M-PD-17 (boss aura through `decideAura`) is required, not deferred | policy |
| M-PD-05: release condition removed; also blocked by M-TK-01 | policy; V3-13 |
| M-PD-08 is on the critical path and in M-PD-12's blocked-by | V3-11, V3-15 |
| M-PD-20 is the cutover gate: diagnostic build, extended SDK probe, feature sweep | V3: no build with the parts on has run on 1.4.0; V3-04 |
| M-PD-21: separate three companions, not bisect everything | runtime R3-1: the four PD2R plugins alone close cleanly |
| M-TH-01, M-TK-02: slot lock must not copy a harness that stops a 1.4.0 game | runtime R3-1 |
| Acceptance criteria rewritten for a 1.4.0-only release, with the fail-closed check repeated after the guard changes | V3-12 |

IDs are stable from the first version. Dropped and merged IDs stay listed and are not reused.

## 1. Epic statement

**Title (proposed):** Loader 1.4.0: clean cutover of PD2R to loader 1.4.0-beta behind a verification gate.

PD2R, its bundled companions and the test tooling were built and released against D2RLoader 1.3.1-beta on game build 95032.
Under loader 1.4.0-beta the released build starts, turns most engine parts off because its image check compares an identity the
new loader no longer shows, and faults two seconds after joining a game (runtime). No build with the engine parts on has run on
1.4.0: 165 of 226 hook sites and every stash and item rule are unseen there (runtime R2-3). 1.4.0 is the only version the official
installer offers (third-party). This epic makes PD2R harmless on a loader it does not know and makes a 1.4.0 slot testable
(phase 0), proves a build with the parts on in a throwaway run (the gate), then cuts the development branch over to 1.4.0 at
plugin ABI 5 and releases for that loader only (phase 1).

**Done when**

- a PD2R release names loader 1.4.0-beta as its only loader, is built at ABI 5 on SDK pin `27491ca`, and passes the cutover
  acceptance criteria of section 4;
- on a loader or game image PD2R does not know, every native part stays off, nothing faults, no item is removed, and the log
  says why;
- an agent can start, drive, check and stop a 1.4.0 game slot without the owner, or the harness limit is recorded and the gate
  was run with the owner at the controls;
- every deviation from the 1.3.1 behaviour (companions, auras, native option defaults, unresolved addresses) is fixed or listed
  in `docs/deviations.md` with its reason and the owner's approval;
- release metadata, launcher manifest and notes name one loader, and the notes say that saves become one-way.

**Not in this epic:** support for two loaders in one release; save protection for players; rebuilding third-party companions in
house; features that are inert on game build 95032 under both loaders (Cast Triggers #2540, the Buff HUD Blood Golem opt-out);
the multiplayer epic #2127 itself; the trust prompt for players (waits on upstream #19); any change to upstream code.

**Conventions**

- IDs `M-<repo>-nn` are placeholders, not issue numbers. PD = pd2-resurrected, TK = d2rAI-toolkit, TH = d2r-test-harness,
  DT = d2r-tools, LA = launcher.
- Size: S up to 1 day, M 2 to 4, L 5 to 10, XL more. Day figures stay with the RC rows; sizes do not add up exactly.
- Model tier per `docs/agents/maintainer.md`: implementer on the standard tier; the strongest tier does research, reviews,
  serious regression checks, and implements only significant reverse engineering.
- Labels are PD2R's names; the other repositories' label sets were not read.
- Phases: 0 = before the gate, merges on the 1.3.1 line; G = the gate; 1 = the cutover build; 2 = after the release.
- Game checks: one game slot lane at a time; an agent names the slot. "Control" is a 1.3.1 slot, "target" a 1.4.0 slot. No slot is
  on 1.4.0 today; a target slot needs the owner's approval of the trust line (decision 3).
- Status words: required, conditional (on a named result or decision), deferred (with a trigger), optional, merged, dropped.

## 2. Sub-issues by repository

32 active proposals: 27 required, 2 conditional, 1 deferred, 2 optional. Three earlier proposals are dropped and two are merged.

### 2.1 d2rAI-toolkit (7)

**M-TK-01 Start, stop and smoke checks work on loader 1.4.0** (RC-41; R-HARNESS-2, R-PROC-1, E-07, R2-EXIT-1)
Goal: `game_ctl` brings a 1.4.0 slot to the menu, ends it, and reports what really happened.
Done when: `start` recognises the start-up line of loader 1.4.0 ("Startup complete") and still that of 1.3.1 for the control;
`stop` verifies the process is gone and fails loudly otherwise; the smoke check asserts the expected plugin count, reads the 1.4.0
crash and monitor reports, and records the exit code; a start that stops early is retried once and logged (third-party #18);
unit tests cover both start lines.
Needs: phase 0, required; needed by every 1.4.0 check. Labels: `enhancement`, `area:qa`, `ready-for-agent`. Tier: standard.
Game check: yes, target and control. Blocked by: owner decision 3 (a target slot). Size: M. Upstream #20 would replace the line
matching later.

**M-TK-02 Slot and save tools refuse or report what they do not know** (RC-41; E-03, D-09, R2-5, R3-1)
Goal: no tool silently moves a slot to another loader version, edits a save of an unknown version, or stops a 1.4.0 game.
Done when: slot setup stops when the source loader version differs from the slot's unless a flag is given; slot lock does not
copy the harness into a 1.4.0 slot while the harness cannot run there (today that copy ends the game with an integrity stop,
runtime R3-1); save tools refuse a version word they do not list, and it is recorded whether they can read version 6 files (the
gate compares saves with them if they can); tests cover each.
Needs: phase 0, required. Labels: `bug`, `area:qa`, `ready-for-agent`. Tier: standard. Game check: no. Size: S.

**M-TK-03 Shared engine access fails closed when the image is not recognised** (RC-02; runtime R2-2)
Goal: with a zero image base no shared helper computes or calls an engine address.
Done when: every `plugin-common` accessor that adds an offset to the image base returns "unavailable" when the guard refused; the
thunk helpers write nothing; a unit test runs each accessor with the base at zero.
Needs: phase 0, required. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard implementer, strongest tier review.
Game check: no (covered by M-PD-05). Size: S to M.

**M-TK-04 SDK pin at the 1.4.0 line, plugin ABI 5** (RC-13; runtime R2-6; V3-04)
Goal: toolkit plugins build against the SDK that loader 1.4.0 ships and may use its services.
Done when: the SDK submodule points at upstream `27491ca`; built manifests declare ABI 5; the template plugin loads at the menu
on the target, registers one listener and logs that it fired. No query and size-check helper for older loaders is added.
Needs: phase 1, required. Labels: `enhancement`, `area:plugin`. Tier: standard. Game check: yes, brief, target.
Blocked by: M-TK-01 (G-7 is targeted validation, not a blocker). Size: S. Re-pin to the tag when upstream #17 delivers one.

**M-TK-05 Image guard for the 1.4.0 image: stamp per consumer, loader identity check, fail-closed kept** (RC-01; V3-02, V3-03, V3-12; E-10)
Goal: PD2R's parts run on game build 95032 under loader 1.4.0-beta and stay off on anything else, without moving any other
toolkit consumer.
Done when:
- the expected image stamp is a value each consumer sets; the toolkit default is unchanged; PD2R sets `0x69a774a9` with its pin
  bump (the value is the game's own link stamp, static);
- on any other stamp every part stays off and the log says so (the AGENTS.md rule is kept);
- a second check compares the identity of the loaded D2RCore module with a list of accepted values the consumer sets; an unknown
  value turns every part off; the loader version text from the SDK export is logged beside it (decision 22 b; if the owner
  chooses the warning-only form, the check logs and does not turn parts off);
- an address whose expected bytes do not match is not used and turns off only the part that needs it;
- the address cache is keyed on the new identity; tool constants that repeat the old stamp follow the consumer's value;
- tests cover: known stamp, unknown stamp, zero base, unknown D2RCore identity, changed bytes at one site, and a consumer that
  sets nothing (old behaviour).
Needs: phase 1, required. Labels: `enhancement`, `area:plugin`, `owner-review` (decision 22). Tier: strongest (image analysis).
Game check: yes, target. Blocked by: M-TK-03, M-TK-04, M-PD-20, owner decision 22. Size: M to L. Related: #1080. Upstream #16
would later supply the loader identity as a field. Not checked by this audit: the D2RCore stamp values and the version export at
run time; both are read in the gate.

**M-TK-06 Release staging and the downloader name loader 1.4.0-beta** (RC-21; E-01, E-11)
Done when: staging reads the one supported loader version and its identity and fails on an empty key instead of skipping; the
downloader takes the version from the manifest; a test covers the value.
Needs: phase 1, required. Labels: `enhancement`, `area:qa`. Tier: standard. Game check: no. Blocked by: M-TK-05. Size: S.

**M-TK-07 Knowledge and skill text describe loader 1.4.0** (RC-41; E-09)
Done when: the loader facts this audit confirmed at runtime are in `knowledge/` with their evidence label.
Needs: optional. Labels: `area:docs`. Tier: standard. Game check: no. Size: S.

### 2.2 d2r-test-harness (2)

**M-TH-01 Pointer and button input without writing into D2RCore** (RC-40; R-HARNESS-1, CI-BIN-02, R3-1)
Goal: the harness runs in a 1.4.0 game without the loader ending it, and still works on the 1.3.1 control until the cutover.
Done when: a target slot with the harness loaded survives join, five minutes idle and Save and Exit; a scripted click reaches a
menu button on target and control; the harness logs which input route it uses; slot lock with this harness no longer stops a
1.4.0 game (the interim skip of M-TK-02 is removed).
Needs: phase 0, required. Labels: `enhancement`, `area:qa`. Tier: strongest (hook site analysis). Game check: yes, both slots.
Blocked by: M-TK-01. Size: M, high risk. Time box: one day of spike, four days in all. If no route exists: stop, post the draft
comment on upstream #20 after owner approval, and run the gate with the owner at the controls.

**M-TH-02 Harness SDK pin follows the toolkit** (RC-13)
Done when: after the cutover the harness builds against the pin of M-TK-04.
Needs: optional, phase 2. Tier: standard. Blocked by: M-TK-04. Size: S.

### 2.3 pd2-resurrected (18 active; 2 merged, 1 dropped)

Phase 0, on the 1.3.1 release line:

**M-PD-01 Interim notice now, release-note lines at the cutover** (RC-24, RC-25, RC-22; runtime R2-2, R2-5)
Goal: a player knows which loader a release supports and what a newer loader does to saves.
Done when, now: README and the release page say that the current release supports loader 1.3.1-beta only; that on 1.4.0 the
plugins do not work; that "Start without plugins" runs the game without PD2R's rules and converts saves which 1.3.1 then refuses;
that a 1.4.0 release is in work.
Done when, at the cutover: the release notes say that this release needs loader 1.4.0-beta; to update the loader before the mod;
that saves become one-way at the first save; that a trust prompt appears; which companions are not included; that players on
different loader versions cannot join each other.
Needs: phase 0 and phase 1, required. Labels: `area:docs`, `ready-for-agent`. Tier: standard. Game check: no.
Blocked by: owner decision 24 for the notice. Size: S.

**M-PD-02 The altar page is registered whenever core-events loads** (RC-09; D-02)
Goal: an item stored on the custom page survives a session in which the part is off.
Done when: page registration no longer depends on the part gate; with the part forced off in a control slot the stored item is
still there after load, save and reload; a unit test covers the registration path.
Needs: phase 0, required. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard. Game check: yes, control slot.
Size: S.

**M-PD-03** merged into M-PD-11.

**M-PD-04 Bump toolkit pin (slot guards, fail-closed helpers)** (pin step)
Done when: the pin points at the toolkit commit that contains M-TK-02 and M-TK-03; CI `table-diff` and `unit` are green.
Needs: phase 0, required. Tier: standard. Game check: brief smoke, control slot. Blocked by: M-TK-02, M-TK-03. Size: S.

**M-PD-05 Native parts stay off and harmless on an unknown image** (RC-02; runtime R2-2; B1-01 to B1-03)
Goal: on an image the guard refuses, no PD2R plugin calls engine code, writes a thunk slot or ends the process.
Done when: the three parts that stay on today check the guard before they call engine code; a failed patch disables its part and
logs instead of terminating; this build joins a game on the target **without** an off list and without the fault at `0x34b440`,
idles, saves and exits (on save copies); the same holds with a wrong-identity fixture on the control; every native part is
reported off with the reason in the log.
Needs: phase 0, required. Consolidate with open #2614. Labels: `bug`, `area:plugin`. Tier: standard implementer, strongest tier
regression check. Game check: yes, target and control. Blocked by: M-PD-04, M-TK-01. Size: M.
Note: the off list is a test-slot tool only. It has no loader condition (static, V3-08). This issue also corrects the file name
the log prints for it.

**M-PD-21 Name the companion behind the exit fault on 1.4.0 (R2-EXIT-1)** (no RC row; runtime R3-1)
Goal: know which companion makes a 1.4.0 game end with exit code `0xC0000409` on close.
Known: the four PD2R plugins alone close cleanly; the fault needs Bind And Summon, Buff HUD or Pyre Loot Filter, or a pair among
six companions. Result (#2669): Bind And Summon, on 1.3.1 too; the earlier "closes cleanly on 1.3.1" was wrong.
Done when: one or two more starts at the menu name the companion or the pair; it is recorded whether a player sees a dialog and
whether saves are complete after an in-game session; the result goes to owner decision 18 (keep with a note, drop, or report to
the author).
Needs: phase 0, required before the cutover release. Labels: `bug`, `area:qa`, `ready-for-agent`. Tier: standard.
Game check: yes, target slot, menu only. Blocked by: owner decision 3. Size: S.

The gate:

> **2026-12-02:** M-PD-20 is now the acceptance sweep (G-1 to G-8 as acceptance criteria, run once before the integration merge);
> it no longer blocks adoption or M-PD-06. Existing evidence is reused unless invalidated.

**M-PD-20 Cutover gate: diagnostic build with the parts on, SDK probe, feature sweep (research, never released)** (RC-01, RC-07, RC-08, RC-10, RC-12; V3-04)
Goal: learn, before the branch leaves 1.3.1, whether PD2R with its engine parts on is correct on loader 1.4.0.
Done when: a throwaway build (expected stamp `0x69a774a9`, addresses re-found, parts on) runs in the target slot only; a scratch
ABI 5 probe exercises one Combat listener, one Stat call, one client command wrapper, a `TownChanged` listener and `decideAura`;
criteria G-1 to G-8 of migration-options section 6.3 are each recorded as pass or fail with evidence, against the same steps on
the control; the control records are kept for the release-candidate sweep; an acceptance report goes to the owner before the integration merge.
Needs: gate, required. Labels: `area:qa`, `area:plugin`. Tier: strongest (research and regression check). Game check: yes, the
main consumer of the game lane; tooltips and monster name plates are the owner's. Blocked by: M-TK-01, M-PD-05 (so a refused
part cannot fault), M-TH-01 or the owner at the controls for everything that needs a click, owner decision 3. Size: L.
The build and the probe are deleted after the gate. Nothing from it is merged.

Phase 1, the cutover build. Since 2026-12-02 all PRs target the integration branch `migration/loader-1.4.0`, not `next`; the
integration merge into `next` after acceptance (M-PD-20) is what ends releases for 1.3.1:

**M-PD-06 Bump toolkit pin: SDK at ABI 5 and the new image guard (the cutover merge)** (pin step)
Done when: the pin contains M-TK-04 and M-TK-05; PD2R sets the expected stamp and the accepted loader identity; all plugins build
and declare ABI 5; native tests pass.
Needs: phase 1, required. Tier: standard. Game check: smoke on the target. Blocked by: M-TK-04, M-TK-05 (toolkit #389, #390: merged at ff7b249, closed; M-PD-06 in progress on `migration/loader-1.4.0`); the
gate and decision 21 no longer block (owner directive 2026-12-02); decision 22 is settled. Size: S.

**M-PD-07 Core plugins run on loader 1.4.0 with the parts on; code for the old loader is removed** (RC-01; absorbs M-PD-18)
Goal: the parts the guard keeps off today run on 1.4.0, with detour and part counts as the measure.
Done when: five consecutive starts on the target reach the menu and a game; the detour count equals the control record of 226
(63 on the target today, runtime R2-3) minus an itemised list of sites that an SDK route replaces or that the loader owns; every
site next to bytes 1.4.0 changed is attributed to a part; per-part state equals the control record or each difference is listed;
no fault and no integrity stop through join, ten minutes idle and Save and Exit; hooks and pool growths the loader now covers are
removed with no remaining callers.
Needs: phase 1, required. Labels: `area:plugin`, `area:qa`. Tier: strongest (regression check). Game check: yes, target.
Blocked by: M-PD-06. Size: M.

**M-PD-08 The six addresses that do not resolve on 1.4.0** (RC-03; runtime R2-1; V3-09, V3-11)
Goal: every address has a 1.4.0 form, or its loss is an approved deviation.
Done when: `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey` and `PathSetTargetXY` resolve or are reached through the loader's
site without hooking it; `DamageTypeStepSlot` and `RecordOffsets` have a signature or a second source, so the three parts that
`RecordOffsets` keeps off (wanderer, mercai, descdam) come back; any address left unresolved is one deviation row that the owner
approved by name. A plain list of open addresses does not pass.
Needs: phase 1, required, on the critical path: the sweep of M-PD-09 needs the three parts. Labels: `bug`, `area:plugin`.
Tier: strongest (signatures). Game check: yes, target; out-of-town parts in a PD2R slot. Blocked by: M-PD-06; analysis can start
on the gate's data. Size: S.

**M-PD-14 Inventory padlock through the client command wrapper** (RC-04; runtime R2-1, R2-3)
Done when: the padlock works on the target for the host through the SDK wrapper; the old dispatch hook and its code are removed.
The TCP/IP guest check is part of M-PD-13.
Needs: phase 1, required. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check.
Game check: yes, target. Blocked by: M-PD-06, G-7 (probe df3efacb) (a wrapper sees a command). Size: M. Related: #2133.

**M-PD-15 Shared life of the final boss pair through the Combat and Stat services** (RC-05)
Done when: the pair's life behaves as in the control record in a PD2R slot fight; the old native path is removed.
Needs: phase 1, required. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check.
Game check: yes, out of town in a PD2R slot; the owner after two or three failed tries. Blocked by: M-PD-06, G-7 (probe df3efacb) (a
Combat listener fires, a Stat call answers). Size: M. Related: #2136.

**M-PD-17 Boss aura rule through `decideAura`** (RC-06; runtime R2-1: fails closed today)
Done when: the boss aura on the target equals PD2R's rule in a fight; if the gate showed that PD2's second aura cannot be
expressed, that one difference is a deviation row the owner approved.
Needs: phase 1, required (owner policy: ABI 5, no deferral). Labels: `enhancement`, `area:plugin`. Tier: standard implementer,
strongest tier regression check. Game check: yes, out of town in a PD2R slot. Blocked by: M-PD-06, G-7 (probe df3efacb). Size: M.

**M-PD-09 Release-candidate sweep on 1.4.0** (RC-07, RC-08, RC-12, RC-10)
Goal: the build that will be released passes what the throwaway build passed.
Done when: G-4, G-5 and G-6 of migration-options section 6.3 are repeated on the release candidate and compared with the control
records from the gate; the known differences of the keys-only town run (stack quantity numbers, padlock icon, one ground effect;
runtime R2-7) are re-checked; pool growths the loader covers are identified; each failure becomes a row for M-PD-16 or an approved
deviation.
Needs: phase 1, required. Labels: `area:qa`, `area:plugin`. Tier: strongest (regression check). Game check: yes; tooltips and
monster name plates are the owner's. Blocked by: M-PD-07, M-PD-08, M-PD-14, M-PD-15, M-PD-17, M-TH-01 (or the owner at the
controls). Size: M.

**M-PD-10 Native option decisions and a config check** (RC-11, RC-20; runtime R2-4)
Goal: no native default silently changes a PD2 rule.
Done when: each native option that overlaps a PD2R rule is set and listed with its reason; the first and second start on the
target show the same tab, stack and gold values as the control record. The config rewrite itself needs no work: values and stash
pages were kept at runtime.
Needs: phase 1, required. Labels: `area:data`, `owner-review` (decision 11). Tier: standard. Game check: yes, target.
Blocked by: M-PD-07, owner decision 11. Size: S.

**M-PD-11 Companion manifest for the 1.4.0 release** (RC-23; runtime R2-1, R3-1; absorbs M-PD-03 and the entries of M-PD-18)
Goal: the release ships only companions that load cleanly on 1.4.0.
Done when: every entry that stays loads without a refusal or failed-patch line and was used once in play (gate G-8); every
dropped companion has a `docs/deviations.md` row per lost feature; loader settings that a dropped entry carried are set by the
mod's own config (runtime R2-4 shows they hold); the native mercenary option replaces the superseded companion; the companion
named by M-PD-21 is handled as decision 18 says.
Needs: phase 1, required. Labels: `area:data`, `owner-review` (decision 8). Tier: standard. Game check: yes, target.
Blocked by: M-PD-07, M-PD-21, owner decisions 8 and 18. Size: S. An entry returns when its author ships a 1.4.0 build.

**M-PD-12 Release metadata and a release rehearsal for loader 1.4.0-beta only** (RC-21; E-01)
Done when: `release.toml` and the launcher manifest name loader 1.4.0-beta and its identity as the only loader; staging passes
without skipped checks; a rehearsal install from the staged release reaches a game through the launcher on the target; on the
control the launcher blocks Play with the update guidance.
Needs: phase 1, required. Labels: `area:qa`. Tier: standard. Game check: yes, through the launcher.
Blocked by: M-TK-06, M-PD-01, M-PD-08, M-PD-09, M-PD-10, M-PD-11, M-PD-21, M-DT-04, M-LA-01; M-PD-16 if it was opened. Size: S.

**M-PD-16 Fallbacks for rows that failed the gate or the sweep** (RC-07, RC-08, RC-08b)
Done when: each failed row of M-PD-20 or M-PD-09 is fixed through a new signature or an SDK route, or is an approved deviation;
a gold pool that cannot be faithful without replacing a command ships refuse-only (decision 10) and waits on UR-3.
Needs: conditional on a failed check; then phase 1 and before M-PD-12. Tier: strongest. Game check: yes. Size: L to XL.

Phase 2, after the release:

**M-PD-13 Same-version TCP/IP on 1.4.0 with PD2R's channels** (RC-25; D-06, R-D5)
Done when: a host and a guest slot on 1.4.0 join in town and the channel logs show both ends; the padlock works for the guest.
Needs: required before the first multiplayer release; for the first 1.4.0 release a note is enough (decision 14).
Labels: `area:qa`. Tier: standard. Game check: yes, two target slots; needs clicks (runtime R2-8: not run for that reason).
Blocked by: M-PD-14, M-TH-01, owner decision 13. Size: S.

**M-PD-18** merged into M-PD-07 (hooks, pool growths) and M-PD-11 (companion entries).

**M-PD-19** dropped (two-loader check set; owner policy).

### 2.4 d2r-tools (4)

**M-DT-01 SDK pin at the 1.4.0 line** (RC-13)
Done when: the suite builds against `27491ca` at the ABI that decision 23 names.
Needs: conditional on owner decision 23. Not needed for the PD2R release: the two plugins PD2R bundles load and run on 1.4.0 as
they are (runtime R2-1). Tier: standard. Game check: brief. Size: S.

**M-DT-02 Released plugins install or decline cleanly on 1.4.0** (RC-30; C-01 onward)
Goal: released plugins that refuse or run reduced on 1.4.0 decide from what is there.
Done when: each released plugin installs on 1.4.0 or declines with a logged reason; no plugin hooks a loader-owned site.
Needs: required for the suite's own next release; not blocking the PD2R release. **Deferred** for the unreleased plugins until a
maintainer answer on #16 or the plugin's first release. Tier: strongest for site analysis, standard otherwise.
Game check: yes, town only. Size: M.

**M-DT-03 better-automap Tab handling through the key listener** (RC-31)
Needs: **deferred** with the plugin (unreleased). Trigger: its first release, or an answer on #16. Tier: standard. Size: S.

**M-DT-04 Suite metadata and in-game verification of the two bundled plugins on 1.4.0** (RC-32; RR-01 to RR-08)
Done when: the suite metadata names the loader version each plugin was verified on; the two plugins PD2R bundles are verified in
play on the target (gate G-8 counts).
Needs: phase 1, required before M-PD-12. Tier: standard. Game check: yes, town. Size: S.

### 2.5 launcher (1 active; 2 dropped)

**M-LA-01 The launcher handles a manifest that names loader 1.4.0-beta only** (RC-21; E-06)
Done when: a test fixture with that manifest passes; with loader 1.4.0-beta installed the launcher reports ready; with 1.3.1
installed it blocks Play and its guidance (update at the official download) is checked to be right for that case; the text gains
one line on one-way saves if a text change is needed at all. No interim launcher message for today's 1.4.0 players (decision 24).
Needs: phase 1, required. Tier: standard. Game check: no (covered by the rehearsal of M-PD-12). Size: S.

**M-LA-02** dropped (fixtures for more than one loader version; owner policy). Its single-version fixture is in M-LA-01.

**M-LA-03** dropped (save folder copy by the launcher; owner policy). The one-way save line is in M-PD-01.

### 2.6 Counts

| Repository | Required | Conditional | Deferred | Optional | Active | Dropped or merged |
|---|---|---|---|---|---|---|
| pd2-resurrected | 17 | 1 (M-PD-16) | 0 | 0 | 18 | M-PD-03, M-PD-18 merged; M-PD-19 dropped |
| d2rAI-toolkit | 6 | 0 | 0 | 1 (M-TK-07) | 7 | |
| d2r-test-harness | 1 | 0 | 0 | 1 (M-TH-02) | 2 | |
| d2r-tools | 2 | 1 (M-DT-01) | 1 (M-DT-03; part of M-DT-02) | 0 | 4 | |
| launcher | 1 | 0 | 0 | 0 | 1 | M-LA-02, M-LA-03 dropped |
| **Total** | **27** | **2** | **1** | **2** | **32** | 5 |

Worth doing even if the gate fails (phase 0, 9): M-TK-01, M-TK-02, M-TK-03, M-TH-01, M-PD-01 (notice), M-PD-02, M-PD-04,
M-PD-05, M-PD-21.

## 3. Execution sequence

Limits from the toolkit workflow: one job per lane, branch and PR; at most five implementers at once; at most two fix cycles per
PR; one game slot lane at a time; a release after every merged batch; toolkit pin bumps are their own issues.

| Wave | Purpose | Parallel lanes (at most five) | Game lane order | Gate at the end |
|---|---|---|---|---|
| 0 | Owner decisions 2, 3, 5, 20, 24 of migration-options section 7 | none | none | a target slot with the trust line exists; own saves copied |
| 1 | Phase 0 on the 1.3.1 line | M-TK-01, M-TK-02, M-TK-03, M-PD-01 (notice), M-PD-02; then M-TH-01, **M-PD-04 (pin bump)**, M-PD-05 as lanes free | M-PD-21 (menu only), M-TK-01, M-PD-02 (control), M-TH-01, M-PD-05 | toolkit release; PD2R release on 1.3.1; phase 0 acceptance |
| G | Targeted validation (was the gate; superseded 2026-12-02): G-1 to G-8 checked where the code lands, reusing existing diagnostics (a43006ae, df3efacb); M-PD-20 is the acceptance sweep, last | one researcher, two implementers | per issue, as the code lands | none; acceptance sweep before the integration merge |
| 2 | Phase 1, the cutover build | M-TK-04, M-TK-05, then **M-PD-06 (pin bump, the cutover merge)**, then M-PD-07 with M-PD-08; beside them, as lanes free: M-PD-14, M-PD-15, M-PD-17, M-TK-06, M-PD-10, M-PD-11, M-DT-02, M-DT-04, M-LA-01; M-PD-16 if opened | M-TK-05, M-PD-07, M-PD-08, M-PD-14, M-PD-15, M-PD-17, M-PD-09, M-PD-10, M-PD-11, M-DT-04 | M-PD-12 rehearsal; cutover acceptance; the first release for 1.4.0 only |
| 3 | Phase 2 | M-PD-13, M-DT-01 if decided, M-DT-03 on its trigger, M-TK-07, M-TH-02 | M-PD-13 | before the first multiplayer release |

Critical path: owner decision 3, M-TK-01, M-TH-01, M-PD-20 (click part), M-TK-04 with M-TK-05, M-PD-06 (pin
bump), M-PD-07 with M-PD-08, the game checks of M-PD-14, M-PD-15 and M-PD-17, M-PD-09, M-PD-10 with M-PD-11, M-PD-12.

- About 29 working days in series if every verify row passes: about 13 before the cutover merge (3 + 4 + 6), about 16 after it
  (3 for pin and guard when their code was prepared during the gate, 3 for M-PD-07 and M-PD-08, 3 for the three SDK routes on
  the game lane, 3 for the sweep, 3 for options, companions and rehearsal, 1 of slack). About six calendar weeks on one game lane.
  This is this lane's estimate; nothing after the gate is sized by evidence until the gate has run (V3).
- M-PD-08 is on the path: three parts wait on `RecordOffsets`, and M-PD-12 does not pass with an open address.
- M-PD-21 runs beside the path in wave 1 (menu only, under half a day). Its result is needed by M-PD-11, so it blocks M-PD-12.
- M-PD-05 is on the path into the gate: a part that the diagnostic build refuses must fail closed, not fault.
- The game lane is the limit: M-PD-20, M-PD-07 and M-PD-09 cannot be split across slots.

Runs without the game lane at any time: M-TK-02, M-TK-03, M-TK-06, M-PD-01, M-LA-01, the code of M-TK-04, M-TK-05, M-PD-14,
M-PD-15 and M-PD-17 before their checks.

## 4. Release-blocking acceptance criteria

A release is not made until every line is recorded with evidence (log, screenshot or hash) in the PR or the release issue.

**Phase 0 (release on the 1.3.1 line)**

- Control smoke equals lane R's control result: all plugins load, same part counts, clean exit.
- The interim notice is dropped (decision 24, 2026-12-02: launcher note and Discord cover it).
- Target, phase 0 build, no off list, on save copies: joins a game, idles 60 s, Save and Exit, reload. No fault. Every native
  part reported off with the reason. It need not have parity.
- Control with a wrong-identity fixture: the same.
- An item on the altar page is present after a session with the part forced off.
- Slot setup refuses a loader version change without the flag; save tools refuse or report an unknown version word; slot lock
  does not stop a 1.4.0 game.
- Tooling: `start`, `stop` and the exit code work on target and control; a scripted click reaches a menu button on both, or the
  harness spike is recorded as failed with its runs.
- The companion behind the exit fault is named (M-PD-21), or the runs are recorded as inconclusive.
- CI `table-diff` and `unit` green; native tests pass.

**Acceptance (no release; before the integration merge)**

- G-1 to G-8 of migration-options section 6.3 are recorded with evidence as acceptance criteria (superseded 2026-12-02: not an
  adoption gate; the owner reads the acceptance report before the integration merge).

**Phase 1 (the first release for loader 1.4.0-beta only)**

- Acceptance (M-PD-20) passed and the owner approved the integration merge into `next`.
- Build: SDK pin `27491ca`; every PD2R manifest declares ABI 5.
- Guard, after it was changed (V3-12): with an unknown-stamp fixture every native part is off, nothing faults through join,
  60 s idle and Save and Exit; with an unknown D2RCore identity the same (or a logged warning, if decision 22 b chose that);
  with changed bytes at one site only that part is off; a toolkit consumer that sets no value behaves as before (unit test).
- Addresses (V3-11): M-PD-08 is done, or each unresolved address is one deviation the owner approved by name.
- Target: five consecutive starts reach the menu and a game; the asserted plugin count matches; one retry allowed and logged.
- Detour count equals the control record minus the itemised list; per-part state equal or each difference an approved
  deviation; no fault; no integrity stop; no PD2R hook on a site the loader owns (dump comparison).
- SDK routes: the padlock works for the host; shared life equals the control record; the boss aura equals PD2R's rule, with the
  second aura present or an approved deviation.
- Release-candidate sweep: G-4, G-5 and G-6 repeated on the release candidate against the control records. Saves on copies: a
  version 5 character loads, saves as version 6, reloads; extra stash tabs and the altar page hold their items; gold is equal,
  including a deposit above the pool cap and a personal stash above 2,500,000; the visible tab count equals the control record.
- Config: tab, stack and gold values are PD2R's in the first and second session; each native option is set as decided.
- Companions: every entry in the manifest loads without a refusal or failed-patch line and was used once in play; every dropped
  companion has a deviation row; Pyre Loot Filter, Buff HUD, Bind And Summon, Ethereal Item Rules and Progressive Affixes are
  the ones expected to stay (decision 8).
- Exit: closing the game with the shipped plugin set gives exit code 0; or the companion that causes `0xC0000409` is named,
  saves are complete after it, and decision 18 is recorded (kept with a note, or dropped).
- The two bundled d2r-tools plugins are verified in play on the target.
- Installer and launcher: a staged release installs; `release.toml` and the launcher manifest name exactly one loader version
  with its hash pin; the launcher reports ready on 1.4.0-beta and blocks Play with the update guidance on 1.3.1.
- On a 1.3.1 slot started directly, the loader refuses the ABI 5 plugins with its own message and nothing faults (runtime R2-6
  showed the refusal for a probe; repeat it with the release).
- Release notes: needs loader 1.4.0-beta; update the loader before the mod; saves become one-way at the first save; the trust
  prompt; the companions not included; multiplayer only between players on the same loader.
- CI: `table-diff`, `unit`, native tests.

**Phase 2 (before the first multiplayer release)**

- A same-version TCP/IP join on 1.4.0 with PD2R's channels connected; the padlock works for the guest.

## 5. Upstream requests and questions

**Gate: owner approval before posting. Nothing below has been posted, and no author has been contacted.** Texts and drafts are in
[upstream-requests.md](upstream-requests.md) (revision U2). State there (third-party): issues #12 to #21 are open without a
maintainer answer; no SDK commit after `27491ca`. The drafts need the corrections V3-19 to V3-22 before any post; that file is
not this lane's to edit.

| Item | Kind | What it would replace or shrink here | Proposed timing | Ends which wait |
|---|---|---|---|---|
| Draft comment on #16 (loader identity field, loader-owned sites) | comment on an open issue | the D2RCore identity list of M-TK-05 and its upkeep per loader update; M-DT-02 | after the draft is trimmed | unreleased d2r-tools plugins |
| Draft comment on #20 (pointer input, supported stop) | comment | M-TH-01, parts of M-TK-01 | after trimming; urgent if the harness spike fails | agent feature checks on 1.4.0 |
| #19 installer approval, #17 SDK tag | already requested by others | player trust handling; re-pin of M-TK-04 | nothing to post; watch | player trust |
| Second aura through `decideAura` | possible new request | the deviation of M-PD-17 | only if gate G-7 shows it cannot be expressed | that deviation |
| UR-3 command wrappers that may replace the command | new request, held | M-PD-16 for the gold pool | only if the RC-08 check fails | gold pool cut |
| UR-7 earlier timed state event | new request, held | M-PD-16 for the item rules | only if the RC-07 check fails | none; build the fallback anyway |
| Draft comment on #14, UR-6, UR-8, question 7 | comment, new requests, question | convenience; no required issue | later, one batch | none |

Not sent under the policy: UR-4 (aura choice without the ABI 5 gate; PD2R builds at ABI 5), question 8 (save downgrade; there is
no way back by design), the question on the availability of 1.3.1 (no longer needed), question 1 (answered at runtime, R2-6).
R2-EXIT-1 is not an upstream report: the cause is a companion (runtime R3-1).

Companion authors (five, C2-08): no contact without owner approval. If approved: one factual report per companion that refuses or
runs reduced on 1.4.0, with its log lines (runtime R2-1), and one for the companion named by M-PD-21. The release does not wait
for any of them.

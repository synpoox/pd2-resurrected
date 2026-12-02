# Loader 1.4.0 remediation epic (Lane M, proposal, not filed)

Request `loader140-M`, revision M2 (runtime phase R2 and the upstream reconciliation worked in). **A proposal for the owner. No
issue, label, dependency or upstream message has been created.** It only becomes work if the owner chooses a path in
[migration-options.md](migration-options.md) section 7. Root causes are the `RC-nn` rows of
[remediation-classes.md](remediation-classes.md); upstream items are in [upstream-requests.md](upstream-requests.md); finding IDs
come from the lane files and from lane K's [matrix.md](matrix.md), [findings.md](findings.md) and [report.md](report.md).

Evidence labels: **runtime** = seen in a game slot with the audited build (lane R); **log** = a log of another build; **static**;
**third-party**.

## 0. What changed in revision M2

| Change | Reason |
|---|---|
| M-TK-01 no longer waits on a trust decision; it gains an exit-code check | trust line works (runtime R2-1); exit fault R2-EXIT-1 |
| M-TK-04 and M-PD-06 are the one-binary pin step: newer headers, manifest held at ABI 4, query and size checks | runtime R2-6 |
| M-TK-05 keys the guard on the game build both loaders carry | runtime R2-3: same debug record in both images |
| M-PD-03 merged into M-PD-11 | runtime R2-4: the installed config keeps the stash keys while the companion refuses |
| M-PD-05 has a release condition: not before M-PD-01 and M-LA-03 | runtime R2-2 and R2-5: a build that no longer faults lets players convert saves |
| M-PD-14 and M-PD-15 no longer wait on an upstream answer | runtime R2-6 |
| M-PD-17 (boss aura), M-DT-03 and part of M-DT-02 deferred with triggers | migration-options section 5 |
| M-PD-19 shrinks from a dual build to a two-loader check set, and is the default path | runtime R2-6; owner decision 7 |
| New: M-PD-20 diagnostic guard build (gate G2), M-PD-21 exit fault bisect, M-LA-03 save-folder protection | runtime R2-2, R2-EXIT-1, R2-5 |
| Start-up hang check removed as its own concern | not reproduced (runtime R2-1); kept as three starts in every acceptance list |

IDs are stable from the first version; new ones are added at the end of each repository.

## 1. Epic statement

**Title (proposed):** Loader 1.4.0: protect saves and players on unsupported loaders, then reach parity on 1.4.0 in stages from
one binary.

PD2R, its bundled companions and the test tooling were built and released against D2RLoader 1.3.1-beta on game build 95032.
Under loader 1.4.0-beta the released build starts, turns most engine parts off because its image check compares the wrong
identity, and faults two seconds after joining a game (runtime). One session on 1.4.0 converts saves so that 1.3.1 refuses every
character of the save folder until the shared stash is restored (runtime). 1.4.0 is the only version the official installer
offers (third-party). This epic first protects saves and makes PD2R harmless on a loader it does not know (stage 0), then makes
the same ABI 4 binaries load and behave on 1.4.0 (stage 1), then moves the sites the loader took over to SDK APIs (stage 2), then
uses ABI 5 only features and retires what 1.4.0 supersedes (stage 3).

**Done when**

- a PD2R release lists loader 1.4.0-beta in its manifest and passes the stage 1 acceptance criteria of section 4;
- on a loader or game image PD2R does not know, every native part stays off, nothing faults, no item is removed, and the log and
  the launcher say why;
- a player who starts PD2R on another loader version has a copy of the save folder from before that start and a written way back;
- an agent can start, drive, check and stop a 1.4.0 game slot without the owner;
- every deviation from the 1.3.1 behaviour (companions, auras, native option defaults) is fixed or listed in
  `docs/deviations.md` with its reason;
- the owner has decided the end of the 1.3.1 line and the release metadata says so.

**Not in this epic:** rebuilding third-party companions in house, features that are inert on game build 95032 under both loaders
(Cast Triggers #2540, the Buff HUD Blood Golem opt-out), the multiplayer epic #2127 itself, the trust prompt for players (waits
on upstream #19), and any change to upstream code.

**Conventions**

- IDs `M-<repo>-nn` are placeholders, not issue numbers. PD = pd2-resurrected, TK = d2rAI-toolkit, TH = d2r-test-harness,
  DT = d2r-tools, LA = launcher.
- Size: S up to 1 day, M 2 to 4, L 5 to 10, XL more. Day figures stay with the RC rows; sizes do not add up exactly.
- Model tier per `docs/agents/maintainer.md`: implementer on the standard tier; the strongest tier does research, reviews,
  serious regression checks, and implements only significant reverse engineering.
- Labels are PD2R's names; the other repositories' label sets were not read.
- "Needs" names the option or stage. "Every option" means worth doing even if the owner stays on 1.3.1.
- Game checks: one game slot lane at a time; an agent names the slot. "Control" is a 1.3.1 slot, "target" a 1.4.0 slot.
- Status words: required, conditional (on a named result or decision), deferred (with a trigger), optional, merged.

## 2. Sub-issues by repository

36 active proposals: 28 required, 3 conditional, 2 deferred, 3 optional. One earlier proposal is merged.

### 2.1 d2rAI-toolkit (7)

**M-TK-01 Start, stop and smoke checks work on loader 1.4.0** (RC-41; R-HARNESS-2, R-PROC-1, E-07, R2-EXIT-1)
Goal: `game_ctl` brings a 1.4.0 slot to the menu, ends it, and reports what really happened.
Done when: `start` recognises the start-up line of either loader ("Startup complete" on 1.4.0); `stop` verifies the process is
gone and fails loudly otherwise; the smoke check asserts the expected plugin count, reads the 1.4.0 crash and monitor reports, and
records the exit code; a start that stops early is retried once and logged (third-party #18); unit tests cover both start lines.
Needs: stage 0, required; needed by every 1.4.0 check. Labels: `enhancement`, `area:qa`, `ready-for-agent`. Tier: standard.
Game check: yes, target and control. Blocked by: none (the trust line for test slots exists). Size: M. Upstream #20 would replace
the line matching later.

**M-TK-02 Slot setup and save tools refuse or report what they do not know** (RC-41; E-03, D-09, R2-5)
Goal: no tool silently moves a slot to another loader version or edits a save of an unknown version.
Done when: slot setup stops when the source loader version differs from the slot's unless a flag is given; save tools refuse a
version word they do not list; one command reports the version words of a save folder and which loader backup set still holds
version 5 files; tests cover each.
Needs: stage 0, every option. Labels: `bug`, `area:qa`, `ready-for-agent`. Tier: standard. Game check: no. Size: S.

**M-TK-03 Shared engine access fails closed when the image is not recognised** (RC-02; runtime R2-2)
Goal: with a zero image base no shared helper computes or calls an engine address.
Done when: every `plugin-common` accessor that adds an offset to the image base returns "unavailable" when the guard refused; the
thunk helpers write nothing; a unit test runs each accessor with the base at zero.
Needs: stage 0, every option. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard implementer, strongest tier review.
Game check: no (covered by M-PD-05). Size: S to M.

**M-TK-04 SDK pin at the 1.4.0 line, declared plugin ABI held at 4** (RC-13; runtime R2-6)
Goal: one binary loads on both loaders and can use the 1.4.0 services where they exist.
Done when: the SDK submodule points at upstream `27491ca`; the built manifests declare ABI 4; a shared helper returns a service
only when the query succeeds and the reported size covers the field asked for (also needed today for Widget fields past the size
1.3.1 reports); the template plugin loads at the menu on control and target and logs the three new services as present on the
target and absent on the control.
Needs: stage 1, required. Labels: `enhancement`, `area:plugin`. Tier: standard. Game check: yes, brief, both loaders.
Blocked by: M-TK-01. Size: S. Re-pin to the tag when upstream #17 delivers one.

**M-TK-05 Image guard keyed on the game build, with a byte check per site** (RC-01; runtime R2-1, R2-3; E-10)
Goal: the guard accepts game build 95032 under loader 1.3.1 and under 1.4.0, and refuses single sites the loader changed, not
whole plugins.
Done when: the guard identifies the game build by something both loaders expose (candidate: the debug record at the same place
in both images) and logs it; each address is checked against expected bytes before use and a mismatch turns off only the part
that needs it; the address cache serves both loaders; tool constants that repeat the old stamp are updated; tests cover known,
unknown and zero. Design input: the result of M-PD-20.
Needs: stage 1, required. Labels: `enhancement`, `area:plugin`. Tier: strongest (image analysis). Game check: yes, both loaders.
Blocked by: M-TK-03, M-TK-04, M-PD-20. Size: M. Related: #1080. Upstream #16 would later supply the identity as a field.

**M-TK-06 Release staging and the downloader accept a list of loader versions** (RC-21; E-01, E-11)
Done when: staging reads one identity per listed loader version and fails on an empty key instead of skipping; the downloader's
version list comes from the manifest; tests cover one and two listed versions.
Needs: stage 1, required. Labels: `enhancement`, `area:qa`. Tier: standard. Game check: no. Blocked by: M-TK-05. Size: S.

**M-TK-07 Knowledge and skill text describe loader 1.4.0** (RC-41; E-09)
Done when: the loader facts this audit confirmed at runtime are in `knowledge/` with their evidence label.
Needs: optional. Labels: `area:docs`. Tier: standard. Game check: no. Size: S.

### 2.2 d2r-test-harness (2)

**M-TH-01 Pointer and button input without writing into D2RCore** (RC-40; R-HARNESS-1, CI-BIN-02)
Goal: the harness runs in a 1.4.0 game without the loader ending it, and still works on 1.3.1.
Done when: a target slot with the harness loaded survives join, five minutes idle and Save and Exit; a scripted click reaches a
menu button on both loaders; the harness logs which input route it uses.
Needs: stage 0, required. Labels: `enhancement`, `area:qa`. Tier: strongest (hook site analysis). Game check: yes, both loaders.
Blocked by: M-TK-01. Size: M, high risk. Time box: one day of spike, four days in all. If no route exists: stop, post the draft
comment on upstream #20 after owner approval, and run 1.4.0 feature checks with the owner at the controls.

**M-TH-02 Harness SDK pin follows the toolkit** (RC-13)
Done when: the harness builds against the pin of M-TK-04 and declares ABI 4.
Needs: optional. Tier: standard. Blocked by: M-TK-04. Size: S.

### 2.3 pd2-resurrected (20 active, 1 merged)

Stage 0, on the 1.3.1 release line. Order: M-PD-01 and M-LA-03 first, then M-PD-02, then M-PD-05.

**M-PD-01 Player notes: supported loader, save safety and the way back, multiplayer** (RC-24, RC-25, RC-22; runtime R2-5)
Goal: a player knows before updating the loader what happens to saves, and how to get back.
Done when: README, release notes and the launcher notes state the supported loader version; that one session on a newer loader
hides the played character from the older one and blocks every character of the save folder until the shared stash file is
restored; where the loader keeps its backups and which set holds the originals; the restore steps, tried once on copies; that
players on different loader versions cannot join each other; what the trust prompt is.
Needs: stage 0, every option. Labels: `area:docs`, `ready-for-agent`. Tier: standard. Game check: one restore run on copies,
control slot. Blocked by: owner decision 4 only for the wording on obtaining 1.3.1. Size: S.

**M-PD-02 The altar page is registered whenever core-events loads** (RC-09; D-02)
Goal: an item stored on the custom page survives a session in which the part is off, as it is on 1.4.0 today (runtime R2-1).
Done when: page registration no longer depends on the part gate; with the part forced off in a control slot the stored item is
still there after load, save and reload; a unit test covers the registration path.
Needs: stage 0, every option; before M-PD-05 is released. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard.
Game check: yes, control slot. Size: S.

**M-PD-03** merged into M-PD-11.

**M-PD-04 Bump toolkit pin (slot guards, fail-closed helpers)** (pin step)
Done when: the pin points at the toolkit commit that contains M-TK-02 and M-TK-03; CI `table-diff` and `unit` are green.
Needs: stage 0, required. Tier: standard. Game check: brief smoke, control slot. Blocked by: M-TK-02, M-TK-03. Size: S.

**M-PD-05 Native parts stay off and harmless on an unknown image** (RC-02; runtime R2-2; B1-01 to B1-03)
Goal: on an image the guard refuses, no PD2R plugin calls engine code, writes a thunk slot or ends the process.
Done when: the three parts that stay on today check the guard before they call engine code; a failed patch disables its part and
logs instead of terminating; the released-style build joins a game on the target **without** an off list and without the fault
at `0x34b440`, idles, saves and exits; the same holds with a wrong-identity fixture on the control; every native part is reported
off with the reason in the log.
Needs: stage 0, every option. Consolidate with open #2614. **Release condition:** not before M-PD-01, M-PD-02 and M-LA-03,
because a build that no longer faults lets a player save under 1.4.0. Labels: `bug`, `area:plugin`. Tier: standard implementer,
strongest tier regression check. Game check: yes, target and control. Blocked by: M-PD-04. Size: M.

Stage 1, first release that lists 1.4.0:

**M-PD-06 Bump toolkit pin (one-binary SDK pin, image guard)** (pin step)
Done when: the pin contains M-TK-04 and M-TK-05; all plugins build; native tests pass; manifests declare ABI 4; the same DLL
files load on control and target.
Needs: stage 1, required. Tier: standard. Game check: smoke on both. Blocked by: M-TK-04, M-TK-05. Size: S.

**M-PD-07 Core plugins run on loader 1.4.0 with the same parts as on 1.3.1** (RC-01)
Goal: the parts the guard keeps off today run on 1.4.0, with detour and part counts as the measure.
Done when: three consecutive starts on the target reach the menu and a game; the detour count equals the control's (226 today
against 63 on the target, runtime R2-3) minus the sites listed as loader-owned or unresolved; per-part state in the plugin logs
equals the control or each difference is listed; no fault; no integrity stop through join, 60 s idle and Save and Exit; exit
code recorded.
Needs: stage 1, required. Labels: `area:plugin`, `area:qa`. Tier: strongest (regression check). Game check: yes, both.
Blocked by: M-PD-06, M-TK-01. Size: M.

**M-PD-08 The six addresses that do not resolve on 1.4.0** (RC-03; runtime R2-1)
Goal: every address has a 1.4.0 form or a documented replacement.
Done when: `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey` and `PathSetTargetXY` resolve on both loaders or are reached through
the loader's site without hooking it; `DamageTypeStepSlot` and `RecordOffsets` have a signature or a second source, so the three
parts that `RecordOffsets` keeps off come back.
Needs: stage 1, required. Labels: `bug`, `area:plugin`. Tier: strongest (signatures). Game check: yes, target; out-of-town parts
in a PD2R slot. Blocked by: M-PD-07. Size: S.

**M-PD-09 Verification sweep on 1.4.0: item events, client commands, UI parts, pools** (RC-07, RC-08, RC-12, RC-10)
Goal: every "verify first" row has a recorded pass or a named failure.
Done when: crushing blow, open wounds, thorns and slow behave as on control; the gold pool cap and map item use behave as on
control; pad binds, hotkeys, tab tips, monster parts, settings dropdowns and the visible stash tab count pass a paired sweep;
pool growths the loader now covers are identified; each failure becomes a row for M-PD-16 or a deviation. Results that M-PD-20
already produced are reused, not repeated. Known differences to re-check from the keys-only town run (runtime R2-7): stack
quantity numbers, the padlock icon state, the ground effect around the character.
Needs: stage 1, required. Labels: `area:qa`, `area:plugin`. Tier: strongest (regression check). Game check: yes, the main
consumer of the game lane; tooltips and monster name plates are the owner's. Blocked by: M-PD-07, M-TH-01 (or the owner at the
controls). Size: L.

**M-PD-10 Native option decisions and a config check** (RC-11, RC-20; runtime R2-4)
Goal: no native default silently changes a PD2 rule.
Done when: each native option that overlaps a PD2R rule is set and listed with its reason; the first and second start on the
target show the same tab, stack and gold values as control. The config rewrite itself needs no work: values and stash pages were
kept at runtime.
Needs: stage 1, required. Labels: `area:data`, `owner-review` (decision 11). Tier: standard. Game check: yes, target.
Blocked by: M-PD-07, owner decision 11. Size: S.

**M-PD-11 Companion manifest decisions for 1.4.0** (RC-23; runtime R2-1; C2-02 to C2-08; absorbs M-PD-03)
Goal: each bundled companion has a stated status on 1.4.0.
Done when: every entry is kept, replaced by a native option, or held back on 1.4.0, with a `docs/deviations.md` row per lost
feature; loader settings that a companion entry carries are set by the mod's own config; the native mercenary option replaces
the superseded companion on 1.4.0; the companions that load are tried in play (RR-C2-01 to RR-C2-09).
Needs: stage 1, required. Labels: `area:data`, `owner-review` (decision 8). Tier: standard. Game check: yes, target.
Blocked by: M-PD-07, owner decision 8; the fixes themselves wait on the companion authors, review after four weeks. Size: S.

**M-PD-12 Release metadata and a release rehearsal that lists both loaders** (RC-21; E-01)
Done when: `release.toml` lists the supported loader versions and identities; staging passes without skipped checks; a rehearsal
install from the staged release reaches a game through the launcher on the target and on the control.
Needs: stage 1, required. Labels: `area:qa`. Tier: standard. Game check: yes, both, through the launcher.
Blocked by: M-TK-06, M-PD-09, M-PD-10, M-PD-11, M-PD-19, M-PD-21, M-DT-04, gate G2, owner decision 7. Size: S.

**M-PD-13 Same-version TCP/IP on 1.4.0 with PD2R's channels** (RC-25; D-06, R-D5)
Done when: a host and a guest slot on 1.4.0 join in town and the channel logs show both ends; the refusal text for a 1.3.1 guest
is recorded for the notes.
Needs: stage 1 as a note; release-blocking from the first multiplayer release. Labels: `area:qa`. Tier: standard.
Game check: yes, two target slots; needs clicks, so M-TH-01 or a human (runtime R2-8: not run for that reason).
Blocked by: M-PD-07, M-TH-01, owner decision 13. Size: S.

Stage 2, loader-owned sites to SDK APIs (no upstream answer needed any more):

**M-PD-14 Inventory padlock through the client command wrapper** (RC-04; runtime R2-1, R2-3)
Done when: the padlock works on the target for host and TCP/IP guest through the SDK wrapper; the same binary keeps its present
path on control, chosen by query result and service size; the old dispatch hook is not attempted on 1.4.0.
Needs: stage 2, required. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check.
Game check: yes, both loaders. Blocked by: M-PD-07. Size: M. Related: #2133.

**M-PD-15 Shared life of the final boss pair through the Combat and Stat services** (RC-05)
Done when: the pair's life behaves as on control in a PD2R slot fight; the native path remains on 1.3.1.
Needs: stage 2, required. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check.
Game check: yes, out of town in a PD2R slot; the owner after two or three failed tries. Blocked by: M-PD-07. Size: M.

**M-PD-16 Fallbacks for rows that failed the sweep** (RC-07, RC-08, RC-08b)
Done when: each failed row of M-PD-09 or M-PD-20 is fixed through a new signature or an SDK route, or is a listed deviation; a
gold pool that cannot be faithful without replacing a command ships refuse-only and waits on UR-3.
Needs: conditional on a failed check. Tier: strongest. Game check: yes. Blocked by: M-PD-09. Size: L to XL.

Stage 3, ABI 5 only features and retirement:

**M-PD-17 Boss aura rule through `decideAura`** (RC-06; runtime R2-1: fails closed today)
Done when: the boss aura on the target equals PD2R's rule.
Needs: **deferred.** Until then stock boss auras on 1.4.0 are a row in `docs/deviations.md`. Trigger: UR-4 answered; or the
1.3.1 line ends (then core-rules moves to ABI 5); or six weeks after UR-4 is sent without an answer (then a small separate ABI 5
plugin). Labels: `enhancement`, `area:plugin`, `blocked`. Tier: standard implementer, strongest tier regression check.
Game check: yes, out of town in a PD2R slot. Blocked by: owner decisions 9 and 12, probe X5. Size: M.

**M-PD-18 Retire what 1.4.0 supersedes**
Done when: hooks, pool growths and companion entries the loader now covers are removed, with no remaining callers, once the
1.3.1 line has ended; the manifest and the deviations list are cleaned.
Needs: optional, stage 3. Tier: standard. Game check: brief smoke. Blocked by: the end of the overlap. Size: S to M.

**M-PD-19 Two-loader check set and manifest for the overlap** (rest of RC-14)
Done when: every release during the overlap runs the smoke and the paired sweep on control and target with the same DLL files;
the manifest lists both loader versions; the overlap has its end triggers written in the release notes (owner decision 7).
Needs: conditional on decision 7 (the proposed default is an overlap). Tier: standard, strongest tier review.
Game check: yes, it doubles each stage check. Blocked by: M-PD-07. Size: M, plus a running cost per release. No second build.

New in revision M2:

**M-PD-20 Diagnostic build whose guard accepts the 1.4.0 image (gate G2, research, never released)** (RC-01, RC-07, RC-08, RC-12)
Goal: learn within days whether the 165 sites that stay unhooked on 1.4.0 install and hold, before M-TK-05 is designed.
Done when: a throwaway build runs in the target slot only; three starts and a town session are recorded; detour and part counts
are compared with the control; a memory dump with plugins is compared with lane R's; integrity stops with PD2R's slot writes
active are recorded; with the harness or the owner at the controls, RC-07, RC-08, RC-12, the altar item, stash gold above the
cap and the visible tab count are checked; the result is written against the G2 table of migration-options section 6.3.
Needs: stage 1 gate, required. Labels: `area:qa`, `owner-review` (decision 15). Tier: strongest (research). Game check: yes,
target slot, keys only at first. Blocked by: owner decision 15. Size: M. The build is deleted after the gate.

**M-PD-21 Find the cause of the exit fault on 1.4.0 (R2-EXIT-1)**
Goal: know which plugin, if any, makes a 1.4.0 game end with exit code `0xC0000409` on close.
Done when: closing the game with halves of the plugin set (PD2R plugins and companions) isolates one plugin or shows that none
is needed; the result is a plugin fix issue, a companion report, or a draft upstream bug report with the monitor report.
Needs: stage 0, required before any release lists 1.4.0. Labels: `bug`, `area:qa`, `ready-for-agent`. Tier: strongest
(research). Game check: yes, target slot, keys only. Blocked by: none; easier after M-TK-01. Size: S for the bisect; the fix is
unknown.

### 2.4 d2r-tools (4)

**M-DT-01 SDK pin at the 1.4.0 line with ABI 4 held** (RC-13)
Done when: all plugins build and declare ABI 4; each released plugin loads at the menu on control and target.
Needs: stage 1, required. Tier: standard. Game check: yes, brief. Blocked by: M-TK-04 as the reference. Size: S.

**M-DT-02 Guards of the released plugins read the loader's slots at run time** (RC-30; C-01 onward)
Goal: released plugins that refuse or run reduced on 1.4.0 decide from what is there, not from a stamp.
Done when: each released plugin installs on both loaders or declines with a logged reason; no plugin hooks a loader-owned site.
The two plugins PD2R bundles already load and run their counters on 1.4.0 (runtime R2-1) and need only M-DT-04.
Needs: stage 1, required for released plugins. **Deferred** for the unreleased ones until a maintainer answer on #16 or the
plugin's first release. Tier: strongest for site analysis, standard otherwise. Game check: yes, town only, both loaders.
Blocked by: M-DT-01. Size: M.

**M-DT-03 better-automap Tab handling through the key listener** (RC-31)
Needs: **deferred** with the plugin (unreleased). Trigger: its first release, or an answer on #16. Tier: standard. Size: S.

**M-DT-04 Suite metadata and in-game verification on 1.4.0** (RC-32; RR-01 to RR-08)
Done when: the suite metadata lists the loader versions each plugin was verified on; the two plugins PD2R bundles are verified
in play on the target.
Needs: stage 1, required before M-PD-12. Tier: standard. Game check: yes, town. Blocked by: M-DT-01. Size: S.

### 2.5 launcher (3)

**M-LA-01 Guidance for an unlisted loader does not send players to a dead end** (RC-21; E-06, v-review-2 P21)
Done when: the message names the installed and the supported versions, warns about saves, and no longer offers a download that
only installs a newer loader as the fix; wording follows owner decision 4; tests cover newer, older and listed versions.
Needs: stage 0, every option. Tier: standard. Game check: no. Blocked by: owner decision 4. Size: S.

**M-LA-02 Fixtures and a check for manifests with more than one loader version**
Done when: launcher tests include a manifest that lists 1.4.0-beta and one that lists two versions.
Needs: conditional on decision 7 (required with M-PD-19). Tier: standard. Game check: no. Size: S.

**M-LA-03 Copy the save folder when the detected loader version changes** (runtime R2-5)
Goal: a player always has the save folder as it was before the first start under another loader version.
Done when: the launcher makes a dated copy of the mod's save folder the first time it sees a loader version it has not seen for
this install, whether or not that version is supported, and says where the copy is; a second start makes no second copy; tests
cover first sight, repeat and a missing folder. Not checked by this lane: whether the launcher already knows the save path.
Needs: stage 0, every option; before M-PD-05 is released. Labels: `enhancement`, `owner-review` (decision 16). Tier: standard.
Game check: no. Blocked by: owner decision 16. Size: S to M.

### 2.6 Counts

| Repository | Required | Conditional | Deferred | Optional | Active |
|---|---|---|---|---|---|
| pd2-resurrected | 16 | 2 (M-PD-16, M-PD-19) | 1 (M-PD-17) | 1 (M-PD-18) | 20 |
| d2rAI-toolkit | 6 | 0 | 0 | 1 (M-TK-07) | 7 |
| d2r-test-harness | 1 | 0 | 0 | 1 (M-TH-02) | 2 |
| d2r-tools | 3 | 0 | 1 (M-DT-03; part of M-DT-02) | 0 | 4 |
| launcher | 2 | 1 (M-LA-02) | 0 | 0 | 3 |
| **Total** | **28** | **3** | **2** | **3** | **36** |

Worth doing under every option (10): M-TK-01, M-TK-02, M-TK-03, M-PD-01, M-PD-02, M-PD-04, M-PD-05, M-PD-21, M-LA-01, M-LA-03.

## 3. Execution sequence

Limits from the toolkit workflow: one job per lane, branch and PR; at most five implementers at once; at most two fix cycles per
PR; one game slot lane at a time; a release after every merged batch; toolkit pin bumps are their own issues.

| Wave | Purpose | Parallel lanes (at most five) | Game lane order | Gate at the end |
|---|---|---|---|---|
| 0 | Owner decisions 1, 2, 4, 5, 15, 16 of migration-options section 7 | none | none | saves copied; distribution confirmed; G2 approved |
| 1 | Stage 0, protection first | M-PD-01, M-LA-03, M-LA-01, M-TK-01, M-TK-02; then M-PD-02, M-TK-03 as lanes free | M-PD-21 (keys only), M-PD-02, M-TK-01, the restore run of M-PD-01 | toolkit release |
| 1b | Pin step and guards | **M-PD-04 (pin bump)**, then M-PD-05; M-TH-01 beside them | M-PD-05 on target and control, then M-TH-01 | PD2R protective release on 1.3.1; stage 0 acceptance |
| G2 | Research lane beside waves 1 and 1b: M-PD-20 | one researcher | shares the game lane; keys-only part first | owner decides with the G2 table |
| 2 | Stage 1 | M-TK-04, then M-TK-05, then **M-PD-06 (pin bump)**, then M-PD-07, then M-PD-08 and M-PD-09; beside them M-DT-01, M-DT-02, M-DT-04, M-TK-06, M-PD-10, M-PD-11, M-LA-02 | M-TK-04, M-TK-05, M-PD-07, M-PD-09 (long), M-DT-02, M-PD-10, M-PD-11, M-PD-13 | M-PD-12 rehearsal on both loaders; stage 1 acceptance; first release listing 1.4.0 |
| 3 | Stage 2; code may start during wave 2 | M-PD-14, M-PD-15, M-PD-16 if needed | one at a time, each on both loaders | stage 2 acceptance; release |
| 4 | Stage 3, when its triggers fire | M-PD-17, M-PD-18, M-DT-03 | M-PD-17 | stage 3 acceptance; 1.3.1 line ended in the metadata |

Critical path: M-TK-01 with M-PD-20 and M-TH-01, then M-TK-04, M-TK-05, M-PD-06 (pin bump), M-PD-07, M-PD-09, M-PD-10 with
M-PD-11, M-PD-12. About 20 working days in series if every verify row passes; about four calendar weeks with one game lane. The
owner's trust decision is no longer on the path. The game lane is the limit: M-PD-07 and M-PD-09 cannot be split across slots.

Runs without the game lane at any time: M-TK-02, M-TK-03, M-TK-06, M-PD-01 (except its restore run), M-LA-01, M-LA-02, M-LA-03,
the code of M-TK-05, M-PD-14 and M-PD-15 before their checks.

## 4. Release-blocking acceptance criteria

A stage is not released until every line is recorded with evidence (log, screenshot or hash) in the PR or the release issue.

**Stage 0 (release on the 1.3.1 line)**

- Control smoke equals lane R's control result: all plugins load, same part counts, clean exit.
- Notes and launcher: the save warning and the restore steps are published; the launcher copies the save folder on a changed
  loader version; the unlisted-loader guidance is the new text. These ship **in or before** the release that contains M-PD-05.
- Restore run on copies: after one 1.4.0 session, the files from the loader's first backup set are put back, and 1.3.1 lists
  every character and enters a game.
- Target, released-style build, no off list: joins a game, idles 60 s, Save and Exit, reload. No fault. Every native part
  reported off with the reason. It need not have parity.
- Control with a wrong-identity fixture: the same.
- An item on the altar page is present after a session with the part forced off.
- Slot setup refuses a loader version change without the flag; save tools refuse or report an unknown version word.
- The cause of the exit fault is known (M-PD-21), or the bisect is recorded as inconclusive with its runs.
- CI `table-diff` and `unit` green; native tests pass.

**Stage 1 (first release that lists loader 1.4.0)**

- Gate G2 passed and the owner has decided.
- One set of DLL files, manifests at ABI 4, loads on control and target (hashes equal).
- Target: three consecutive starts reach the menu and a game, five minutes each; the asserted plugin count matches.
- Detour count on the target equals the control's minus the listed sites; per-part state equal or each difference a listed
  deviation; no fault; no integrity stop through join, 60 s idle, Save and Exit.
- Exit: code 0 on close on both loaders, or the cause is the loader's, saves are complete, and the note is published.
- Paired town sweep on control and target; RC-07, RC-08 and RC-12 rows pass or are listed deviations.
- Saves on copies in a separate save path: a version 5 character loads on 1.4.0, saves as version 6, reloads; extra stash tabs
  and the altar page hold their items; gold is equal, including a personal stash above 2,500,000; the visible tab count equals
  control.
- Config: tab, stack and gold values are PD2R's in the first and second session; each native option is set as decided.
- Companions: each entry has its 1.4.0 status from a run and each lost feature has a deviation row; stock boss auras on 1.4.0
  are listed.
- The two bundled d2r-tools plugins are verified in play on the target.
- Installer and launcher: a staged release installs; the launcher reports ready on both listed loaders and gives the guidance on
  an unlisted one; the manifest lists the loader versions with hash pins; the trust prompt is described in the notes.
- Multiplayer: notes state the split. Before any multiplayer claim: a same-version TCP/IP join on 1.4.0 with channels connected,
  and the cross-version refusal recorded.
- The whole list is also run on control while 1.3.1 stays listed.
- CI: `table-diff`, `unit`, native tests.

**Stage 2**

- Padlock works on 1.4.0 for host and TCP/IP guest; shared life equals control.
- The same binary on 1.3.1 takes its present path; the log shows which path was chosen and why (query result, service size).
- No PD2R hook sits on a site the loader owns (dump comparison).

**Stage 3**

- Boss aura on 1.4.0 equals PD2R's rule in a fight.
- The 1.3.1 line is ended in `release.toml`, the launcher manifest and the notes; removed code has no callers; the companion
  manifest and `docs/deviations.md` are cleaned.

## 5. Upstream requests and questions

**Gate: owner approval before posting. Nothing below has been posted, and no author has been contacted.** Texts and drafts are in
[upstream-requests.md](upstream-requests.md) (revision U2). State there (third-party): issues #12 to #21 are open without a
maintainer answer; no SDK commit after `27491ca`.

| Item | Kind | What it would replace or shrink here | Proposed timing | Ends which wait |
|---|---|---|---|---|
| Draft comment on #16 (loader-owned sites, watcher scope, stamp stability) | comment on an open issue | upkeep of M-TK-05 per loader update; M-DT-02; the cause of the companion refusals | now | unreleased d2r-tools plugins; companion fixes |
| Draft comment on #20 (pointer input, supported stop) | comment | M-TH-01, parts of M-TK-01 | now; urgent if the harness spike fails | agent feature checks on 1.4.0 |
| UR-4 aura choice without the ABI 5 gate | new request | the ABI split of M-PD-17 | now; add the X5 result when it exists | boss aura deferral (six-week limit) |
| Question 8 save downgrade path | new question | wording of M-PD-01; value of M-LA-03 | now, because of R2-5 | none |
| #19 installer approval, #17 SDK tag | already requested by others | player trust handling; re-pin of M-TK-04 | nothing to post; watch | player trust deferral |
| Draft comment on #14, UR-6, UR-8, question 7 | comment, new requests, question | convenience; no required issue | later, one batch | none |
| UR-3 command wrappers that may replace the command | new request, held | M-PD-16 for the gold pool | only if the RC-08 check fails | gold pool cut |
| UR-7 earlier timed state event | new request, held | M-PD-16 for the item rules | only if the RC-07 check fails | none; build the fallback anyway |
| R2-EXIT-1 | possible bug report | part of M-PD-21 | only if the bisect clears every plugin | the exit criterion of stage 1 |
| Availability of 1.3.1 (installer choice, hosted files, mirroring, update panel) | new question by this lane | owner decision 4; length of the overlap | now | none |

Removed since the first version: question 1 (answered at runtime, R2-6), question 6 (trust for test installs is supported and
works), question 9 (documented upstream; the outcome is still checked in M-PD-02), UR-1 and UR-2 as separate requests (covered by
#16).

Companion authors (five, C2-08): no contact without owner approval; if approved, one factual report per companion with the log
lines of its refusal on 1.4.0 (runtime R2-1). Review four weeks after the reports.

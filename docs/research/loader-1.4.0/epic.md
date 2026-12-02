# Loader 1.4.0 remediation epic (Lane M, proposal, not filed)

Request `loader140-M`. **A proposal for the owner. No issue, label, dependency or upstream message has been created.** It only
becomes work if the owner chooses a migration path in [migration-options.md](migration-options.md) section 7. Root causes are the
`RC-nn` rows of [remediation-classes.md](remediation-classes.md); requests are the `UR-n` drafts of
[upstream-requests.md](upstream-requests.md); finding IDs come from the lane files and from lane K's [matrix.md](matrix.md),
[findings.md](findings.md) and [report.md](report.md).

## 1. Epic statement

**Title (proposed):** Loader 1.4.0: protect players on unsupported loaders, then reach parity on 1.4.0 in stages.

PD2R, its bundled companions and the test tooling were built and released against D2RLoader 1.3.1-beta on game build 95032.
Loader 1.4.0-beta rewrote parts of the game image, changed the image identity the plugins check, added a trust prompt, an
integrity watcher and a one-way save upgrade, and is the only version the official installer offers. This epic first makes every
PD2R release safe on a loader it does not know (stage 0), then makes PD2R load and behave on 1.4.0 with the current ABI 4 binaries
(stage 1), then moves the sites the loader took over to SDK APIs (stage 2), then uses ABI 5 only features and retires what 1.4.0
supersedes (stage 3).

**Done when**

- a PD2R release lists loader 1.4.0-beta in its manifest and passes the stage 1 acceptance criteria of section 4;
- on a loader or game image PD2R does not know, every native part stays off, nothing crashes, no item is removed, and the log and
  the launcher say why;
- an agent can start, drive, check and stop a 1.4.0 game slot without the owner;
- every deviation from the 1.3.1 behaviour (companions, auras, native option defaults) is fixed or listed in
  `docs/deviations.md` with its reason;
- the owner has decided the end of the 1.3.1 line and the release metadata says so.

**Not in this epic:** rebuilding third-party companions in house, features that are inert on game build 95032 under both loaders
(Cast Triggers #2540, the Buff HUD Blood Golem opt-out), the multiplayer epic #2127 itself, reproducible plugin builds (#2537,
which would stop the trust prompt returning on every release), and any change to upstream code.

**Conventions used below**

- IDs `M-<repo>-nn` are placeholders of this proposal, not issue numbers. Repos: PD = pd2-resurrected, TK = d2rAI-toolkit,
  TH = d2r-test-harness, DT = d2r-tools, LA = launcher.
- Size: S up to 1 day, M 2 to 4, L 5 to 10, XL more. The day figures stay with the RC rows (45 required days); regrouping into
  issues rounds, so sizes do not add up to exactly that figure.
- Model tier per `docs/agents/maintainer.md`: implementer on the standard tier; the strongest tier implements only significant
  reverse engineering (new hook sites, signatures, image analysis) and does reviews and serious regression checks. Every PR gets
  a reviewer.
- Labels are PD2R's names (`docs/agents/triage-labels.md`); the other repositories' label sets were not read.
- "Needs" names the migration option or stage: "every option" means it is worth doing even if the owner stays on 1.3.1.
- Game checks: one game slot lane at a time; an agent always names the slot. "Control" is a 1.3.1 slot, "target" a 1.4.0 slot.

## 2. Sub-issues by repository

34 proposed: 28 required, 1 conditional, 5 optional. Ordered inside each repository by stage and dependency.

### 2.1 d2rAI-toolkit (7)

**M-TK-01 Start, stop and smoke checks work on loader 1.4.0** (RC-41, RC-22; R-HARNESS-2, R-PROC-1, E-07)
Goal: `game_ctl` can bring a 1.4.0 slot to the menu and end it, and a smoke run cannot pass with zero plugins.
Done when: `start` recognises the start-up line of either loader; `stop` verifies the process is gone and fails loudly otherwise;
the smoke check asserts the expected plugin count and reads the 1.4.0 crash report location; a test slot can carry an approved
trust setting without touching player configs; unit tests cover both start-up lines.
Needs: stage 0, required for B and C and for gate G1. Labels: `enhancement`, `area:qa`, `blocked` until owner decision 3.
Tier: standard. Game check: yes, target and control. Blocked by: owner trust decision. Size: M.

**M-TK-02 Slot setup and save tools refuse what they do not know** (RC-41; E-03, D-09)
Goal: no tool silently moves a slot to another loader version or edits a save of an unknown version.
Done when: slot setup stops when the source loader version differs from the slot's, unless an explicit flag is given; save tools
refuse a version word they do not list and say which one they saw; tests cover both refusals.
Needs: stage 0, every option. Labels: `bug`, `area:qa`, `ready-for-agent`. Tier: standard. Game check: no. Blocked by: none.
Size: S.

**M-TK-03 Shared engine access fails closed when the image is not recognised** (RC-02; B1-01, v-review-1 gap 2)
Goal: with a zero image base no shared helper computes or calls an engine address.
Done when: every `plugin-common` accessor that adds an offset to the image base returns "unavailable" when the guard refused; the
thunk helpers write nothing; a unit test runs each accessor with the base at zero.
Needs: stage 0, every option. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard implementer, strongest tier review.
Game check: no (covered by M-PD-05). Blocked by: none. Size: S to M.

**M-TK-04 SDK pin to the 1.4.0 line with the declared plugin ABI held at 4** (RC-13)
Goal: plugins can see the 1.4.0 services by service size and still load on 1.3.1.
Done when: the SDK submodule points at the upstream release that matches loader 1.4.0; the template and `plugin-common` build and
pass their tests; the built manifest declares ABI 4; the template plugin loads at the menu on control and target.
Needs: stage 1. Labels: `enhancement`, `area:plugin`. Tier: standard. Game check: yes, brief, both loaders. Blocked by: M-TK-01.
Size: S.

**M-TK-05 Image guard keyed on the game image the loader exposes; signature cache for the 1.4.0 image** (RC-01; CI-BIN-04, E-10)
Goal: the guard recognises the game image under loader 1.3.1 and under 1.4.0 and still refuses anything else.
Done when: the guard accepts both known identities and logs which one it saw; each cached address is checked against expected
bytes before use; the signature cache has entries for the 1.4.0 image; tool constants that repeat the old stamp are updated;
guard tests cover known, unknown and zero.
Needs: stage 1, required for B and C. Labels: `enhancement`, `area:plugin`. Tier: strongest (image analysis, signatures).
Game check: yes, both loaders. Blocked by: M-TK-01, M-TK-03, M-TK-04. Size: M. Related: #1080. UR-1 would replace most of this
on later loader updates.

**M-TK-06 Release staging and the downloader accept a list of loader versions** (RC-21; E-01, E-11)
Goal: release tooling states which loader versions a release supports and checks the right image identity for each.
Done when: staging reads one image identity per listed loader version and fails on an empty key instead of skipping; the
downloader's version list comes from the manifest; tests cover one and two listed versions.
Needs: stage 1. Labels: `enhancement`, `area:qa`. Tier: standard. Game check: no. Blocked by: M-TK-05. Size: S.

**M-TK-07 Knowledge and skill text describe loader 1.4.0** (RC-41; E-09)
Goal: toolkit knowledge no longer states 1.3.1 behaviour as the only truth.
Done when: the loader facts from this audit that were confirmed at runtime are in `knowledge/` with their evidence level.
Needs: optional, after gate G1. Labels: `area:docs`. Tier: standard. Game check: no. Size: S.

### 2.2 d2r-test-harness (2)

**M-TH-01 Pointer and button input without writing into D2RCore** (RC-40; R-HARNESS-1, CI-BIN-02)
Goal: the harness runs in a 1.4.0 game without the loader ending it, and still works on 1.3.1.
Done when: a 1.4.0 slot with the harness loaded survives join, five minutes idle and Save and Exit; a scripted click reaches a
menu button on both loaders; the harness logs which input route it uses.
Needs: stage 0, required for B and C. Labels: `enhancement`, `area:qa`. Tier: strongest (hook site analysis). Game check: yes,
target and control. Blocked by: M-TK-01. Size: M, high risk. Fallback if no route exists: UR-5, and until then keys-only and
owner checks on 1.4.0.

**M-TH-02 Harness SDK pin follows the toolkit** (RC-13)
Done when: the harness builds against the pin of M-TK-04 and declares ABI 4.
Needs: optional. Tier: standard. Game check: covered by M-TH-01. Blocked by: M-TK-04. Size: S.

### 2.3 pd2-resurrected (19)

Stage 0, on the 1.3.1 release line:

**M-PD-01 Player notes: supported loader, save safety, multiplayer** (RC-24, RC-25, RC-22; D-01, D-06)
Goal: a player knows before updating the loader what happens to saves and to group play.
Done when: README, release notes and the launcher notes state the supported loader version, that a save written under a newer
loader does not open under the older one, that the save folder should be copied first, that players on different loader versions
cannot join each other, and what the trust prompt is.
Needs: stage 0, every option. Labels: `area:docs`, `ready-for-agent`. Tier: standard. Game check: no. Blocked by: owner decision 4
for the wording on obtaining 1.3.1. Size: S.

**M-PD-02 The altar page is registered whenever core-events loads** (RC-09; D-02)
Goal: an item stored on the custom page survives a session in which the part is off.
Done when: page registration no longer depends on the part gate; with the part forced off in a control slot the stored item is
still there after load, save and reload; a unit test covers the registration path.
Needs: stage 0, every option. Labels: `bug`, `area:plugin`, `ready-for-agent`. Tier: standard. Game check: yes, control slot.
Blocked by: none. Size: S.

**M-PD-03 Stash settings live in the mod's own config, not in a companion entry** (RC-23; C2-02)
Goal: dropping or losing a companion can never change the number of stash tabs or the materials limit.
Done when: the loader settings carried by the Stash Search and Item Roll Ranges entries are set by the mod's own config; the
companion entries carry none; a control slot shows the same tabs and limits before and after.
Needs: stage 0, every option. Labels: `area:data`, `ready-for-agent`. Tier: standard. Game check: yes, brief, control slot.
Blocked by: none. Size: S.

**M-PD-04 Bump toolkit pin (slot guards, fail-closed helpers)** (pin step)
Done when: the pin points at the toolkit commit that contains M-TK-02 and M-TK-03; CI `table-diff` and `unit` are green.
Needs: stage 0. Tier: standard. Game check: brief smoke, control slot. Blocked by: M-TK-02, M-TK-03. Size: S.

**M-PD-05 Native parts stay off and harmless on an unknown image** (RC-02; B1-01 to B1-03, v-review-1 gaps 2 and 4)
Goal: on an image the guard refuses, no PD2R plugin calls engine code, writes a thunk slot or ends the process.
Done when: parts that today call through a zero image base check the guard first; a failed patch disables its part and logs
instead of terminating; with a wrong-stamp fixture in a control slot the game reaches town, idles, saves and exits with every
native part reported off and the reason in the log.
Needs: stage 0, every option. Consolidate with open #2614, do not file twice. Labels: `bug`, `area:plugin`. Tier: standard
implementer, strongest tier regression check. Game check: yes, control slot with fixture. Blocked by: M-PD-04. Size: M.

Stage 1, first release that lists 1.4.0:

**M-PD-06 Bump toolkit pin (SDK for 1.4.0, image guard)** (pin step)
Done when: the pin contains M-TK-04 and M-TK-05; all plugins build; native tests pass; manifests declare ABI 4.
Needs: stage 1. Tier: standard. Game check: smoke on control. Blocked by: M-TK-04, M-TK-05. Size: S.

**M-PD-07 Core plugins start on loader 1.4.0 with the same parts as on 1.3.1** (RC-01)
Goal: the first observed run of PD2R plugins on 1.4.0, with install counts as the measure.
Done when: three consecutive starts on the target reach the menu and a game; per-part install counts in the plugin logs equal the
control, or each difference is listed with its site; no access violation; no watcher stop through join, 60 s idle and Save and
Exit; a memory dump with plugins loaded is compared with lane R's.
Needs: stage 1, required for B and C. Labels: `area:plugin`, `area:qa`. Tier: strongest (regression check). Game check: yes,
target and control. Blocked by: M-PD-06, M-TK-01. Size: M.

**M-PD-08 Signatures lost on the 1.4.0 image are found again** (RC-03)
Goal: the six signatures that no longer resolve have a 1.4.0 form or a documented replacement.
Done when: map vendor stock, Decoy, Whirlwind and Uber Diablo movement, the poison entries and the spawn cheat key resolve on both
images or are routed through a loader-owned site without hooking it; cache-only values have a second source.
Needs: stage 1. Labels: `bug`, `area:plugin`. Tier: strongest (signatures). Game check: yes, target; out-of-town parts in a PD2R
slot. Blocked by: M-PD-07. Size: S.

**M-PD-09 Verification sweep on 1.4.0: item events, client commands, UI parts, pools** (RC-07, RC-08, RC-12, RC-10)
Goal: every "verify first" row has a recorded pass or a named failure.
Done when: crushing blow, open wounds, thorns and slow behave as on control; the gold pool cap and map item use behave as on
control; pad binds, hotkeys, tab tips, monster parts and settings dropdowns pass a paired sweep; pool growths that the loader now
covers are identified; each failure becomes a row for M-PD-16 or a deviation.
Needs: stage 1, required for B and C. Labels: `area:qa`, `area:plugin`. Tier: strongest (regression check). Game check: yes, the
main consumer of the game lane; tooltips and monster name plates are the owner's. Blocked by: M-PD-07, M-TH-01. Size: L.

**M-PD-10 Mod config in the 1.4.0 form and a decision per native option** (RC-20, RC-11; B3, R-CFG-1)
Goal: the first 1.4.0 session runs with PD2R's values, and no native default silently changes a PD2 rule.
Done when: the shipped config already has the keys 1.4.0 adds, so the loader's rewrite changes no value; each native option that
overlaps a PD2R rule is set and listed with its reason; the first and the second start on the target show the same tab, stack and
gold values as control.
Needs: stage 1. Labels: `area:data`, `owner-review` (decision 11). Tier: standard. Game check: yes, target. Blocked by: M-PD-07,
owner decision 11. Size: M.

**M-PD-11 Companion manifest decisions for 1.4.0** (RC-23; C2-02 to C2-08)
Goal: each bundled companion has a stated status on 1.4.0.
Done when: every entry is kept, replaced by a native option, or held back, with a `docs/deviations.md` row for each lost feature;
the native mercenary option replaces the superseded companion on 1.4.0; the runtime requests RR-C2-01 to RR-C2-09 are recorded.
Needs: stage 1. Labels: `area:data`, `owner-review` (decision 8). Tier: standard. Game check: yes, target. Blocked by: M-PD-07,
owner decision 8; the fixes themselves wait on the companion authors. Size: S plus external wait.

**M-PD-12 Release metadata and a release rehearsal for 1.4.0** (RC-21; E-01)
Goal: a release can state loader 1.4.0 as supported, with hash pins, and the launcher accepts it.
Done when: `release.toml` lists the supported loader versions and image identities; staging passes without skipped checks; a
rehearsal install from the staged release reaches a game on the target through the launcher.
Needs: stage 1, required for B and C. Labels: `area:qa`. Tier: standard. Game check: yes, target, through the launcher.
Blocked by: M-TK-06, M-PD-09, M-PD-10, M-PD-11, M-DT-04, owner decision 7. Size: S.

**M-PD-13 Same-version TCP/IP on 1.4.0 with PD2R's channels** (RC-25; D-06, R-D5)
Goal: know that two 1.4.0 installs with the same PD2R build can join and that the plugin channels connect.
Done when: a host and a guest slot on 1.4.0 join in town and the channel logs show both ends; the refusal text for a 1.3.1 guest
is recorded for the player notes.
Needs: stage 1 as a note; release-blocking from the first multiplayer release. Labels: `area:qa`. Tier: standard.
Game check: yes, two slots (the game lane is held by both). Blocked by: M-PD-07. Size: S.

Stage 2, loader-owned sites to SDK APIs:

**M-PD-14 Inventory padlock through the client command wrapper** (RC-04; D-05)
Done when: the padlock works on the target for host and TCP/IP guest through the SDK wrapper; the same binary keeps its present
path on control, chosen by service size; the native hook is not installed where the wrapper exists.
Needs: stage 2. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check. Game check:
yes, both loaders. Blocked by: M-PD-07, experiment X4 or upstream question 1. Size: M. Related: #2133.

**M-PD-15 Shared life of the final boss pair through the Combat and Stat services** (RC-05)
Done when: the pair's life behaves as on control in a PD2R slot fight; the native path remains on 1.3.1.
Needs: stage 2. Labels: `enhancement`, `area:plugin`. Tier: standard implementer, strongest tier regression check. Game check:
yes, out of town in a PD2R slot; the owner after two or three failed tries. Blocked by: M-PD-07, X4 or question 1. Size: M.

**M-PD-16 Fallbacks for rows that failed the sweep** (RC-07, RC-08, RC-08b; conditional)
Done when: each failed row of M-PD-09 is fixed through a new signature or an SDK route, or is a listed deviation; a gold pool
that cannot be faithful without replacing a command waits on UR-3.
Needs: only if M-PD-09 reports failures. Tier: strongest. Game check: yes. Blocked by: M-PD-09; possibly UR-3. Size: L to XL.

Stage 3, ABI 5 only features and retirement:

**M-PD-17 Boss aura rule through `decideAura`** (RC-06)
Done when: the boss aura on the target equals PD2R's rule; the delivery (ABI 5 core-rules after the 1.3.1 line ends, or a small
separate ABI 5 plugin) follows owner decision 9.
Needs: stage 3. Labels: `enhancement`, `area:plugin`, `owner-review`. Tier: standard implementer, strongest tier regression
check. Game check: yes, out of town in a PD2R slot. Blocked by: owner decisions 7 and 9, experiment X5; UR-4 would remove the
ABI split. Size: M.

**M-PD-18 Retire what 1.4.0 supersedes** (optional)
Done when: hooks, pool growths and companion entries the loader now covers are removed, with no remaining callers, once the
1.3.1 line has ended; the manifest and the deviations list are cleaned.
Needs: stage 3, optional. Tier: standard. Game check: brief smoke. Blocked by: owner decision 7. Size: S to M.

**M-PD-19 One release that supports both loaders** (RC-14; optional)
Done when: manifest, staging, launcher and a two-slot check matrix cover both loader versions for a stated period with an end
date.
Needs: only if owner decision 7 chooses an overlap. Tier: standard, strongest tier review. Game check: yes, doubles every stage
check. Blocked by: X4. Size: L, plus a running cost.

### 2.4 d2r-tools (4)

**M-DT-01 SDK pin to the 1.4.0 line with ABI 4 held** (RC-13)
Done when: all plugins build and declare ABI 4; each loads at the menu on control and target.
Needs: stage 1. Tier: standard. Game check: yes, brief. Blocked by: M-TK-04 as the reference. Size: S.

**M-DT-02 Plugin guards read the loader's slots at run time** (RC-30; C-01 onward)
Goal: plugins that refuse or run reduced on 1.4.0 because a site moved to the loader decide from what is there, not from a stamp.
Done when: each affected plugin installs on both loaders or declines with a logged reason; no plugin hooks a loader-owned site.
Needs: stage 1; required for the PD2R release where the plugin is bundled. Tier: strongest for site analysis, standard
otherwise. Game check: yes, town only, both loaders. Blocked by: M-DT-01. Size: M. UR-2 would shrink it.

**M-DT-03 better-automap Tab handling through the key listener** (RC-31)
Done when: the plugin writes nothing into game code for Tab on a loader that has the listener; behaviour equals control.
Needs: stage 2. Tier: standard. Game check: yes, town. Blocked by: M-DT-01. Size: S.

**M-DT-04 Suite metadata and in-game verification on 1.4.0** (RC-32; RR-01 to RR-08)
Done when: the suite metadata lists the loader versions each plugin was verified on; the two plugins PD2R bundles are verified on
the target.
Needs: stage 1, required before M-PD-12. Tier: standard. Game check: yes, town. Blocked by: M-DT-02. Size: S.

### 2.5 launcher (2)

**M-LA-01 Guidance for an unlisted loader does not send players to a dead end** (RC-21; E-06, v-review-2 P21)
Goal: a player whose loader is newer than the manifest allows gets a true statement and a safe next step.
Done when: the message names the installed and the supported versions, warns about saves, and no longer offers a download that
only installs a newer loader as the fix; the wording follows owner decision 4; tests cover newer, older and listed versions.
Needs: stage 0, every option. Tier: standard. Game check: no (launcher test). Blocked by: owner decision 4. Size: S.

**M-LA-02 Fixtures and a check for manifests with more than one loader version** (optional)
Done when: launcher tests include a manifest that lists 1.4.0-beta and one that lists two versions.
Needs: optional; required with M-PD-19. Tier: standard. Game check: no. Size: S.

### 2.6 Counts

| Repository | Required | Conditional | Optional | Total |
|---|---|---|---|---|
| pd2-resurrected | 16 | 1 (M-PD-16) | 2 (M-PD-18, M-PD-19) | 19 |
| d2rAI-toolkit | 6 | 0 | 1 (M-TK-07) | 7 |
| d2r-test-harness | 1 | 0 | 1 (M-TH-02) | 2 |
| d2r-tools | 4 | 0 | 0 | 4 |
| launcher | 1 | 0 | 1 (M-LA-02) | 2 |
| **Total** | **28** | **1** | **5** | **34** |

Worth doing under every option (9): M-TK-02, M-TK-03, M-PD-01 to M-PD-05, M-LA-01, and M-TK-01 if the owner wants any runtime
answer about 1.4.0.

## 3. Execution sequence

Limits from the toolkit workflow: one job per lane, branch and PR; at most five implementers at once; at most two fix cycles per
PR; one game slot lane at a time; a release after every merged batch; toolkit pin bumps are their own issues.

| Wave | Purpose | Parallel lanes (at most five) | Game lane order | Gate at the end |
|---|---|---|---|---|
| 0 | Owner decisions 1 to 6 of migration-options section 7 | none | none | trust decision made; distribution confirmed; saves copied |
| 1 | Stage 0 on the 1.3.1 line | M-TK-01, M-TK-02, M-TK-03, M-PD-01 with M-LA-01, M-PD-02; then M-PD-03, M-TH-01 as lanes free | M-PD-02, M-PD-03, M-TK-01, then M-TH-01 | toolkit release |
| 1b | Pin step and guards | **M-PD-04 (pin bump)**, then M-PD-05 | M-PD-05 with the fixture | PD2R protective release on 1.3.1; stage 0 acceptance |
| G1 | Learning gate, a research lane beside wave 1 (throwaway builds, nothing merged): migration-options section 6.5 items 3 to 8 | one researcher | shares the game lane between implementer checks | owner decides: continue, compress, hold |
| 2 | Stage 1 | M-TK-04, then M-TK-05, then **M-PD-06 (pin bump)**, then M-PD-07, then M-PD-08 and M-PD-09; beside them M-DT-01, M-DT-02, M-DT-04, M-TK-06, M-PD-10, M-PD-11 | M-TK-04, M-TK-05, M-PD-07, M-PD-09 (long), M-DT-02, M-PD-10, M-PD-11, M-PD-13 | M-PD-12 rehearsal; stage 1 acceptance; first release listing 1.4.0 |
| 3 | Stage 2 | M-PD-14, M-PD-15, M-DT-03, M-PD-16 if needed | one at a time, both loaders if an overlap exists | stage 2 acceptance; release |
| 4 | Stage 3 | M-PD-17, M-PD-18, M-PD-19 only if chosen | M-PD-17 | stage 3 acceptance; 1.3.1 line ended in the metadata |

Critical path: owner trust decision, M-TK-01 with M-TH-01, M-TK-04, M-TK-05, M-PD-06, M-PD-07, M-PD-09, M-PD-10 with M-PD-11,
M-PD-12. About 20 working days in series if every verify row passes (this lane's sum of the RC days on the path); about four
calendar weeks with one game lane. The game lane, not the number of implementers, is the limit: M-PD-07 and M-PD-09 cannot be
split across slots that run at the same time.

What can run without the game lane at any time: M-TK-02, M-TK-03, M-TK-06, M-PD-01, M-LA-01, M-LA-02, the code parts of M-TK-05
and M-DT-02 before their checks.

## 4. Release-blocking acceptance criteria

A stage is not released until every line is recorded with evidence (log, screenshot or hash) in the PR or the release issue.

**Stage 0 (release on the 1.3.1 line)**

- Control smoke equals lane R's control result: all plugins load, same part counts.
- With a wrong-stamp fixture: no crash, every native part off, the reason in the log, town, idle, Save and Exit complete.
- An item on the altar page is present after a session with the part forced off.
- The stage 0 build on the target (after the trust decision) does not crash in town. It need not have parity.
- Slot setup refuses a loader version change without the flag; save tools refuse an unknown version word.
- Player notes and launcher guidance are published with the release.
- CI `table-diff` and `unit` green; native tests pass.

**Stage 1 (first release that lists loader 1.4.0)**

- Loader 1.4.0: three consecutive starts reach the menu and a game, five minutes each, no hang; the asserted plugin count matches.
- Per-part install counts equal the control or each difference is a listed deviation; no access violation; no watcher stop through
  join, 60 s idle, Save and Exit.
- Paired town sweep on control and target with the same build; RC-07, RC-08 and RC-12 rows pass or are listed deviations.
- Save round trip on copies in a separate save path: a version 5 character loads, saves as version 6, reloads; extra stash tabs
  and the altar page hold their items; gold is equal, including a personal stash above 2,500,000; what 1.3.1 does with the
  version 6 file is recorded with file hashes.
- Config: tab, stack and gold values are PD2R's in the first and in the second session after install.
- Companions: each entry has its 1.4.0 status recorded from a run (RR-C2-01 to RR-C2-09) and each lost feature has a deviation row.
- The two bundled d2r-tools plugins are verified on the target.
- Installer and launcher: a staged release installs, the launcher reports ready on 1.4.0 and gives the new guidance on an unlisted
  version; the manifest lists the loader versions with hash pins; the trust prompt is described in the notes.
- Multiplayer: notes state the split. Before any multiplayer claim: a same-version TCP/IP join on 1.4.0 with channels connected,
  and the cross-version refusal recorded.
- CI: `table-diff`, `unit`, native tests, manifests declare ABI 4.
- If 1.3.1 stays listed in the same release: the whole list is also run on control.

**Stage 2**

- Padlock works on 1.4.0 for host and TCP/IP guest; shared life equals control; automap Tab equals control.
- With one binary for both loaders: the 1.3.1 path is unchanged and chosen by service size, shown in the log.
- No PD2R or d2r-tools hook sits on a site the loader owns (dump comparison).

**Stage 3**

- Boss aura on 1.4.0 equals PD2R's rule in a fight.
- The 1.3.1 line is ended in `release.toml`, the launcher manifest and the notes; removed code has no callers; the companion
  manifest and `docs/deviations.md` are cleaned.

## 5. Upstream requests and questions

**Gate: owner approval before sending. Nothing below has been sent, and no author has been contacted.** Texts are in
[upstream-requests.md](upstream-requests.md); this is the order this lane proposes.

Questions (cheap to ask, several decide the plan):

| # | Question | Decides | Proposed timing |
|---|---|---|---|
| Q1 | Does 1.4.0 serve the Stat, Combat and ChatCommand services and the command wrapper fields to an ABI 4 plugin? | one binary for both loaders; M-PD-14, M-PD-15, M-PD-19 | now; experiment X4 answers it locally too |
| Q3 | Is the image stamp at the game base stable across the 1.4 line? | upkeep per loader update; M-TK-05 | now |
| Q5 | Does the integrity watcher cover only loader pages or also thunk slots in the game image? | M-TH-01, M-PD-05 | now |
| Q6 | How should automated test installs handle the trust prompt and the hash lock? | M-TK-01 | now |
| Q8 | Is there a downgrade path for version 6 saves, or a way to keep a version 5 copy longer? | M-PD-01 wording | now |
| new | Is 1.3.1-beta still obtainable (installer option, hosted files), may a mod mirror it, and does the update panel update in place? | whether option A and an overlap exist | now; not in upstream-requests.md, added by this lane |
| Q2, Q4 | Supported identification of the game build; supported way to coexist with a loader-owned site | UR-1, UR-2 | with those requests |
| Q7, Q9, Q10 | Config sync guarantees; custom pages registered late; termination refusal | M-PD-10, M-PD-02, M-TK-01 | after gate G1, with observations |

Requests:

| Request | Priority there | Replaces or shrinks | To verify before sending | Proposed timing |
|---|---|---|---|---|
| UR-1 game image and loader identity | P1 | M-TK-05 upkeep, M-TK-06, M-DT-02 on each loader update | the identities seen on both loaders after M-PD-07 | after G1 |
| UR-2 query of loader-owned sites, coexistence | P1 | M-DT-02, part of M-PD-05; the cause of most companion refusals | the site list from a dump with plugins loaded | after G1 |
| UR-4 aura choice without the ABI gate | P1 | the ABI split in M-PD-17, part of M-PD-19 | experiment X5 | after G1 |
| UR-5 supported test automation | P1 | M-TH-01, parts of M-TK-01 | the result of the M-TH-01 spike | after G1; at once if the spike fails |
| UR-3 command wrappers that may replace the command | P1, P0 if RC-08 fails | M-PD-16 for the gold pool | the M-PD-09 result | only if RC-08 fails |
| UR-6 to UR-10 | P2 | convenience, no required row | as listed there | later, batched |

Companion authors (five, C2-08): no contact without owner approval; if approved, one factual report per companion with the log
lines of the refusal on 1.4.0.

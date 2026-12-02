# Loader 1.4.0 migration options (Lane M)

Request `loader140-M`, revision M2. Decision document for the owner. **Nothing here is implemented, filed or sent upstream, and no
option is assumed to be right.** Built on the lane files in `lanes/`, [change-index.md](change-index.md),
[remediation-classes.md](remediation-classes.md) (rows `RC-nn`) and [upstream-requests.md](upstream-requests.md); their IDs are
cited, not repeated. Consolidated views by lane K (written before runtime phase R2): [matrix.md](matrix.md),
[findings.md](findings.md), [report.md](report.md). The proposed work breakdown is in [epic.md](epic.md).

Evidence labels used in this file: **runtime** = seen in a game slot with the audited build (lane R); **log** = a log of the
owner's install with another PD2R build; **static** = sources, headers, binaries, byte comparison; **third-party** = stated by the
vendor or in upstream issues, not checked here.

## 0. What changed in revision M2

Runtime phase R2 ([lanes/r-runtime.md](lanes/r-runtime.md), R2-1 to R2-8) and lane U's reconciliation with the upstream tracker
replaced most of the static claims the first version rested on.

| Fact (all runtime, target slot on 1.4.0, control slot on 1.3.1, same audited build) | Effect on this document |
|---|---|
| The trust line for test slots works; menu in 7.3 s with 17 plugins; the start-up end of CI-BIN-13 did not reproduce. 14 plugins load, 3 companions refuse | blocker 1 resolved; CI-BIN-13 is a watch item, not a blocker |
| Image guard confirmed: core-events 30 parts off, core-rules 13 off and boss aura failed, core-ui 7 off and padlock failed, settings-host off; 361 of 367 addresses | RC-01 is certain; the released build on 1.4.0 is a small fraction of PD2R |
| B1-01 confirmed: joining a game faults two seconds after the join key, the save is not written. With three parts on the mod's off list the game is stable in town, saves, exits and reloads | RC-02 is certain; a config-only stopgap exists (decision 17) |
| New R2-EXIT-1: exit code `0xC0000409` when a 1.4.0 game with the plugins closes; saves complete; not bisected | new blocker for a 1.4.0 release (decision 18) |
| 63 detours install on 1.4.0 against 226 on 1.3.1; none sits in bytes 1.4.0 changed; no integrity stop; both images carry the same debug record, so they are the same game build | the "sites need nothing beyond the guard" claim is stronger, still not run for 165 sites |
| The config rewrite kept the stash keys live; 26 stash pages kept | RC-20 shrinks to a check; B3-01 did not happen here |
| Saves are one-way and worse than predicted: 1.3.1 does not list a version 6 character, and a shared stash saved by 1.4.0 makes 1.3.1 refuse **every** character of that save folder until the stash file is restored. The loader's backup folder keeps the version 5 originals from the first 1.4.0 save | player impact of any 1.4.0 play is higher; save protection becomes part of stage 0 (decision 16) |
| One ABI 4 binary loads on both loaders, and on 1.4.0 it gets the ChatCommand, Combat and Stat services and the grown tables. ABI 5 is refused by 1.3.1 | no release fork for stages 0 to 2; only the aura choice needs ABI 5 (UR-4) |
| Town panels by keys (R2-7, off list active): character sheet, skill tree, automap and pause menu equal the control. Visible differences: no stack quantity numbers, the padlock icon shows closed, a ground effect around the character is missing (probably the left-button aura companion; not proven) | first look at what a 1.4.0 player would see; everything that needs a click is still unseen |
| TCP/IP host and join across loaders (R2-8): not run, needs clicks | stays open behind the harness |

Upstream (third-party and lane U): tracker issue #16 with a draft comment would remove the most remediation; #19 and #20 cover
installer approval and a start signal; UR-4, UR-6 and UR-8 remain new requests. **No maintainer answer on #12 to #21 yet, and no SDK
commit after `27491ca`.** Nothing has been posted by this audit.

**Does the recommendation change?** Its shape does not: hold the released line on 1.3.1, protect players first, migrate in stages.
Three things do change. (1) The first gate G1 is mostly answered, and favourably for feasibility, so stage 0 and the first half of
stage 1 can be approved now instead of "after G1"; the next decision point is gate G2 (section 6.3). (2) The default for the end
of 1.3.1 changes from "one loader per release" to "one ABI 4 binary, both loaders listed for a bounded overlap", because the
build fork is gone and the companion losses are confirmed. (3) Save protection moves to the front, and the fail-closed fix must
not ship before it, because it turns today's accidental stop (the crash on join, which writes no save) into a playable game that
converts saves.

## 1. Evidence base and its limits

| Kind | What it covers | Source |
|---|---|---|
| Runtime | 1.3.1 control smoke with the full plugin set (pass). 1.4.0 with the full plugin set: start, per-part state, fault on join, stable town session with three parts on the off list, save, exit, reload, exit code on close. Memory differential with plugins on both loaders. Config and stash files across the first sessions. Save round trip from 1.4.0 back to 1.3.1 on copies. ABI 4 and ABI 5 probe plugins on both loaders. One d2r-tools plugin at the menu on both loaders | lane R, phases R1 and R2 |
| Log | The owner's 1.4.0 install: two sessions that ended in graphics start-up. Not the audited build | A2, v-review-1 section 0 |
| Static | Everything else: the behaviour of every part that the guard keeps off on 1.4.0, item events, client commands, most UI parts, companions in play, multiplayer | A1, A2, B1, B2, B3, C, D, E |
| Third-party | Vendor changelog and site; upstream issues #12 to #21 | loader site, upstream tracker |

- **Still not observed:** any PD2R engine part that the image guard turns off has not run on 1.4.0. That is 165 of 226 detour
  sites. The keys-only limit of the target slot (no clicks, no console, no cheats: R-BLOCK-2) means no feature has been used in
  play on 1.4.0, only loaded.
- Fixed facts: the game slots and the released PD2R target run loader 1.3.1-beta on game build 95032. Loader 1.4.0 accepts plugin
  ABI 2 to 5, loader 1.3.1 accepts 2 to 4 (static CI-BIN-01, runtime R2-6). 1.3.1 and 1.4.0 cannot join each other over TCP/IP
  (static D-06, third-party changelog). The launcher reports an unlisted loader as unsupported and blocks Play (static E-06).
- Loader-independent losses on game build 95032, true on 1.3.1 too, so no option changes them: Cast Triggers is inert (C2-01,
  #2540; runtime R2-1 shows the same refusal on 1.4.0) and the Buff HUD Blood Golem opt-out is gone (C2-11).

## 2. How players get the loader

Unchanged from the first version; no new evidence. This still decides whether "stay on 1.3.1" exists for new players.

| Question | What is known | Evidence | Status |
|---|---|---|---|
| Who installs the loader? | Not PD2R. The release only links the loader site; the launcher checks version and hash and never installs it | static (`release.toml`, E-06, E-11) | known |
| What does the official site offer? | One installer, labelled 1.4.0-beta. Running it again updates or uninstalls. No older version or version choice on the home, download or changelog page | third-party, read 2026-12-02 | **unknown** whether an older version can still be installed or stays hosted |
| Does the vendor expect downgrades? | "Keep a copy if you plan to return to `1.3.1-beta`." No downgrade route described | third-party | known |
| Does the loader update itself? | A 1.3.1 game shows a non-blocking "Update Available" panel at the menu. Whether it updates in place is unknown | runtime (R-SMOKE-C) | partly unknown |
| What happens to a PD2R player on 1.4.0 today? | Launcher: unsupported, Play blocked, and the offered fix is the official download, which only installs 1.4.0. Started without the launcher: trust prompt (default Cancel); if allowed, most parts off and a fault two seconds after joining a game, no save written | static (E-06), runtime (R-SMOKE-T1, R2-1, R2-2) | known |
| May PD2R mirror the 1.3.1 files? | No licence statement was read by any lane | none | unknown |

**Decision input the owner must confirm (decision 4):** can a new player still obtain 1.3.1-beta by a supported route? Working
assumption until confirmed: **no**.

## 3. The four options

Stages used by option C. Days are the RC rows of remediation-classes.md, regrouped and adjusted by this lane (section 4.2).

| Stage | Content | RC rows | Days |
|---|---|---|---|
| 0 Safety and the means to measure | Player notes and save protection first; custom page registered outside the part gate; fail-closed guards on an unknown image; slot and save tool guards; start, stop and exit checks that work on 1.4.0; a harness that does not write into D2RCore; launcher guidance; the exit fault bisected | RC-24, RC-09, RC-02, RC-41, RC-40, half of RC-21, R2-EXIT-1 | about 15.5 |
| 1 Load and core parity on 1.4.0 with the same ABI 4 binaries | SDK pin at the 1.4.0 line with the declared ABI held at 4; image guard that accepts the game build under both loaders; the six unresolved addresses; the "verify first" rows; native option decisions; companion decisions; guards of the released d2r-tools plugins; release metadata that lists both loaders; the two-loader check set | RC-13, RC-01, RC-03, RC-07, RC-08, RC-10, RC-12, RC-20, RC-11, RC-23, RC-30 (released), RC-32, half of RC-21, RC-25, rest of RC-14 | about 23 |
| 2 Loader-owned sites to existing SDK APIs | Padlock to the client command wrapper; shared life of the final boss pair to the Combat and Stat services; chosen by query result and service size, so the binary keeps its native path on 1.3.1 | RC-04, RC-05 | about 6 (plus 9 to 12 if RC-07 and RC-08 fail) |
| 3 ABI 5 only and retirement | Boss aura through `decideAura`; removal of superseded hooks, pool growths, the Mercenary Drop On Hire entry and the 1.3.1 paths once that line ends; unreleased d2r-tools plugins | RC-06, RC-31, part of RC-30 | about 3 to 6, deferred (section 5) |

**One binary for both loaders: answered yes (runtime R2-6).** An ABI 4 plugin built against the newer headers loads on both
loaders. On 1.4.0 the service query succeeds for ids 22, 23 and 24 and the Lifecycle, Network and Widget tables are larger; on
1.3.1 the three ids answer "unknown service". The plugin must check the query result and the service size before each new field.
Stage 2 therefore needs no fork. Only the aura choice does: `decideAura` is read from ABI 5 plugins only (static), and 1.3.1
refuses ABI 5 (runtime). The **player base still forks**: saves do not come back and the two loaders cannot play together. What a
two-loader release costs now is the doubled check set, not a second build.

### Option A: remain on 1.3.1-beta for now

- The release line, the slots and the launcher manifest stay on 1.3.1. No 1.4.0 work except protection (about 8 days,
  section 6.4).
- Runtime now shows what A leaves in place for a player who reaches 1.4.0: a fault on join that writes no save. That is ugly but
  it does not destroy anything. A is therefore safer for saves than a half-done migration.
- Ends when the owner sets a date or a trigger. Without one it becomes option D by default.

### Option B: immediate migration to 1.4.0-beta

- All required rows at once, 1.3.1 dropped at the first 1.4.0 release, boss aura by ABI 5.
- Still starts with stage 0: the harness does not run on 1.4.0, so no feature can be checked by an agent.
- Ships with the confirmed companion losses (three refuse, two run reduced: runtime R2-1), moves every player through a one-way
  save conversion, and has an unexplained exit fault.
- What B saves over C is small now: no two-loader check set (about 3 days) and no wait for UR-4.

### Option C: staged migration, supported SDK APIs first

- Stages 0 to 3 as above. Stage 0 ships on the 1.3.1 line. Gate G2 (section 6.3) sits inside stage 1 and decides whether a
  release may list 1.4.0.
- With one binary, the first 1.4.0 release can keep listing 1.3.1. Existing players stay where every companion works; new
  players, who probably can only install 1.4.0, get a working mod with listed deviations.
- Stage 2 no longer waits for an upstream answer. It may land in the same release as stage 1 if the game lane allows.

### Option D: defer until upstream SDK capabilities exist

- The reconciliation makes D weaker as a plan and clearer as a per-row tool. Ten upstream issues (#12 to #21) already ask for most
  of what PD2R would want; none has a maintainer answer; nothing was released after `27491ca` (third-party, lane U).
- "Exists" must mean all three: the capability is in a tagged SDK header, a released loader serves it to an ABI 4 plugin, and one
  probe plugin has shown it in a game slot. An open issue or a changelog line does not count.
- No upstream item is needed for the first migration (upstream-requests section 8: #16 removes about 4 days now and about 8 per
  later loader update). Waiting for #16 before RC-01 and RC-02 would block everything and leave the crash on join in place.
- D is right for single rows where waiting is free. Section 5 lists them with the trigger that ends each wait.

### Hybrid the evidence points to

**A for the released line now; stage 0 and the first half of stage 1 of C approved now; gate G2 decides the first release that
lists 1.4.0; that release lists both loaders from one ABI 4 binary; D for the rows of section 5 only.** None of the four pure
options fits: A alone leaves a growing group of players with a mod that cannot start a game, B forces a one-way conversion and
confirmed feature losses on everyone, D waits for answers that are not blocking.

## 4. Comparison

### 4.1 Table

| Criterion | A stay on 1.3.1 | B migrate now | C staged, both loaders listed | D defer for upstream |
|---|---|---|---|---|
| Engineering effort (engineer-days) | about 8 now (protection); the rest stays owed | about 44 to 46; 53 to 58 if RC-07 and RC-08 fail | about 45 for the first 1.4.0 release with stages 0 to 2; 54 to 57 with the fallbacks; boss aura (3) later | about 8 now; about 35 to 40 later, date unknown |
| Calendar (this lane's estimate) | about 1 to 1.5 weeks | 4 to 6 weeks, front-loaded | 6 to 8 weeks elapsed, interleaved; first 1.4.0 release near week 4 or 5 | 1 to 1.5 weeks now; later like B or C |
| Technical risk | low; exposure grows as installs move to 1.4.0 | medium to high: 165 sites not run, exit fault open, no agent feature checks until the harness works | medium: same unknowns met behind G2, 1.3.1 line untouched | low now; later the same as C plus dependence on unanswered issues |
| Feature parity at the option's first release | full on 1.3.1 | loses stash search, left-button auras, roll range extras, several controller modules for everyone | 1.3.1 players keep everything; 1.4.0 players get the listed deviations (same companions, stock boss auras) | full on 1.3.1 |
| Player impact | existing players fine if they do not update; new players probably cannot start PD2R at all | every player updates, accepts a trust prompt on each release, converts saves one-way | players choose; anyone who tries 1.4.0 and returns needs the save restore | as A |
| Maintenance burden | none new; home-made hook count keeps growing on a line upstream has left | one loader; guard upkeep per loader update (lower if the guard keys on the game build, section 4.5) | as B plus a doubled check set while the overlap lasts | lowest later only if upstream delivers; nothing is promised |
| Opportunity cost | about 1 to 1.5 weeks of two to three lanes | plugin lanes and the game lane mostly taken for 4 to 6 weeks | about 1.5 weeks for stage 0, then an estimated 2 to 4 weeks of slip spread over 6 to 8 weeks | as A now; the rest postponed |

### 4.2 Engineering effort

- Base: remediation-classes.md section 4, 45 days if every "verify first" row passes, plus 9 to 12 if RC-07 and RC-08 fail. One
  experienced plugin developer; review and town-only checks included. Lane U's revision changed no class.
- This lane's adjustments after R2 (my estimates, not lane U's):

| Change | Days | Why |
|---|---|---|
| Test-slot trust done | minus 0.5 | runtime R2-1; the player half waits on #19 |
| Config form (RC-20) is a check, not a rewrite | minus 0.5 | runtime R2-4 |
| Boss aura (RC-06) deferred while both loaders are listed | minus 3 from the first release | section 5 |
| Unreleased d2r-tools plugins and RC-31 deferred | minus about 2 | section 5; no player has them |
| Two-loader release without a build fork (RC-14 was 5 to 10) | plus about 3 | runtime R2-6; what is left is the doubled check set and the manifest |
| Exit fault bisect (R2-EXIT-1) | plus 0.5 to 1, fix unknown | new |
| Save protection (launcher snapshot, restore notes) | plus about 1.5 | runtime R2-5 |

  Net: about 45 days for stages 0 to 2 with both loaders listed, as before, with a different content.
- G1 cost about nothing more: lane R ran most of it. What remains is gate G2, about 3 days of research beside stage 0.
- Excluded: waiting for the owner, companion authors and upstream; any in-house rebuild of a companion; the four detour sites
  nobody attributed; whatever the 165 unrun sites reveal. There is still **no upper bound from evidence**, but the two worst
  outcomes the first version feared (a start-up hang with plugins, integrity stops on PD2R's detours) did not occur.
- Calendar assumptions (not measured): at most five implementers, one game slot lane, hook and address work on the strongest
  model tier, a reviewer per PR. The game lane and the critical path set the pace, not head count.

### 4.3 Feature parity on 1.4.0

Companions (runtime R2-1 for the load state; behaviour in play not seen):

| Feature | Companion | State on 1.4.0 |
|---|---|---|
| Stash search | Pyre Stash Search | refuses to load |
| Paladin auras on the left button (PD2 parity) | Left Click Auras | loads, every aura feature off, move-only clicks on |
| Roll values, tiers, always-show toggle | Item Roll Ranges | refuses; native ranges remain |
| Native identify, pickup guard, remote transfer, custom-page shortcut, stash feedback | Controller QOL Updates | loads with those modules off |
| Old mercenary's gear back on hire | Mercenary Drop On Hire | refuses; the native option covers it |
| Loot filter, buff timers, pet persistence, ethereal rules, affix minimum | Pyre Loot Filter, Buff HUD, Bind and Summon, Ethereal Item Rules, Progressive Affixes | load without a problem line; not used in play |
| Damage and potion counters | the two bundled d2r-tools plugins | load, counters on at the same addresses |

PD2R's own features:

- Off on 1.4.0 until the image guard accepts the game build (runtime): 30 parts of core-events, 13 of core-rules, 7 of core-ui,
  the settings host. Expected to return with RC-01, not yet run.
- Need work beyond the guard: padlock (runtime: the server message dispatch is gone from its place, RC-04), boss aura (runtime:
  fails closed, RC-06), shared life of the final boss pair (static, RC-05), and six addresses that do not resolve (runtime, RC-03):
  poison application (two), spawn cheat key, path target, a damage type slot, and `RecordOffsets`, which alone keeps three parts
  off in three plugins.
- Verify first, unknown: crushing blow, open wounds, thorns, slow (RC-07); stash gold pool and map item use (RC-08); the UI parts
  that are on (runtime: split, pad binds, hotkeys, tab tips, affinity, tabs, monsters remaining load and survive a town session;
  their behaviour was not judged, RC-12).
- Data risks on first load: an amulet on the altar page while the part is off (static D-02; upstream says the loader copies the
  save to a recovery folder first, third-party), a personal stash above 2,500,000 gold (static hypothesis). Stash pages and config
  values are fine (runtime R2-4); the visible tab count was not checked.

Gained on 1.4.0 (third-party changelog, static SDK diff): unchanged from the first version. For developers the gain is now
shown at runtime: command wrappers, Combat, Stat and ChatCommand services reach ABI 4 plugins.

### 4.4 Player impact

| Topic | On 1.3.1 (A, D, and the 1.3.1 side of C) | On 1.4.0 (B, and the 1.4.0 side of C) |
|---|---|---|
| Install path | existing installs only, unless 1.3.1 is still obtainable (unknown) | the official installer |
| Launcher | ready today | unsupported until a PD2R manifest lists 1.4.0 (static E-06) |
| Trust prompt | none | a dialog listing the plugin files, default Cancel, again after every release that changes a DLL (runtime R-SMOKE-T1). Player handling waits on #19 |
| Saves | unchanged | the first save writes version 6. **Runtime R2-5:** on 1.3.1 the played character disappears from the list, and the converted shared stash makes 1.3.1 refuse every character of the folder ("Shared stash rejected", "Unable to enter game, bad header") until the stash file is restored and the game restarted. The way back is the loader's backup folder, which holds the version 5 originals from the first 1.4.0 save; backups rotate (ten sessions, static) |
| Multiplayer | 1.3.1 with 1.3.1 only | 1.4.0 with 1.4.0 only (static, third-party). Not a release target yet |
| Companions | all load; Cast Triggers inert | section 4.3 |
| First session | unchanged | config values and stash pages kept (runtime R2-4) |
| Closing the game | clean | exit code `0xC0000409` and a monitor report with the plugins (runtime R2-EXIT-1); whether a player sees anything is unknown |

Both installs of one machine share one save folder. That is what turns "I tried 1.4.0 once" into "none of my characters load on
1.3.1".

### 4.5 Future maintenance burden

- **Guard upkeep.** Lane U prices a loader update at about 8 days until #16 delivers an identity field. Runtime R2-3 offers a
  cheaper route that needs no upstream change: both images carry the same debug record at the same place, so the guard can key on
  the game build and check the bytes of each site, and a loader update then only disables the sites the loader took over. This is
  this lane's inference from R2-3, not built or tested; if it holds, the per-update cost falls to the sites that moved.
- **Cadence.** Twelve loader versions in about seven months (third-party changelog). Two or three guard-relevant updates a year is
  the planning case.
- **Home-made hooks against SDK APIs.** 213 hook and patch sites and 70 table slots (static). Stage 2 moves the padlock and the
  shared life rule to SDK APIs; the rest is mod content no request would replace (upstream-requests section 8).
- **Two-loader check set.** One binary, but two slots, two smoke runs and two companion states per release while the overlap
  lasts, on one game lane.
- **Third-party dependence.** Eleven bundled companions from five authors; three refuse and two run reduced on 1.4.0 (runtime).
  Their cause is the same one #16 addresses.
- **Agent testing.** Start and stop need tool fixes; the harness cannot be loaded on 1.4.0 (runtime R-HARNESS-1). Until RC-40 or
  the #20 comment lands, every 1.4.0 check is keys-only or the owner's. Upstream issue #18 (third-party) reports a start that
  stops on a text table about once in 25 starts; automation should expect it.

### 4.6 Opportunity cost against the roadmap

Unchanged in substance from the first version (tracker read 2026-12-02: 70 open issues, 25 `ready-for-agent`, no open milestone).

| Stream | Items | Effect of 1.4.0 work |
|---|---|---|
| Release cadence | two alpha releases on consecutive days; the next release PR open | C keeps releasing on 1.3.1 until G2 passes; B freezes plugin changes for 4 to 6 weeks |
| Repository audit follow-up | #2597 closed; #2614 open | overlap, not slip: RC-02 is the same work, now confirmed at runtime |
| Restructuring | next/main cutover #2444, on hold | independent; loses lanes for 1 to 2 weeks under C |
| Engine address policy | #1080, #2143 | overlap: RC-01 and RC-03 push the same way |
| Multiplayer | #2127 and its sub-issues | stage 2 replaces the hooks under #2133 and #2136 with wrappers; doing those issues first on 1.3.1 hooks risks doing them twice. Estimated slip 2 to 4 weeks under C |
| Alpha exit | roadmap P15 (#247) | slips by the plugin-lane time taken: about 1.5 weeks (A, D), 2 to 4 (C), 4 to 6 (B) |
| Maps, art, data | pipeline and artwork issues | not slowed, except by orchestrator attention |

No tracker item is titled "functional audit" or "restructuring"; this lane mapped them to #2597 and its follow-ups, #1817 and
#2444. The slips are estimates from engineer-days under the lane limits, not measurements.

## 5. Defer to upstream or build now

Per root cause. "Lane U" is the proposal in upstream-requests section 9; "This lane" is my judgment where I add or differ. Every
wait has a trigger that ends it. Nothing has been posted upstream, so each wait on an upstream item starts only when the owner
approves the post (decision 12).

| Row | Upstream item | Lane U | This lane: verdict and why | Cost of waiting | Cost of building | Trigger that ends the wait |
|---|---|---|---|---|---|---|
| RC-01 image guard, RC-21 metadata | #16 part 2 | build now | **Build now.** Key the guard on the game build both loaders carry (runtime R2-3) plus per-site byte checks, so it does not need #16 | everything stays off on 1.4.0 | 4 + 2 days | none; adopt the identity field when #16 ships (S) |
| RC-02 fail-open calls | #16 part 1 | build now, minimal | **Build now, but release it only together with save protection and RC-09.** Today's fault on join writes no save; a fixed build lets a player save, and that locks the save folder for 1.3.1 | the mod cannot start a game on 1.4.0 | 3 days | none |
| RC-30 released d2r-tools plugins | #16 | build now | **Build now, only for plugins that fail.** The two that PD2R bundles already load and run their counters on 1.4.0 (runtime R2-1) | released plugins off on 1.4.0 | up to 3 days | none |
| RC-30 unreleased plugins, RC-31 | #16 | defer | **Defer.** No player has them | none | about 2 days | a maintainer answer on #16, or the plugin's first release, whichever is first |
| RC-06 boss aura | UR-4 (new) | defer if both loaders stay | **Defer, with a limit.** Stock boss auras on 1.4.0 are a visible deviation in boss fights | parity gap on 1.4.0 only | 3 days by ABI 5; splits the binary while 1.3.1 is listed | UR-4 answered; or the overlap ends (then core-rules moves to ABI 5); or six weeks after UR-4 is sent without an answer (then a small separate ABI 5 plugin) |
| RC-04 padlock, RC-05 shared life | none needed | not in the table | **Build now in stage 2.** The service question is answered at runtime; the old dispatch site is gone, so the wrapper is the only route | padlock off, pair life stock on 1.4.0 | 3 + 3 days | none |
| RC-22 trust for players | #19 | defer | **Defer.** Never write the trust line for players; it would switch the check off for good | one click per release | none possible that is safe | #19 ships; no date needed |
| RC-22 trust for test slots | already supported | do now | **Done** (runtime R2-1) | | | |
| RC-41 start line and stop | #20 | build now | **Build now**; add a check of the exit code (R2-EXIT-1) and a retry note for #18 | no automated start on 1.4.0 | 3 days | adopt the start signal when #20 ships |
| RC-40 harness input | #20 comment | build now | **Build now, time-boxed.** One day of spike, four days in all. If no route exists, stop and rely on #20 | no agent feature check on 1.4.0 | 4 days, high risk | spike result; fallback ends when #20 is answered. Meanwhile keys-only and owner checks |
| RC-13 SDK pin | #17 | build now at `27491ca` | **Build now**, manifest held at ABI 4, query and size checks in a shared helper | stage 2 cannot start | 1 day | re-pin when the tag of #17 exists |
| RC-10 pools | #14 comment | build now | **Build with the sweep**, not before; low value | none known | half a day | none |
| RC-23 companions | #16, #12 | wait | **Wait, and list 1.3.1 in the same release** so waiting costs existing players nothing. Review after four weeks | on 1.4.0: three features off, left-button auras off | in-house rebuild is L or more each; not proposed | an author's 1.4.0 build; at the four-week review the owner decides per entry: keep waiting, drop, or rebuild left-button auras |
| RC-08b gold pool cut | UR-3 | wait for the RC-08 result | **Wait for G2.** If the check fails: refuse-only deposit, send UR-3 | none until G2 | 4 to 6 days of fallback | the G2 result |
| RC-07 fallback | UR-7 | wait for the RC-07 result; then build | **Agree.** These are core item rules; do not wait for upstream | none until G2 | 5 to 8 days | the G2 result |
| R2-EXIT-1 exit fault | none yet | pending | **Bisect now**, half a day to a day, keys only. Report upstream only if no PD2R or companion plugin causes it | a 1.4.0 release with an unexplained fault | S for the bisect | the bisect |
| RC-09, RC-24, RC-11, RC-20, RC-25, RC-03, RC-12, RC-32 | none | not listed | **Build or verify**; no upstream item exists | | as in section 3 | |
| UR-6, UR-8, questions 7 and 8 | new | send | No row waits on them. Question 8 (save downgrade) is worth sending early because of R2-5 | | | owner approval |

Where I differ from lane U: RC-02 is tied to save protection; RC-30 is narrowed by runtime; RC-06 gets a time limit; RC-40 gets
a time box; RC-10 is moved later; RC-23 is paired with listing 1.3.1.

Summary of [remediation-classes.md](remediation-classes.md) section 4 (classes unchanged by lane U's revision):

| Class | Rows | Days | Stage here |
|---|---|---|---|
| 1 Configuration or data | 6: RC-11, RC-20, RC-22, RC-23, RC-24, RC-25 | about 5.5, plus third-party authors | 0 and 1 |
| 2 Straightforward compatibility fix | 14: RC-01, RC-02, RC-03, RC-07, RC-08, RC-09, RC-10, RC-12, RC-13, RC-21, RC-30, RC-32, RC-40, RC-41 | about 30 | 0 and 1 |
| 3 Migration to an existing SDK API | 4: RC-04, RC-05, RC-06, RC-31 | about 10 | 2 and 3 |
| 4 Substantial rewrite | 1, optional: RC-14 | 5 to 10 there; about 3 after R2-6 (this lane) | 1, with the overlap |
| 5 Missing upstream capability | 0 required; 1 conditional: RC-08b | waits on upstream | only if RC-08 fails |

Upstream items that would still change feasibility: UR-4 (ends the only remaining reason for a second binary), the #20 comment
(agent checks, if the harness spike fails), UR-3 (only if RC-08 fails), #16 (upkeep and the companions, not the first migration).
Question 1 no longer needs an answer.

## 6. Recommendation

### 6.1 What is recommended

**Hold the released line on 1.3.1. Approve stage 0 now, in the order: player notes and save protection, altar page, then
fail-closed guards. Approve the start of stage 1 up to gate G2 (SDK pin with ABI 4 held, image guard prototype as a diagnostic
build in the test slot). Decide at G2 whether a release lists 1.4.0. If it does, list both loaders from one binary for a bounded
overlap. Do not start option B. Use option D only for the rows of section 5.**

Reasons:

1. **A alone still leaves a dead end, now confirmed.** On 1.4.0 the released build faults on join (runtime). The launcher blocks
   Play and offers a download that only installs 1.4.0 (static). If new players can only get 1.4.0, they cannot play PD2R at all.
2. **Feasibility looks better than the first version could say.** No start-up hang, no integrity stop, same game build under both
   loaders, config and stash kept, one binary for both loaders (all runtime). The largest remaining unknown, 165 unrun sites, is
   answerable in days with a diagnostic build.
3. **The save finding argues against any forced or casual move.** One 1.4.0 session locks a whole save folder for 1.3.1
   (runtime). B does that to everyone. A fail-closed fix without protection does it to the curious. So protection comes first
   and the move stays the player's choice.
4. **An overlap is now cheap to build and worth its checks.** It keeps existing players on the line where all companions work
   while five authors catch up, and it gives new players a working mod. Its end has triggers (decision 7).
5. **Nothing upstream is needed to begin, and nothing upstream has moved.** No answer on #12 to #21, no SDK commit after
   `27491ca`. Waiting as a plan has no date.

Rough effort: about 8 days for protection; about 7.5 more for the rest of stage 0 (tools, harness, exit bisect); about 3 for
G2; then about 20 for the rest of stage 1 and 6 for stage 2. About 45 in all, 54 to 57 with the RC-07 and RC-08 fallbacks.

### 6.2 Critical blockers

| # | Blocker | Status after R2 | Blocks | Who can lift it |
|---|---|---|---|---|
| 1 | Trust decision for the 1.4.0 test slot | **resolved** (runtime R2-1) | | |
| 2 | Harness cannot load on 1.4.0; `start` and `stop` unreliable (R-BLOCK-2) | open | every agent check on 1.4.0 beyond keys: feature sweep, RC-07, RC-08, RC-12 | RC-40, RC-41; fallback #20 |
| 3 | Unknown availability of 1.3.1 for new players | open | how long A and the overlap are worth anything | owner |
| 4 | Whether an ABI 4 plugin gets the 1.4.0 services | **resolved, yes** (runtime R2-6) | | |
| 5 | Start-up end on the owner's install (CI-BIN-13, log) | **downgraded**: not reproduced in the slot with the same plugin set (runtime); cause still unknown | watch item in every start check | three starts per check; #18 is a different stop |
| 6 | Five companion authors, no 1.4.0 build | open, confirmed at runtime | parity on 1.4.0 | the authors; the overlap removes the pressure |
| 7 | No protection against the save-folder lock-out (R2-5) | **new shape**: the conversion is now measured; protection does not exist | any release that makes 1.4.0 playable | notes, launcher snapshot (decision 16) |
| 8 | Exit fault on close with plugins on 1.4.0 (R2-EXIT-1) | new, open | a release that lists 1.4.0 | bisect, then a plugin fix or an upstream report |
| 9 | No build whose guard accepts the 1.4.0 image | new, open | 165 sites, RC-07, RC-08, RC-12, the 45-day estimate | gate G2 (decision 15) |
| 10 | No maintainer answer on #12 to #21; nothing posted by us | open, not blocking | only the deferred rows of section 5 | owner approval to post; the maintainer |

### 6.3 Gates and decision criteria

**Gate G1 (first version, section 6.5 there): status.**

| G1 question | Status | Result |
|---|---|---|
| Can a new player still get 1.3.1? | **open** | owner |
| Has a production character been saved by 1.4.0? | **open**, more urgent | owner; see decision 5 |
| What does today's build do on 1.4.0? | **closed** (runtime R2-1, R2-2) | starts in 7.3 s, no hang, guard refuses, fault on join, stable with three parts off |
| Does an ABI 4 plugin get the 1.4.0 services? | **closed, yes** (runtime R2-6) | sizes recorded per service |
| Do the sites install and behave once the guard accepts the image? | **open**; partly answered | same game build, 63 detours with none on changed bytes; 165 sites not run |
| What happens to saves? | **mostly closed** (runtime R2-4, R2-5) | one-way; folder lock-out on 1.3.1; backups hold the originals; pages and config kept. Open: stash gold above the cap, altar item, visible tab count |
| Can the harness work without writing into D2RCore? | **open** | spike not run |
| Does ABI 5 load, and is the second aura expressible? | **half closed** | ABI 5 loads on 1.4.0, refused on 1.3.1 (runtime); the aura probe X5 not run |
| Upstream questions | question 1 closed by runtime; questions 6 and 9 already documented; 2 to 5 covered by #16 | nothing posted, no answers |
| Companion authors' plans | **open** | no contact made |
| Same-version TCP/IP on 1.4.0 | **open**, blocked (R2-8) | needs clicks, so the harness or a human, and two target slots |
| What does a player see in town on 1.4.0? | **partly closed** (runtime R2-7, keys only) | sheet, skills, automap, pause menu equal; quantity numbers, padlock state and one ground effect differ; stash, cube, custom pages, tooltips, vendors, settings rows unseen |
| New: exit fault R2-EXIT-1 | **open** | bisect owed |

**Gate G2 (next): a diagnostic build whose guard accepts the 1.4.0 image, in the test slot only, never released.** Keys-only
part first; the rest as soon as the harness works or with the owner at the controls.

| G2 result | Then |
|---|---|
| Three starts and a town session without a fault; detour count equals the control's 226 minus the sites listed as loader-owned or unresolved; no integrity stop with PD2R's slot writes active; exit fault bisected to a cause; at most 2 of RC-07, RC-08, RC-12 fail | **finish stage 1 and release with both loaders listed** |
| The same, and the owner confirms new players cannot get 1.3.1, and no companion author has shipped after the four-week review | owner may **end the overlap early** (B's end state), accepting the companion losses |
| A fault or an integrity stop on a PD2R write that cannot be isolated to one part in a day; or more than 2 of RC-07, RC-08, RC-12 fail; or the detour count falls short by more than the listed sites | **stay on A**, re-estimate, post the #16 comment before more work |
| The exit fault is the loader's and loses data | **stay on A** until upstream answers the report |
| The exit fault is the loader's and saves stay complete | release may proceed with a note; report upstream |
| RC-08 fails and refuse-only deposits are not acceptable | UR-3 becomes P0; the gold pool waits or stays a deviation |
| The harness spike fails | G2's feature checks need the owner at the controls; post the #20 comment; stage 1 slows, it does not stop |

Other triggers, outside G2:

- 1.3.1 confirmed obtainable and mirrored with permission: the overlap can last through the alpha.
- An author ships 1.4.0 builds of Left Click Auras and Stash Search: the main parity argument for keeping 1.3.1 is gone.
- The first multiplayer release: the overlap ends, one loader version per release (static D-06).

### 6.4 Protective actions worth doing under every option

**Proposals. None is done; each needs the owner's approval.** Order matters after R2: P1, P2 and P10 before P3.

| # | Action | Why | Size |
|---|---|---|---|
| P1 | Player notice: supported loader; do not update yet; one 1.4.0 session makes the played character invisible to 1.3.1 and blocks every character of the folder until the shared stash is restored; where the loader's backups are and how to restore; no play across loader versions | runtime R2-5; third-party changelog | docs, under 1 day |
| P2 | Owner checks the production save folder for version 6 files and makes a dated copy; any 1.4.0 trial uses its own save path | runtime R2-5; rotating backups (static) | minutes |
| P3 | Native parts fail closed on an unknown image; merge with open #2614. Release only after P1 and P10 | runtime R2-2 | about 3 days |
| P4 | Register the altar page whenever core-events loads | static D-02; the part is off on 1.4.0 (runtime) | about 1 day |
| P5 | Launcher guidance for an unlisted loader: true statement, save warning, no dead-end download advice | static E-06 | about 1 day, after decision 4 |
| P6 | Slot setup refuses a silent loader change; save tools refuse or report an unknown version word | static E-03, D-09 | about 1 day |
| P7 | State of the 1.4.0 test slot | **resolved**: trusted and in use for R2 | |
| P8 | Keep a hashed copy of the 1.3.1 loader files for slots and rollback (own copy; redistribution is a separate question) | third-party changelog | minutes |
| P9 | One tracking entry per author-dependent companion; settings carried by companion entries move to the mod's own config when an entry is dropped | runtime R2-4 shows the installed config keeps the stash keys with the companion refusing, so this is no longer urgent | under 1 day, with stage 1 |
| P10 | Save-folder protection: the launcher copies the save folder when the detected loader version changes, supported or not | runtime R2-5 | about 1.5 days (decision 16) |

Not proposed for release: the off-list stopgap (decision 17).

### 6.5 What must still be learned, cheapest first

| # | Question | How | Cost | Decides |
|---|---|---|---|---|
| 1 | Can a new player still get 1.3.1? | owner | minutes | length and value of the overlap |
| 2 | Any version 6 file in the production save folder? | owner | minutes | urgency of P1, P2 |
| 3 | Which plugin causes the exit fault? | close a 1.4.0 game with halves of the plugin set, keys only | half a day to a day | blocker 8 |
| 4 | Do all sites install and hold once the guard accepts the image? | G2 diagnostic build, keys-only part: counts, dump comparison, town session | 1 to 2 days | the estimate, blocker 9 |
| 5 | Can the harness work on 1.4.0? | one-day spike | 1 day | whether agents can do items 6 and 7 |
| 6 | RC-07, RC-08, RC-12 and the altar item, stash gold, visible tabs | G2 build with the harness, or the owner at the controls | 2 to 3 days | fallbacks of 9 to 12 days; UR-3, UR-7 |
| 7 | Is PD2's second aura expressible with `decideAura`? | ABI 5 probe (X5) | half a day | the text of UR-4 |
| 8 | Does 1.4.0 with 1.4.0 work over TCP/IP with PD2R's channels? | two target slots | half a day | RC-25 |
| 9 | Will upstream answer #16, #20, UR-4? | post after owner approval | external | section 5 waits |
| 10 | Will the companion authors publish 1.4.0 builds? | contact after owner approval | external | the end of the overlap |

Items 1 to 5 cost about three to four days.

### 6.6 Confidence

| Part of the recommendation | Confidence | Why |
|---|---|---|
| Do not release for 1.4.0 now; protect saves before anything makes 1.4.0 playable | high | runtime: fault on join, folder lock-out, exit fault |
| The protective actions are worth about 8 days under every option | high | each addresses a defect seen at runtime or confirmed in source |
| One binary for both loaders through stage 2 | medium to high | runtime probe of the services; no PD2R code has used them yet |
| A staged migration is feasible | medium (was medium to low) | no hang, no integrity stop, same game build; 165 sites and all features in play still unrun |
| D is not the plan | high | no answers upstream, nothing needed to begin |
| The 45 to 57 day estimate | low to medium (was low) | content confirmed for RC-01, RC-02, RC-04, RC-06; the rest static |

## 7. Owner decisions needed

Numbering is stable from the first version; 15 to 19 are new.

1. **Hold the released line on loader 1.3.1?** Open. Default: yes, until gate G2 reports.
2. **Approve the protective actions of section 6.4 as work to be filed?** Open. Default: yes, in the stated order; P3 merged
   into #2614 and released only after P1 and P10.
3. **Trust for the 1.4.0 test slot.** **Resolved** as the lane file records it: the orchestrator set the trust line for the test
   slot and stated the owner's approval; it works (runtime R2-1). Standing default: never write it for players (wait for #19).
4. **Confirm how players get the loader:** is 1.3.1-beta still obtainable; does the update panel update in place? Open. Default
   until confirmed: assume new players can only install 1.4.0.
5. **Check and copy the production save folder before any further 1.4.0 start?** Open, more urgent after R2-5. Default: yes,
   today; if version 6 files exist, restore from the loader's earliest backup set before the tenth 1.4.0 session.
6. **Approve the G1 experiment set.** **Superseded**: lane R ran most of it in phase R2. The rest is decision 15.
7. **End state for 1.3.1.** Open. **Default changed:** one ABI 4 binary, both loaders listed from the first 1.4.0 release. The
   overlap ends at the first of: the first multiplayer release; 1.4.0 builds of Left Click Auras and Stash Search; eight weeks
   after the first 1.4.0 release. Earlier default was one loader per release.
8. **Companions on 1.4.0:** wait for the authors, drop, or rebuild? Open. Default: wait, list each as a deviation on 1.4.0,
   review after four weeks; no in-house rebuild; native mercenary option on 1.4.0; Cast Triggers (#2540) handled separately.
9. **Boss auras on 1.4.0 (RC-06).** Open. Default: stock auras on 1.4.0 as a listed deviation during the overlap; send UR-4;
   build by ABI 5 when the overlap ends, or as a small separate plugin six weeks after UR-4 is sent without an answer.
10. **Gold pool if the RC-08 check fails:** accept refuse-only deposits? Open, waits for G2. Default: accept, send UR-3.
11. **Native option defaults (RC-11):** PD2 parity or loader defaults? Open. Default: PD2 parity for every key;
    `item_percent_stat_fix` needs PD2 evidence first.
12. **Upstream contact.** Open. Default updated: post the draft comments on #16 and #20 and send UR-4 and question 8 now; the #14
    comment, UR-6, UR-8 and question 7 later in one batch; UR-3 and UR-7 only if their checks fail. Question 1 is answered and is
    not sent.
13. **Slots.** Partly resolved: one target and one control exist for PD2R. Open: a second target for the TCP/IP check, and a
    d2r-tools pair. Default: add them when stage 1 starts.
14. **A release for 1.4.0 during the alpha with multiplayer covered by notes only?** Open. Default: yes.
15. **New. Approve gate G2:** a diagnostic build whose guard accepts the 1.4.0 image, for the test slot only, never released,
    about 3 days of research beside stage 0? Default: yes.
16. **New. Save protection for players:** (a) warning only; (b) warning plus a launcher copy of the save folder whenever the
    detected loader version changes; (c) a separate save path for 1.4.0? Default: (b). Not (c): nobody has checked that a save
    path can differ per loader, and it would need its own copy step.
17. **New. Ship the off-list stopgap** (three parts off by a mod config file, which stops the fault on join)? Default: no. The
    file is plain mod config, so by this lane's reading it would switch those parts off on 1.3.1 as well (not tested), and it
    makes 1.4.0 playable enough to convert saves while most of PD2R is off. Keep it for test slots and for support answers that
    carry the save warning. The code fix (P3) replaces it.
18. **New. Exit fault R2-EXIT-1:** blocking for a release that lists 1.4.0? Default: bisect now; blocking until the cause is
    known; if it is the loader's and saves stay complete, release with a note and report upstream after approval.
19. **New. Approve the deferral list of section 5** (boss aura to UR-4 with a limit, player trust to #19, unreleased d2r-tools
    plugins to #16, companions to their authors)? Default: yes, with the triggers stated there.

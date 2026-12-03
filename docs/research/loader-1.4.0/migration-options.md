> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

# Loader 1.4.0 migration options (Lane M)

Request `loader140-M`, revision M3. Decision document for the owner. **Nothing here is implemented, filed or sent upstream.**
Built on the lane files in `lanes/`, [change-index.md](change-index.md), [remediation-classes.md](remediation-classes.md) (rows
`RC-nn`), [upstream-requests.md](upstream-requests.md) and the third review [lanes/v-review-3.md](lanes/v-review-3.md) (findings
`V3-nn`). Consolidated views by lane K (older than runtime phases R2 and R3): [matrix.md](matrix.md), [findings.md](findings.md),
[report.md](report.md). The proposed work breakdown is in [epic.md](epic.md).

> **Superseded in part, 2026-12-02.** The owner approved adoption of loader 1.4.0-beta at ABI 5 and chose an implementation-first
> migration on `migration/loader-1.4.0`. Text below about a gate, "gate passed", decision 21 or "after the go" is history; G-1 to G-8
> are acceptance criteria. Current brief: [handoff-migration.md](handoff-migration.md).

Evidence labels: **runtime** = seen in a game slot with the audited build (lane R); **log** = a log of another PD2R build;
**static** = sources, headers, binaries, byte comparison; **third-party** = stated by the vendor or in upstream issues, not
checked here.

## Decision under the owner's policy

Owner policy (2026-12-02, binding): PD2R is in alpha and gives no backwards-compatibility guarantee between loader versions or
between its own versions. It targets exactly one loader version. No release supports two loaders.

1. **Recommendation:** a clean, gated cutover. The current release line is the last for 1.3.1-beta. The next loader-relevant
   release is for 1.4.0-beta only, built at plugin ABI 5. Superseded 2026-12-02: adoption is approved; see the banner above.
2. **Cutover gate (section 6.3):** a diagnostic build with the engine parts on, a harness that works on 1.4.0 (or the owner at
   the controls), and a paired feature sweep of every save-writing rule. Reason: no build with the parts on has run on 1.4.0
   (165 of 226 hook sites unseen, runtime), and after the cutover there is no loader to fall back to.
3. **Effort:** about 45 to 47 engineer-days: about 13 before the gate, about 9 for the gate, about 24 after it. About six
   calendar weeks on one game lane. 54 to 59 if RC-07 and RC-08 fail.
4. **Players meanwhile:** 1.3.1 players stay on the current release. 1.4.0 players cannot use PD2R's plugins until the cutover;
   the trust dialog's "Start without plugins" runs the mod's data alone and converts saves (runtime).
5. **Interim notice:** worth it as a short text on the README and the release page (under half a day). A launcher message is
   not: it needs a launcher release and is moot at the cutover, when "update your loader" becomes the right advice.
6. **Still the owner's choice:** when to cut over (settled by the 2026-12-02 directive; decision 21 superseded), whether content releases continue on 1.3.1 until then (20), the
   image-check rule and its scope in the toolkit (22), which companions ship in the first 1.4.0 release (8).

## 0. What changed in revision M3

| Input | Change here |
|---|---|
| Owner policy: one loader, no compatibility promise | The two-loader overlap, the one-binary default, the two-loader check set, the launcher save copy and save protection as a gate are removed. One-way saves become a release-note line. Boss aura is built with `decideAura` at ABI 5, not deferred |
| V3-01 | Removed the claim that the fault on join keeps saves safe. A converting path exists today through "Start without plugins" |
| V3-02, V3-03, V3-18 | The guard is not keyed on the shared debug record. The expected stamp becomes `0x69a774a9`, the guard stays fail-closed, and a second check covers the loader build (section 4.5, decision 22) |
| V3-04 | R2-6 showed that the service tables are served. No wrapper call, listener or `TownChanged` event was exercised; the probe is extended and is part of the gate |
| V3-05, V3-06 | "Cannot play at all" and "no save protection exists" are corrected |
| V3-08 | The off list has no loader condition (by code) and is a test-slot tool only |
| V3-09 | Three of the parts that are off need RC-03, not RC-01 |
| V3-11 to V3-15, V3-25 | Acceptance criteria, blocked-by and critical path fixed in [epic.md](epic.md); engineering calls removed from the owner decisions; hidden defaults stated with their source |
| Runtime phase R3 | The exit fault on close is not a PD2R plugin. It is among three companions. The target slot is back on 1.3.1; a 1.4.0 slot needs the owner's approval of the trust line again. Locking a slot copies the harness back in, which stops a 1.4.0 game |

## 1. Evidence base and its limits

| Kind | What it covers | Source |
|---|---|---|
| Runtime | 1.3.1 control smoke with all plugins (pass). 1.4.0 with all plugins: start in 7.3 s, per-part state, fault on join, a stable town session with three parts on the off list, save, exit, reload. Town panels by keys. Memory differential with plugins on both loaders. Config and stash files across the first sessions. Save round trip from 1.4.0 back to 1.3.1 on copies. Probe plugins at ABI 4 and ABI 5 (load result and service table sizes only). Exit bisect at the menu | lane R, phases R1 to R3 |
| Log | The owner's 1.4.0 install: two sessions that ended in graphics start-up. Not the audited build | A2, v-review-1 |
| Static | Everything else: the behaviour of every part the guard keeps off on 1.4.0, item events, client commands, stash and item rules, most UI parts, companions in play, multiplayer | A1, A2, B1, B2, B3, C, D, E |
| Third-party | Vendor changelog and site; upstream issues #12 to #21 | loader site, upstream tracker |

**The gap that matters most (V3, runtime R2-3):** no build with the engine parts on has run on 1.4.0. 165 of 226 detour sites and
every item and stash rule are unseen there. Four detour sites near changed bytes are not attributed to a plugin part. The target
slot had no clicks, no console and no cheats (R-BLOCK-2), so no feature was used in play on 1.4.0, only loaded.

Loader-independent on game build 95032, so no option changes them: Cast Triggers is inert (C2-01, #2540; same refusal on 1.4.0,
runtime), the Buff HUD Blood Golem opt-out is gone (C2-11).

## 2. How players get the loader

Under the policy this no longer decides the plan. It only shapes the interim notice.

| Question | What is known | Evidence |
|---|---|---|
| Who installs the loader? | Not PD2R. The launcher checks version and hash and never installs it | static (E-06, E-11) |
| What does the official site offer? | One installer, labelled 1.4.0-beta. No older version or version choice on the pages read | third-party, read 2026-12-02; whether 1.3.1 can still be installed is unknown |
| Does a 1.3.1 game push the update? | It shows a non-blocking "Update Available" panel at the menu | runtime (R-SMOKE-C); in-place update unknown |
| What happens to a PD2R player on 1.4.0 today? | Launcher: unsupported, Play blocked. Started directly: a trust dialog. "Allow": most parts off, fault two seconds after joining a game. "Start without plugins": the mod's data runs without its rules, and Save and Exit converts the saves | static (E-06), runtime (R-SMOKE-T1, R2-1, R2-2, R1 no-plugin session) |
| What does 1.3.1 do with converted saves? | It does not list a converted character, and a converted shared stash makes it refuse every character of the save folder until the stash file is restored. The loader's own backup holds the originals from the first 1.4.0 save | runtime (R2-5); the ten-session rotation of that backup is static only |

Working assumption: a new player gets 1.4.0. Until the cutover that player can run PD2R's data without its engine parts, not
PD2R as designed (V3-05).

## 3. The four options under the policy

The policy fixes the end state: one loader, and that loader is 1.4.0-beta. It removes the hybrid of revision M2 (both loaders
listed from one binary). What it leaves open is **when** to cut over and **what must be true first**. The four options are kept
because the owner asked for them; under the policy they differ only in timing.

Phases used below. Days are the RC rows of remediation-classes.md, regrouped and adjusted by this lane (section 4.2).

| Phase | Content | RC rows | Days |
|---|---|---|---|
| 0 Before the gate (loader-neutral, merges on the 1.3.1 line) | Start, stop and exit checks that work on 1.4.0; slot lock that does not copy the harness into a 1.4.0 slot; a harness that does not write into D2RCore; native parts fail closed on an unknown image; altar page registered outside the part gate; interim notice; a 1.4.0 target slot with the trust line; the exit fault isolated to one companion | RC-41, RC-40, RC-02, RC-09, RC-22, part of RC-24, R2-EXIT-1 | about 13 |
| G The cutover gate (throwaway build, nothing merged) | Diagnostic build with the engine parts on; ABI 5 probe of one listener per new service, one client command wrapper, `TownChanged` and the aura choice; paired feature sweep with every save-writing rule | RC-07, RC-08, RC-10, RC-12 checks; probes X5 and V3-04 | about 9 |
| 1 The cutover build (the development branch leaves 1.3.1 at its first merge) | SDK pin at `27491ca` with manifests at ABI 5; expected stamp `0x69a774a9`, scoped per toolkit consumer, plus a loader identity check; the six unresolved addresses; padlock through the client command wrapper; shared life through Combat and Stat; boss aura through `decideAura`; native option choices; companion manifest; guards of the released d2r-tools plugins; release metadata for 1.4.0 only; repeat of the sweep on the release candidate | RC-13, RC-01, RC-03, RC-04, RC-05, RC-06, RC-11, RC-20, RC-23, RC-30 (released), RC-32, RC-21, RC-25 note | about 24 |
| 2 After the release | Same-version TCP/IP check before the first multiplayer release; unreleased d2r-tools plugins; adoption of upstream identity or start-signal fields when they exist | RC-25 check, RC-31, part of RC-30 | not sized here |

### Option A: remain on 1.3.1-beta

- Allowed by the policy: the one loader stays 1.3.1. No cutover date.
- Cost: every new install lands on 1.4.0 and cannot run PD2R as designed. Upstream has left the 1.3.1 line. Each new hook is
  written for an image identity that will be replaced.
- Under the policy A is not a plan. It is the state until the integration merge (directive 2026-12-02).

### Option B: cut over now

- Merge the stamp swap and ABI 5 now, fix what shows up, release for 1.4.0 as soon as it builds and smokes.
- Saves about 3 days (no diagnostic build). The development branch stops serving 1.3.1 at once, so no further release reaches
  today's players until the 1.4.0 release is ready.
- Risk: the first real run of 165 hook sites and of every stash and item rule happens on the branch that has no way back. A wrong
  write to stash gold, extra tabs or the altar page reaches every player's save (V3).

### Option C: gated cutover

- Phase 0 on the 1.3.1 line, then the gate with a throwaway build, then phase 1 and a 1.4.0-only release. Never two loaders.
- Content and data releases can continue on 1.3.1 until the first phase 1 merge (decision 20).
- If acceptance fails, nothing has moved in `next`: the line is still on 1.3.1 and the estimate is redone with real data.

### Option D: defer until upstream SDK capabilities exist

- Nothing upstream is needed for a 1.4.0-only release. Ten upstream issues (#12 to #21) are open without a maintainer answer and
  nothing was released after `27491ca` (third-party, lane U).
- With ABI 5 allowed, the one request that mattered for parity (aura choice without the ABI gate, UR-4) is no longer needed.
- D is right only for single rows where waiting costs nothing (section 5).

**What the policy selects:** the end state of B, reached in the order of C. Recommended: **C, the cutover (the gate is now acceptance, 2026-12-02).** A is the
waiting state, B is C without the gate, D is a per-row tool.

## 4. Comparison

### 4.1 Table

| Criterion | A stay on 1.3.1 | B cut over now | C gated cutover | D defer for upstream |
|---|---|---|---|---|
| Engineering effort (engineer-days) | about 5 now (fail-closed, altar page, notice); the rest stays owed | about 42 to 44; 51 to 56 with the fallbacks | about 45 to 47; 54 to 59 with the fallbacks | about 5 now; about 40 later, date unknown |
| Calendar (this lane's estimate) | 1 week | 4 to 5 weeks, no 1.3.1 release in that time | about 6 weeks; 1.3.1 releases possible for the first 3 | 1 week now; later like C |
| Technical risk | low now; grows with every hook written for the old image | high: first run of 165 sites and all save-writing rules on a branch with no way back | medium: the same unknowns are met in a throwaway build first | low now; later the same as C |
| Feature parity at the first 1.4.0 release | none (no 1.4.0 release) | same content as C, less verified | PD2R's own rules verified by the sweep; companions that refuse or run reduced are dropped and listed as deviations | none until the migration |
| Player impact | 1.3.1 players unchanged; 1.4.0 players without PD2R's engine parts indefinitely | 1.3.1 players frozen on the current release for 4 to 5 weeks, then must update the loader; saves one-way | 1.3.1 players keep getting content releases until the cutover, then must update the loader; saves one-way | as A |
| Maintenance burden | none new | every loader update turns the parts off until PD2R lists it (section 4.5) | as B | lowest later only if upstream delivers; nothing is promised |
| Opportunity cost | 1 week of two lanes | plugin lanes and the game lane taken for 4 to 5 weeks | about 2 weeks for phase 0, then plugin lanes and the game lane mostly taken for 4 weeks | as A now; the rest postponed |

### 4.2 Engineering effort

- Base: remediation-classes.md section 4, 45 days if every "verify first" row passes, plus 9 to 12 if RC-07 and RC-08 fail. One
  experienced plugin developer; review and town-only checks included.
- This lane's adjustments under the policy (my estimates):

| Change | Days | Why |
|---|---|---|
| No two-loader release (RC-14), no launcher save copy, no size-check helper, no second code path in RC-04 and RC-05 | minus about 5 against revision M2 | policy; V3 policy section |
| Boss aura (RC-06) required again, at ABI 5 | plus 3 against M2 | policy |
| Unreleased d2r-tools plugins and RC-31 stay deferred | minus about 2 | no player has them |
| Config form (RC-20) is a check; notes shrink to a notice and release-note lines | minus about 2 | runtime R2-4; policy |
| Loader identity check beside the stamp | plus about 1 | V3-02, section 4.5 |
| Gate research: diagnostic build, extended probe, sweep preparation | plus about 3 | V3 gap |
| Repeat of the sweep on the release candidate | plus about 2 | the gate build is thrown away |
| Exit fault: one or two more starts | plus under 0.5 | runtime R3-1 |

  Net: about 45 to 47 days.
- Excluded: waiting for the owner, companion authors and upstream; any in-house rebuild of a companion; whatever the 165 unrun
  sites reveal. There is **no upper bound from evidence** until the gate has run.
- Calendar assumptions (not measured): at most five implementers, one game slot lane, hook and address work on the strongest
  model tier, a reviewer per PR. The game lane sets the pace.

### 4.3 Feature parity on 1.4.0

Companions (runtime R2-1 for the load state, R3-1 for the exit; behaviour in play not seen):

| Feature | Companion | State on 1.4.0 | Proposal for the first 1.4.0 release |
|---|---|---|---|
| Stash search | Pyre Stash Search | refuses to load | drop from the manifest; deviation |
| Roll values, tiers, always-show toggle | Item Roll Ranges | refuses to load | drop; native ranges cover part of it |
| Old mercenary's gear back on hire | Mercenary Drop On Hire | refuses to load | drop; native option replaces it |
| Paladin auras on the left button (PD2 parity) | Left Click Auras | loads, three failed patches, every aura feature off, move-only clicks on | drop unless the owner keeps it; deviation |
| Controller extras | Controller QOL Updates | loads, two failed patches, several modules off | owner's call after a controller check; default drop |
| Skill on cast and on block | Cast Triggers | loads and refuses itself (same on 1.3.1) | drop; #2540 handles it |
| Loot filter, buff timers, pet persistence | Pyre Loot Filter, Buff HUD, Bind And Summon | load without a problem line; **one of them, or a pair, causes the exit fault** | must load cleanly; the cause is isolated before release (decision 18) |
| Ethereal rules, affix minimum | Ethereal Item Rules, Progressive Affixes | load without a problem line | must load cleanly and be tried in play |
| Damage and potion counters | the two bundled d2r-tools plugins | load, counters on at the same addresses | keep; try in play |

PD2R's own features:

- Off on 1.4.0 until the guard accepts the image (runtime): about 30 parts of core-events (the lane file counts 30 and names
  29), 13 of core-rules, 7 of core-ui, the settings host. They are expected back with RC-01, **except three** (wanderer, mercai,
  descdam) that need `RecordOffsets` from RC-03 (V3-09). None has run on 1.4.0.
- Need work beyond the guard: padlock (runtime: the server message dispatch is gone from its place; RC-04), boss aura (runtime:
  fails closed; RC-06; whether PD2's second aura can be expressed is not shown, probe X5), shared life of the final boss pair
  (static; RC-05), six unresolved addresses (runtime; RC-03).
- Verify first: crushing blow, open wounds, thorns, slow (RC-07); stash gold pool and map item use (RC-08); UI parts (RC-12).
  Seen by keys in town (runtime R2-7): character sheet, skill tree, automap and pause menu equal the control; stack quantity
  numbers missing, the padlock icon closed, one ground effect missing.
- Save-writing rules never seen on 1.4.0: stash gold above 2,500,000, extra stash tabs in use, the altar page with an item, the
  materials limit, cube, sockets, corruption.

Gained on 1.4.0 (third-party changelog, static SDK diff): unchanged list. For developers, the service tables for ChatCommand,
Combat and Stat and the larger Lifecycle, Network and Widget tables are served (runtime R2-6). Whether a listener fires or a
wrapper is called for a PD2R plugin is not shown yet (V3-04).

### 4.4 Player impact

| Group | Until the cutover | At the cutover |
|---|---|---|
| Players on 1.3.1 | stay on the current release; content releases continue if decision 20 says so | the launcher reports their loader as unsupported and points to the official download, which is then right. ABI 5 plugins are refused by 1.3.1 with a clear loader message (runtime R2-6). After updating, the first save converts their characters and shared stash; there is no way back except the loader's backup. One release-note line says so |
| Players on 1.4.0 | cannot use PD2R's plugins. "Allow" leads to a fault on join. "Start without plugins" runs the data alone and converts saves | PD2R works, with the listed deviations. A trust prompt appears once per release that changes a plugin file (runtime R-SMOKE-T1); player handling waits on upstream #19 |
| Everyone | closing a 1.4.0 game with the companion set ends with exit code `0xC0000409` (runtime R3-1); what a player sees is unknown | resolved or listed before release |

Multiplayer: 1.4.0 joins only 1.4.0 (static, third-party). With one loader per release this is no longer a split inside PD2R.

### 4.5 Future maintenance burden

- **The image guard, and its open weakness.** Under the policy the guard keeps its shape: one expected stamp, every part off on
  any other (AGENTS.md rule, ADR 0004). The expected value becomes `0x69a774a9` (V3 policy section).
  - Scope: the value comes from the toolkit's shared header (`build_guard.h`, `rvas_93847.h`, static). Changing it there moves
    every toolkit consumer off 1.3.1 at once. It must become a value each consumer sets, with the default unchanged, so that
    PD2R opts in with its pin bump and no other consumer is moved silently (decision 22).
  - Weakness: `0x69a774a9` is the game's own link stamp. Loader 1.3.1 hid it behind its own header; 1.4.0 exposes it. It
    identifies the game build, not the loader build, so a later loader on the same game build will most likely pass the guard
    although it may have taken over more sites. The old guard refused 1.4.0 only because it compared the loader's stamp.
  - Second check, options: (a) the identity of the loaded D2RCore module (its PE stamp), available today without upstream;
    (b) the loader version export in `core_exports.h` (header only, not run by this audit); (c) the identity field asked for in
    upstream #16 (does not exist). **This lane's judgment: (a) with a list of accepted values is required before the release**,
    about one day. Without it the rule "unknown build, every part off" silently stops holding at the next loader update, on a
    line with no fallback loader. (b) is logged beside it. (c) replaces both later.
- **Cost of fail-closed with one loader.** The installer always installs the newest loader, and a 1.3.1 game advertises the
  update. With the second check in place, every loader update turns PD2R's engine parts off for players who update, until a PD2R
  release lists the new loader. Upstream shipped twelve versions in about seven months (third-party). Each one costs a
  qualification run: lane U prices it at up to 8 days; with the gate tooling in place this lane expects 2 to 4 for a small
  update. This is the standing price of the policy plus the image-check rule; decision 22 offers the alternative.
- **Home-made hooks against SDK APIs.** 213 hook and patch sites and 70 table slots (static). The cutover moves the padlock, the
  shared life rule and the boss aura to SDK APIs; the rest is mod content no upstream request would replace.
- **Third-party dependence.** Eleven bundled companions from five authors. Dropping the ones that refuse removes the dependence
  for the first release, at the price of the deviations in 4.3.
- **Agent testing.** The harness cannot be loaded on 1.4.0 (runtime R-HARNESS-1, again in R3-1 when the slot lock copied it
  back). Upstream #18 (third-party) reports a start that stops about once in 25 starts; automation must expect it.

### 4.6 Opportunity cost against the roadmap

Tracker read 2026-12-02: 70 open issues, 25 `ready-for-agent`, no open milestone.

| Stream | Items | Effect of a gated cutover |
|---|---|---|
| Release cadence | two alpha releases on consecutive days; the next release PR open | content releases can continue on 1.3.1 for about three weeks, then stop until the 1.4.0 release (about three more) |
| Repository audit follow-up | #2597 closed; #2614 open | overlap, not slip: RC-02 is the same work |
| Restructuring | next/main cutover #2444, on hold | independent; loses lanes for about 2 weeks |
| Engine address policy | #1080, #2143 | overlap: RC-01 and RC-03 push the same way |
| Multiplayer | #2127 and its sub-issues | the wrappers replace the hooks under #2133 and #2136; pause those issues until phase 1, or they are done twice. Estimated slip 3 to 5 weeks |
| Alpha exit | roadmap P15 (#247) | slips by the plugin-lane time taken, about 4 to 6 weeks |
| Maps, art, data | pipeline and artwork issues | not slowed before the cutover; after it they release only with the 1.4.0 build |

No tracker item is titled "functional audit" or "restructuring"; this lane mapped them to #2597 and its follow-ups, #1817 and
#2444. The slips are estimates, not measurements.

## 5. Defer to upstream or build now (when only 1.4.0 matters)

Nothing has been posted upstream. Lane U's drafts need the corrections V3-19 to V3-22 before any post.

| Row | Upstream item | Verdict | Why | Trigger that ends a wait |
|---|---|---|---|---|
| RC-01 image guard | #16 identity field | **Build now** with the stamp and the D2RCore identity check | waiting blocks everything | adopt the field when #16 ships (S) |
| RC-02 fail-open calls | #16 | **Build now** | the fault on join must not return at the next loader update | none |
| RC-04 padlock, RC-05 shared life | none | **Build now** in phase 1, after the probe shows a wrapper call and a listener | the old dispatch site is gone; the tables are served | none |
| RC-06 boss aura | UR-4 not needed any more | **Build now** with `decideAura` at ABI 5 | policy | none. If probe X5 shows the second aura cannot be expressed: list it as a deviation and ask upstream for that, not for UR-4 |
| RC-13 SDK pin | #17 tag | **Build now** at `27491ca`, ABI 5 | the tag is a convenience | re-pin when the tag exists |
| RC-41 start line, RC-40 harness input | #20 | **Build now.** Harness time-boxed: one day of spike, four in all | the gate needs clicks | if the spike fails: the gate runs with the owner at the controls, and the #20 comment is the one upstream item worth pressing |
| RC-22 trust prompt for players | #19 | **Wait** | nothing safe can be built; writing the trust line for players would switch the check off | #19 ships; no date needed |
| RC-23 companions | #16, #12, the authors | **Do not wait.** Drop what refuses or runs reduced from the first 1.4.0 release | the release cannot depend on five authors | an author's 1.4.0 build brings the entry back |
| RC-30 unreleased d2r-tools plugins, RC-31 | #16 | **Defer** | no player has them | the plugin's first release, or an answer on #16 |
| RC-08b gold pool cut | UR-3 | **Wait for the gate.** If RC-08 fails: refuse-only deposit, then send UR-3 | only matters on failure | the gate result |
| RC-07 fallback | UR-7 | **Wait for the gate.** If RC-07 fails: build on the Combat service at once | core item rules | the gate result |
| RC-10 pools | #14 | **With the sweep** | low value | none |
| Exit fault R2-EXIT-1 | none | **Isolate now** (one or two starts) | it is a companion, not PD2R (runtime R3-1) | the result; then drop, keep with a note, or report to the author |
| UR-6, UR-8, question 7 | new | later, one batch | no row waits on them | owner approval |
| Question 8 (save downgrade) | new | **Drop** | the policy gives no way back by design | |

Summary of [remediation-classes.md](remediation-classes.md) section 4 (classes unchanged; RC-14 falls away under the policy):

| Class | Rows | Days |
|---|---|---|
| 1 Configuration or data | RC-11, RC-20, RC-22, RC-23, RC-24, RC-25 | about 4 |
| 2 Straightforward compatibility fix | RC-01, RC-02, RC-03, RC-07, RC-08, RC-09, RC-10, RC-12, RC-13, RC-21, RC-30, RC-32, RC-40, RC-41 | about 30 |
| 3 Migration to an existing SDK API | RC-04, RC-05, RC-06 now; RC-31 deferred | about 9 |
| 5 Missing upstream capability | none required; RC-08b conditional | |
| Not yet an RC row | exit fault R2-EXIT-1; gate research; release-candidate sweep | about 5.5 |

## 6. Recommendation

### 6.1 What is recommended

**Option C, the gated cutover.** Do phase 0 now on the 1.3.1 line. Run the gate with a throwaway build. Cut the development
branch over only when the gate passes. Release for 1.4.0-beta only, at ABI 5, with the companions that load cleanly.

Reasons:

1. **The policy removes the reasons for anything more complicated.** No overlap, no second code path, no save protection as a
   gate. What is left is one question: is PD2R with its parts on correct on 1.4.0?
2. **That question has no evidence yet.** 165 hook sites and every save-writing rule are unseen on 1.4.0 (runtime R2-3). The
   favourable signs are real but indirect: same game build under both loaders, 63 installed detours with none on changed bytes,
   no integrity stop, config and stash pages kept (runtime).
3. **After the cutover there is no loader to fall back to.** A wrong write reaches every save. A throwaway build in a test slot
   finds it for about three extra days.
4. **The gate also keeps today's players served.** Until the first phase 1 merge the branch still releases for 1.3.1.
5. **Nothing upstream is needed, and nothing upstream has moved.**

### 6.2 Critical blockers

| # | Blocker | Status | Blocks | Who can lift it |
|---|---|---|---|---|
| 1 | No build with the engine parts on has run on 1.4.0 | open (runtime R2-3) | the cutover | the gate (M-PD-20) |
| 2 | Harness cannot load on 1.4.0; `start` and `stop` unreliable; slot lock copies the harness back in | open (runtime R-HARNESS-1, R3-1) | the gate's feature sweep by an agent | RC-40, RC-41; else the owner at the controls |
| 3 | No slot is on 1.4.0; the trust line went with the restore | open (runtime R3-2) | every 1.4.0 run | owner (decision 3) |
| 4 | Guard scope and second check: the stamp lives in a shared toolkit header and does not tell loader builds apart | open (static, V3-02, V3-03) | the release | decision 22; about one day of work |
| 5 | Exit fault from a companion: Bind And Summon, Buff HUD or Pyre Loot Filter, or a pair | open, narrowed (runtime R3-1) | a clean release | one or two more starts; then decision 18 |
| 6 | Three companions refuse, two run reduced; five authors | open (runtime R2-1) | parity, not the release, if they are dropped | decision 8 |
| 7 | Padlock dispatch gone, boss aura fails, six addresses unresolved, services shown as tables only | open (runtime; V3-04) | the release | phase 1; the probe in the gate |
| 8 | No maintainer answer on #12 to #21 | open, not blocking | only the waits of section 5 | owner approval to post |

No longer blockers: availability of 1.3.1 (the policy does not need it), one binary for two loaders (not wanted), save
protection (a release-note line), the start-up end of CI-BIN-13 (not reproduced in the slot, runtime; three starts stay in every
check).

### 6.3 The cutover gate and its pass criteria

> **Superseded 2026-12-02 (owner directive, [handoff-migration.md](handoff-migration.md)).** Adoption of loader 1.4.0-beta at ABI 5
> is approved. G-1 to G-8 below are now migration acceptance criteria (targeted validation during implementation, one
> consolidated regression sweep before the integration merge), not an adoption gate. The "Gate result" table no longer decides
> whether to cut over; its rows say what to fix or decide before acceptance.

**Setup.** One target slot on 1.4.0 with the trust line; one control slot on 1.3.1; the same commit in both. The target runs a
diagnostic build: the audited code with the expected stamp `0x69a774a9` and its addresses re-found, parts on. Test slot only,
never released, deleted after the gate. Clicks, console and cheats come from the harness (M-TH-01); if that fails, from the
owner at the controls with the same checklist.

| # | Criterion | Pass |
|---|---|---|
| G-1 | Starts | five consecutive starts reach the menu with the asserted plugin count; one retry allowed and logged (third-party #18); no integrity stop |
| G-2 | Hook sites | detour count on the target equals the control's 226 minus an itemised list; every site on or next to bytes 1.4.0 changed is attributed to a part, including the four unattributed ones; a memory comparison with plugins shows no PD2R write inside loader-changed bytes |
| G-3 | Stability | join, ten minutes in town, one run outside town in a PD2R slot, Save and Exit, reload, three times; no fault line in any plugin log; no loader crash report; clean exit with the four PD2R plugins alone |
| G-4 | Save-writing rules, on copies, same steps on control and target | after Save and Exit and reload the result equals the control's: all stash pages and their items; a deposit above the gold pool cap; a personal stash above 2,500,000 gold; an item on the altar page; stack and materials limits; one PD2R cube recipe; one socket and one corruption; one map item used; mercenary gear |
| G-5 | Item and combat rules (RC-07) | crushing blow, open wounds, thorns and slow each equal the control against the same target |
| G-6 | Client commands and UI (RC-08, RC-12) | gold pool and map use equal the control; pad binds, hotkeys, tab tips, monster parts, settings rows, visible stash tab count pass a paired sweep; tooltips and monster name plates judged by the owner |
| G-7 | SDK probe at ABI 5 | a Combat listener fires; a Stat call answers; a client command wrapper sees a command; a `TownChanged` listener registers and fires; `decideAura` gives a boss PD2's aura, and the second aura if it can |
| G-8 | Companions kept for the release | each loads without a refusal or failed-patch line and is used once in play; the exit fault is isolated to a named companion |

How G-4 is compared: with the save tools if they can read version 6 files, else by inspection in game. Whether the tools can read
version 6: they cannot; toolkit #386 refuses version 6 files.

| Gate result | Then |
|---|---|
| G-1 to G-4 pass; at most two rows of G-5 and G-6 fail, each with a sized fix; G-7 passes for the wrapper and both listeners | **cut over**: merge phase 1, starting with the pin bump |
| Any unexplained difference in G-4 | **no cutover.** Find the part, fix or switch it off by decision, repeat G-4 |
| A fault or integrity stop on a PD2R write that is not isolated to one part within a day; or G-2 falls short by unexplained sites; or more than two rows of G-5 and G-6 fail | **stay on 1.3.1**, re-estimate with the data |
| G-7 fails for the wrapper or a listener | padlock or shared life has no SDK route: owner decides between a deviation and an upstream request before the cutover |
| G-7 shows no second aura | cut over; the second aura is a listed deviation and an upstream request |
| The harness spike fails | the gate runs with the owner at the controls; slower, not blocked |

### 6.4 Worth doing before the gate under every option

Proposals. None is done.

| # | Action | Why | Size |
|---|---|---|---|
| P1 | Interim notice on the README and the release page: the current release supports loader 1.3.1-beta only; on 1.4.0 the plugins do not work; "Start without plugins" runs without PD2R's rules and converts saves that 1.3.1 then refuses; a 1.4.0 release is in work | runtime R2-2, R2-5, V3-01 | under half a day |
| P2 | Owner checks the own save folder for version 6 files and keeps a dated copy | runtime R2-5; the backup rotation count is static only | minutes |
| P3 | Native parts fail closed on an unknown image (with open #2614) | runtime R2-2 | about 3 days |
| P4 | Register the altar page whenever core-events loads | static D-02: item loss, not compatibility | about 1 day |
| P6 | Slot setup refuses a silent loader change; slot lock does not copy the harness into a 1.4.0 slot; save tools report an unknown version word | static E-03, D-09; runtime R3-1 | about 1 day |

Dropped under the policy: launcher guidance change (P5), launcher save copy (P10), 1.3.1 file archive for players (P8),
companion tracking as a gate (P9). The off list is a test-slot tool only: it has no loader condition (static, V3-08), and the
log names its file `core-events-off.txt` while the file read is `core-maps-off.txt`.

### 6.5 What must still be learned, cheapest first

| # | Question | How | Cost |
|---|---|---|---|
| 1 | Which companion causes the exit fault? | one or two more starts at the menu on a 1.4.0 slot | under half a day |
| 2 | Can the harness work on 1.4.0? | one-day spike | 1 day |
| 3 | Do a wrapper call, the listeners, `TownChanged` and the aura choice work? | ABI 5 probe (G-7) | half a day to a day |
| 4 | Do all sites install and hold with the parts on? | diagnostic build, G-1 to G-3 | 1 to 2 days |
| 5 | Are the save-writing rules correct on 1.4.0? | G-4 on copies | 2 days |
| 6 | RC-07, RC-08, RC-12 | G-5, G-6 | 3 to 4 days |
| 7 | Which companions are worth keeping? | G-8 | 1 day |
| 8 | Same-version TCP/IP with PD2R's channels | two target slots, after the release | half a day |

### 6.6 Confidence

| Part of the recommendation | Confidence | Why |
|---|---|---|
| Do not cut over before a build with the parts on has passed the sweep | high | runtime: nothing of that kind has run; no fallback loader |
| Phase 0 is worth about 13 days whatever happens | high | each item is a runtime finding or blocks the gate |
| A cutover to 1.4.0 is feasible | medium | favourable runtime signs, all indirect |
| Padlock, shared life and boss aura have an SDK route | medium to low | tables served; no call or listener exercised (V3-04); X5 not run |
| The 45 to 59 day range | low to medium | RC-01, RC-02, RC-04, RC-06 confirmed in content; the rest static |

## 7. Owner decisions needed

Numbering is stable. "Settled" means the owner's policy decides it.

**2026-12-02: the owner approved the default of every decision that was still open below (5, 10, 11, 14, 18, 21, 23, and the
second slot of 13).**

1. **Hold the released line on loader 1.3.1.** Settled: the current line stays on 1.3.1 and is its last. Timing: the 2026-12-02 directive (integration branch, then the acceptance merge).
2. **Phase 0 work (section 6.4).** Settled 2026-12-02: approved; brief in [handoff-pregate.md](handoff-pregate.md). Merging the guard fix into #2614 is an engineering call, not a decision.
3. **Trust line for a 1.4.0 test slot.** Settled 2026-12-02: approved for Slot5, test slot only. Before that: the slot was restored to 1.3.1 and the line is gone (runtime R3-2).
   Default: approve it for one target slot; never for players.
4. **How players get the loader.** No longer decides the plan. Only the wording of the interim notice depends on it.
5. **Check and copy the owner's own save folder.** Settled 2026-12-02: default (yes) approved. The "ten backup sessions" figure is static, not measured.
6. **G1 experiment set.** Superseded by runtime phase R2.
7. **End state for 1.3.1.** Settled by policy: one loader; 1.3.1 ends with the current release line; no overlap.
8. **Companions in the first 1.4.0 release.** Settled 2026-12-02: yes, ship only what loads cleanly (Pyre Loot Filter, Buff HUD, Bind And
   Summon, Ethereal Item Rules, Progressive Affixes, the two counters); drop Pyre Stash Search, Item Roll Ranges, Mercenary Drop
   On Hire, Left Click Auras, Controller QOL Updates and Cast Triggers, each as a deviation; bring an entry back when its author
   ships a 1.4.0 build. No in-house rebuild.
9. **Boss auras.** Settled by policy: `decideAura` at ABI 5, in the cutover build. If the probe shows PD2's second aura cannot be
   expressed, it comes back as a deviation to approve.
10. **Gold pool if RC-08 fails at the gate:** accept refuse-only deposits? Settled 2026-12-02: default (accept, send UR-3) approved.
11. **Native option defaults (RC-11).** Settled 2026-12-02, default approved: PD2 parity for every key; `item_percent_stat_fix` needs PD2 evidence.
12. **Upstream contact.** Settled 2026-12-02: approved; posted the #16 and #20 comments and new issues #22 (damage event) and
    #23 (config sync), each naming PD2-Resurrected. Held until a run with the engine parts on: the #14 comment and UR-6. Old default: fix the drafts first (V3-19 to V3-22); then post the #16 and #20 comments; UR-6, UR-8 and
    question 7 later; UR-3 and UR-7 only if their checks fail. UR-4, question 1 and question 8 are not sent.
13. **Slots.** Slot5 is the 1.4.0 target (2026-12-02). Settled 2026-12-02: more PD2R slots may move to 1.4.0, each with the trust line; Slot3 is the second 1.4.0 slot (TCP/IP check, parallel lanes); Slot4 stays the 1.3.1 control until the cutover. Was: which slot becomes the 1.4.0 target, and a second one later for the TCP/IP check. Goes with decision 3.
14. **A 1.4.0 release during the alpha with multiplayer covered by a note.** Settled 2026-12-02: default (yes) approved.
15. **Diagnostic build.** Not an owner decision (V3-25): it is phase work, test slot only. The go or no-go is settled by the 2026-12-02 directive.
16. **Save protection for players.** Settled by policy: one release-note line; no launcher copy.
17. **Off-list stopgap.** Settled: not shipped; test-slot tool only (V3-08).
18. **Exit fault.** Settled 2026-12-02, default approved. It is the Bind And Summon companion, on 1.4.0 and on 1.3.1 alike (#2669); saves stay complete and no dialog shows, so it is kept. Once it is isolated: keep the companion with a
    note, drop it, or report it to its author? Default: keep it if saves stay complete and the player sees no dialog; otherwise
    drop it for the first release. A report to the author needs the owner's approval.
19. **Deferral list.** Settled by policy for the boss aura (not deferred). The rest (player trust to #19, unreleased d2r-tools
    plugins to #16) is engineering scheduling.
20. **New. Releases on 1.3.1 until the cutover:** continue content and data releases from the current line until the first phase
    1 merge, or freeze now? Settled 2026-12-02: continue, bug fixes and hotfixes only (no new features, no PD2 parity
    work); pause plugin issues the cutover would redo (#2133, #2136, boss and padlock work).
21. **New. Cutover go or no-go:** cut over when the gate of section 6.3 passes, or on a date? Settled 2026-12-02: on the gate, no date.
    The go itself waits for the owner's reading of the gate report.
    **Superseded 2026-12-02 (owner directive):** adoption of 1.4.0-beta at ABI 5 is definitively approved; the criteria of 6.3 are
    acceptance criteria for the integration branch `migration/loader-1.4.0`, not an adoption gate.
22. **New. Image-check rule and its scope (V3-03).** Settled 2026-12-02: all three defaults approved. (a) Keep "unknown build, every part off" with the expected stamp
    `0x69a774a9`? Default: yes. (b) Add the D2RCore identity check before the release, knowing that every loader update then
    turns the parts off until PD2R lists it? Default: yes; the alternative is a logged warning only. (c) Make the stamp a value
    each toolkit consumer sets, default unchanged, so no other consumer is moved? Default: yes.
23. **New. d2r-tools loader policy:** Settled 2026-12-02: default approved. Does the suite follow the same single-loader cutover at its next release, or keep ABI 4
    builds that load on both loaders? Default: keep ABI 4 there until a plugin needs a 1.4.0 service; the two plugins PD2R
    bundles already run on 1.4.0 (runtime R2-1).
24. **New. Interim notice:** Settled 2026-12-02: not needed. The patch in progress puts a note in the launcher and the owner
    has posted on Discord.

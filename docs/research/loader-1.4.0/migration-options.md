# Loader 1.4.0 migration options (Lane M)

Request `loader140-M`. Decision document for the owner. **Nothing here is implemented, filed or sent upstream, and no option is
assumed to be right.** Built on the lane files in `lanes/`, [change-index.md](change-index.md),
[remediation-classes.md](remediation-classes.md) (rows `RC-nn`) and [upstream-requests.md](upstream-requests.md) (`UR-n`); their IDs
are cited, not repeated. Consolidated views by lane K: [matrix.md](matrix.md), [findings.md](findings.md), [report.md](report.md).
The proposed work breakdown is in [epic.md](epic.md).

## 1. Evidence base and its limits

What a reader must keep in mind for every number below:

| Kind of evidence | What it covers | Source |
|---|---|---|
| Runtime, this audit | 1.3.1 control smoke with the full plugin set (pass). 1.4.0 with mod data and **no** plugin (pass). 1.4.0 with the plugins: stopped at the trust prompt. 1.4.0 with the test harness: the loader ended the game. Read-only memory dumps of 1.3.1 (with and without plugins) and of 1.4.0 **without** plugins. One d2r-tools plugin at the menu on both loaders. | lane R |
| One log of another build | The owner's 1.4.0 install: 14 of 17 plugins loaded, 3 companions refused, most PD2R engine parts off, two sessions that ended in graphics start-up. The plugin DLLs there are **not** the audited build. | A2, C2, v-review-1 section 0 |
| Static | Everything else: sources, SDK headers, binary strings, byte comparison of dumps. | A1, A2, B1, B2, B3, C, D, E |

- **No PD2R plugin has been observed running on 1.4.0 in this audit** (R-BLOCK-1 trust prompt, R-BLOCK-2 harness). The effort
  figures rest on "about 197 of 213 hook and patch sites need nothing beyond the image guard" (remediation-classes section 1),
  which is a comparison of first bytes and signature windows, not a run.
- Fixed facts used below: the game slots and the released PD2R target run loader 1.3.1-beta on game build 95032 (`release.toml`,
  README fingerprint). Loader 1.4.0 accepts plugin ABI 2 to 5, loader 1.3.1 accepts 2 to 4 (CI-BIN-01). The save upgrade under
  1.4.0 is one-way (D-01, vendor changelog). 1.3.1 and 1.4.0 cannot join each other over TCP/IP (D-06, CI-LOG-03). The launcher
  reports an unlisted loader as unsupported and blocks Play (E-06, v-review-2 check 14).
- Loader-independent losses on game build 95032 (already true on 1.3.1, so no option changes them): Cast Triggers is inert (skill on
  cast and on block, C2-01, open issue #2540) and Buff HUD's Blood Golem aura opt-out is gone (C2-11).

## 2. How players get the loader

This decides whether "stay on 1.3.1" exists for anyone but today's players.

| Question | What is known | Source | Status |
|---|---|---|---|
| Who installs the loader? | Not PD2R. `release.toml` only links the loader site; the launcher checks the loader's version and hash and never installs it; the toolkit downloader "never installs the loader". | `release.toml`, E-06, E-11 | known |
| What does the official site offer? | One installer, labelled 1.4.0-beta. It "finds your game folder", downloads the loader files and checks them; "Run the installer again to update D2RLoader, or to uninstall it." No older version, archive or version choice is on the home, download or changelog page. | loader site, read 2026-12-02 | known for the pages; **unknown** whether the installer can install an older version or whether 1.3.1 files stay hosted |
| Does the vendor expect downgrades? | The changelog says of 1.4.0 saves: "Keep a copy if you plan to return to `1.3.1-beta`." No downgrade route is described. | loader changelog | known |
| Does the loader update itself? | A 1.3.1 game shows an "Update Available: D2RLoader 1.4.0-beta" panel at the main menu, not blocking. Whether that panel can update in place is **unknown**. The site describes updating as running the installer again. | R-SMOKE-C, loader site | partly unknown |
| What happens to a PD2R player who lands on 1.4.0 today? | The launcher says the loader is unsupported, blocks Play and points to the official download page as the fix, which offers only 1.4.0. Started without the launcher: trust prompt (default Cancel), then most engine parts off; by source reading, an access violation on the first server tick in town (B1-01), and the altar page and the gold cap rule are off (D-02, v-review-2 2c). | E-06, v-review-2 2k, R-SMOKE-T1, v-review-1 | launcher part static, crash part static, prompt runtime |
| May PD2R mirror the 1.3.1 files? | **Unknown.** No licence statement was read by any lane. | none | unknown |

**Decision input the owner must confirm (question 4 in section 7):** can a new player still obtain 1.3.1-beta today, by any
supported route? On the evidence above the working assumption is **no**: a new player, and any player who runs the installer
again, ends on 1.4.0, where the current PD2R release does not work. If that is right, option A protects only players who already
have 1.3.1 and do not update, and its value falls with every new install.

## 3. The four options

Stages used by option C, and referred to by the others. Days are the RC rows of remediation-classes.md, regrouped by this lane.

| Stage | Content | RC rows | Days |
|---|---|---|---|
| 0 Safety and the means to measure | Fail-closed guards on an unknown image; custom page registered outside the part gate; save protection and player notes; trust decision for test slots; slot and save tool guards; start, stop and crash checks that work on 1.4.0; a harness that does not write into D2RCore; launcher guidance that no longer sends players to a dead end | RC-02, RC-09, RC-24, RC-22, RC-41, RC-40, half of RC-21 | about 13.5 |
| 1 Load and core parity on 1.4.0, ABI 4 binaries | SDK pin with the declared ABI held at 4; image guard and signature cache for the 1.4.0 image; lost signatures; verification of the "verify first" rows; mod config in 1.4.0 form and one decision per native option; companion decisions; d2r-tools guards and release metadata; PD2R release metadata; multiplayer notes | RC-13, RC-01, RC-03, RC-07, RC-08, RC-10, RC-12, RC-20, RC-11, RC-23, RC-30, RC-32, half of RC-21, RC-25 | about 21.5 |
| 2 Loader-owned sites to existing SDK APIs | Padlock to client command wrappers; shared life of the final boss pair to the Combat and Stat services; automap key to the key listener. Detection by service size so the same binary still runs its native path on 1.3.1 | RC-04, RC-05, RC-31 | about 7 (plus 9 to 12 if RC-07 and RC-08 fail their checks) |
| 3 ABI 5 only features and retirement | Boss aura through `decideAura`; removal of superseded hooks, of the two pool growths the loader now covers, of the Mercenary Drop On Hire entry, and of the 1.3.1 paths once that line ends | RC-06, optional RC-14 | about 3 (plus 5 to 10 if both loaders stay supported) |

Total: about 45 engineer-days, the figure of remediation-classes section 4.

**Can one binary serve both loaders?** By the headers, yes for stages 0 to 2: an ABI 4 plugin is layout-compatible with 1.4.0 (A1
static verdict), 1.4.0 loads ABI 4, and every 1.4.0 addition except the aura callback and the prime evil mark is gated by service
size, not by plugin ABI (v-review-1 section 3, v-review-2 X-7). It has **not been run**: upstream question 1 and experiments X4 and
X7 decide it. Stage 3 cannot share a binary: `decideAura` is read only from an ABI 5 plugin and 1.3.1 refuses ABI 5, so boss auras
need a second small plugin, stock auras on one loader, or UR-4. Independent of binaries, the **player base forks anyway**: a save
written under 1.4.0 does not open on 1.3.1, and the two cannot play together. One binary lowers build cost, not the test matrix
(RC-14: both paths of every stage 2 row, two slot sets, two manifests).

### Option A: remain on 1.3.1-beta for now

- The release line, the slots and the launcher manifest stay on 1.3.1. No 1.4.0 work except protection.
- Still needed, because players can reach 1.4.0 without PD2R's consent: the protective subset of stage 0 (section 6.4), about 6 to 7
  days.
- Ends when the owner sets a date or a trigger. Without one it becomes option D by default.

### Option B: immediate migration to 1.4.0-beta

- All required rows at once, about 45 days, with 1.3.1 dropped at the first 1.4.0 release. No RC-14, and RC-06 simply moves
  core-rules to ABI 5.
- Starts blind: nothing can be checked by an agent on 1.4.0 until RC-22, RC-41 and RC-40 are done (critical path step 1 of
  remediation-classes section 5), so the first two weeks are stage 0 under another name.
- Ships with the companion losses of section 4.3 unless authors publish 1.4.0 builds first.

### Option C: staged migration, supported SDK APIs first

- Stages 0 to 3 as above, each ending in a release or a recorded gate. Stage 0 ships on the 1.3.1 line. Stage 1 produces the first
  release whose manifest lists 1.4.0. Whether that release also still lists 1.3.1 (a short overlap from one ABI 4 binary) or
  replaces it is owner decision 7; lane D's finding is "one loader version per release" once multiplayer matters (D-06).
- A gate after stage 0 (G1, section 6.3) decides whether stage 1 starts, using the first real runs on 1.4.0.

### Option D: defer until upstream SDK capabilities exist

- Wait for upstream to ship what removes home-made work, then migrate. The candidates and what they remove:

| Request | Removes | Days saved of the 45 |
|---|---|---|
| UR-5 supported test automation (trust, start marker, pointer input, stop) | RC-40, parts of RC-41 and RC-22 | about 4 to 6 |
| UR-2 query of loader-owned sites and supported coexistence | RC-30 guard rework, part of RC-02, the cause behind most companion refusals (RC-23) | about 4, plus third-party fixes PD2R cannot make itself |
| UR-4 aura choice without the plugin ABI gate | the ABI split of RC-06 and its share of RC-14 | 0 of the 45; 3 to 5 if both loaders are kept |
| UR-3 command wrappers that may replace the command | RC-08b, the fallbacks of RC-08 | 0 unless the RC-08 check fails; then 4 to 6 and the only faithful gold pool |
| UR-1 game image and loader identity | the repeat of RC-01, RC-21, RC-30 on every loader update | 0 now; about 8 per later loader update |

- "Exists" must mean all three: the capability is in a tagged SDK header, a released loader serves it to an **ABI 4** plugin (or the
  1.3.1 line has ended), and one test plugin has shown it in a game slot. A changelog line alone does not count.
- On today's evidence **no request is P0** (upstream-requests section 1), nothing has been sent, and no upstream timeline is known.
  Best case, D saves about 10 of 45 days at the price of a wait of unknown length, during which every new roadmap hook is written
  against 1.3.1 only. D still needs the protective subset of stage 0 now.

### Hybrid the evidence points to

**A now, stage 0 of C at once, then a gate (G1) that chooses between continuing C, compressing to B, or falling back to A or D.**
Reasons and conditions are in section 6. This is said explicitly because none of the four pure options fits the evidence: A alone
leaves players on 1.4.0 exposed, B and C commit about 45 days on static claims, D waits for requests that are not blocking.

## 4. Comparison

### 4.1 Table

| Criterion | A stay on 1.3.1 | B migrate now | C staged | D defer for upstream |
|---|---|---|---|---|
| Engineering effort (engineer-days) | 6 to 7 now (protective subset); the 45 stay owed | 45 to 57 | 45 to 57; 50 to 67 with a dual-loader overlap (RC-14) | 6 to 7 now; about 35 to 47 later, date unknown |
| Calendar (this lane's estimate, section 4.2) | about 1 week | 4 to 6 weeks, front-loaded | 6 to 9 weeks elapsed, interleaved; first 1.4.0 release near week 4 or 5 | about 1 week now; later like B or C |
| Technical risk | low now; rising exposure as installs move to 1.4.0 | high: first release built on mostly static evidence; harness and trust blockers on the critical path; possible start-up hang (CI-BIN-13) unexplained | medium: same unknowns, met behind gates, 1.3.1 line intact until stage 1 passes | low now; medium later, plus dependence on upstream decisions |
| Feature parity after the option's first release | unchanged (full on 1.3.1; Cast Triggers already inert) | loses the companion features of 4.3; boss aura, padlock and shared life depend on stage 2 and 3 work being in the same release | same losses, but each is taken knowingly per stage and documented as a deviation | unchanged until the migration |
| Player impact | existing players fine if they do not update; new players probably cannot install a supported loader (section 2) | every player must update the loader, accept a trust prompt, and cannot go back with their saves | as B at the stage 1 release, with an earlier protective release and notes | as A |
| Maintenance burden | one loader, no new upkeep; the home-made hook count keeps growing on a line upstream has left | one loader; about 8 days per later loader update until UR-1 and UR-2 exist; 6 PD2R sites moved to SDK APIs | as B after stage 3; during an overlap two test matrices | lowest later if upstream delivers; none of it is promised |
| Opportunity cost against the roadmap | about 1 week of two to three lanes | plugin lanes and the single game lane mostly taken for 4 to 6 weeks | about 1 week for stage 0, then an estimated 2 to 4 weeks of slip spread over 6 to 9 weeks | about 1 week now, the rest postponed, not avoided |

### 4.2 Engineering effort

- Source: remediation-classes.md section 4. One experienced plugin developer, review and town-only game checks included.
  45 days if every "verify first" row passes (RC-07, RC-08, RC-12); 54 to 57 if RC-07 and RC-08 fail.
- Excluded there and here: waiting for the owner, for five companion authors, for upstream; any in-house rebuild of a companion
  feature (L or more each, RC-23); the 4 detour sites nobody could attribute (0x2C1DE1, 0x4A9520, 0x4BBAD1, 0x544C3B); anything a
  first real run reveals. The estimate has **no upper bound from evidence**: 1.4.0 rewrote 578,518 bytes of game code in 8,511
  ranges (lane R), and only first bytes were compared.
- Calendar assumptions of this lane (not measured): at most five implementers, one game slot lane at a time, hook and address work
  on the strongest model tier (maintainer.md), a reviewer per PR. The game lane and the critical path
  (trust decision, harness, pin, guard, first run, verification sweep, release metadata), not head count, set the pace.
- The protective subset (6 to 7 days) is this lane's split: RC-02 (3), RC-09 (1), RC-24 with the notes (1), the slot sync and save
  tool guards out of RC-41 (about 1), launcher guidance and release notes out of RC-21 (about 1).

### 4.3 Feature parity: what players lose and gain on 1.4.0

Lost or reduced until a third-party author ships a 1.4.0 build (C2, all pins are already the newest builds, none claims 1.4.0):

| Feature | Companion | State on 1.4.0 | Evidence |
|---|---|---|---|
| Stash search | Pyre Stash Search | refuses to load | C2-02, one log |
| Paladin auras on the left button (PD2 parity; core-rules W15 was cut for it) | Left Click Auras | loads, features off | C2-03, one log |
| Actual roll values, tiers, always-show toggle | Item Roll Ranges | refuses; native ranges remain | C2-05 |
| Controller: native identify, aim, Cube controls, remote transfer, custom-page shortcut, stash feedback, native pad input | Controller QOL Updates | loads with those modules off | C2-04 |
| Old mercenary's gear back on hire | Mercenary Drop On Hire | refuses; native option covers it (default on) | C2-06 |
| Loot filter, buff timers, pet persistence, ethereal set items, rare affix minimum | Pyre Loot Filter, Buff HUD, Bind and Summon, Ethereal Item Rules, Progressive Affixes | load; never seen in a game on 1.4.0 | C2-07 |

PD2R's own features that need work before they behave as on 1.3.1:

- Known or suspected touched: inventory padlock (off in the one log, RC-04), boss auras (stock auras expected, RC-06), shared life of
  the final boss pair (RC-05), map vendor stock, Decoy, Whirlwind and Uber Diablo movement, spawn cheat key (RC-03).
- Verify first, unknown: crushing blow, open wounds, thorns, slow on prime evils (RC-07); stash gold pool and map item use (RC-08);
  pad binds, hotkeys, tab tips, monster parts, settings dropdowns (RC-12).
- Data risks on first load: an amulet on the altar page (RC-09), a personal stash above 2,500,000 gold while the cap rule is off
  (v-review-2 2c), stash pages in the first session after the config rewrite (v-review-2 2e, experiment X1).

Gained on 1.4.0 (CI-LOG-03 to CI-LOG-14, CI-SDK-11 to CI-SDK-24): Recreate Game, monster details, Refresh Stock, gold pickup options,
shared gold for payments, a per-tab shared stash gold limit, improved stat ranges and runeword previews, up to 247 custom pages,
larger plugin messages, crash fixes (floor item limit, oversized items, rare affixes), larger pools, a separate crash reporter,
stricter join checks and a setup checksum. For developers: client and server command wrappers (the mechanism behind the open
TCP/IP gaps #2133 and #2136), widget setters (#1676 waits on them), Stat, Combat and ChatCommand services, town and
character-created events. Several new defaults contradict PD2 rules until set (`item_percent_stat_fix`, `shared_stash_gold_per_tab`,
the removed Identify limit; RC-11), so "gain" includes one decision per key.

### 4.4 Player impact

| Topic | On 1.3.1 (A, D) | On 1.4.0 (B, C from stage 1) |
|---|---|---|
| Install path | existing installs only, unless 1.3.1 is still obtainable (section 2, unknown) | the official installer, as for any new player |
| Launcher | ready today | unsupported until a PD2R manifest lists 1.4.0 with hash pins (E-06) |
| Trust prompt | none | a dialog listing 17 plugin files, default Cancel, again after every update that changes a DLL (R-SMOKE-T1, B3-05); plugin DLLs are not reproducible today (#2537), so that is every release |
| Saves | unchanged | version 5 becomes 6 on the first save, no way back; both installs of one machine share one save folder; ten backup sessions rotate (D-01, v-review-2 2a). ADR 0003 allows breaking characters before multiplayer, but this break is silent and outside PD2R's changelog |
| Multiplayer | 1.3.1 with 1.3.1 only | 1.4.0 with 1.4.0 only; cross-version joins are refused by design (D-06). Not yet a release target (roadmap: beta), but #2127 is near-term |
| Companions | all load; Cast Triggers inert | section 4.3 |
| First session | unchanged | the loader rewrites the mod config once and runs that session with default tab and stack values unless the config ships in 1.4.0 form (RC-20) |

### 4.5 Future maintenance burden

- **Stamp and signature upkeep.** The image guard was a loader-build guard all along (v-review-1 section 2). Each loader update
  costs about 8 days across RC-01, RC-21 and RC-30 until UR-1 exists (upstream-requests UR-1). Upstream shipped 12 versions in
  about seven months and 1.4.0 ten weeks after 1.3.1 (loader changelog), so two or three such updates a year is the planning case
  under B and C. Under A and D the cost is zero until the day of migration, then paid once for all skipped versions.
- **Home-made hooks against SDK APIs.** PD2R has 213 hook and patch sites and 70 table slots; stage 2 and 3 move 6 sites to SDK
  APIs, RC-31 one more in d2r-tools. The rest is mod content that no request would replace (upstream-requests section 4, last
  paragraph). Migration reduces exposure where the loader took code over; it does not make PD2R an SDK-only mod.
- **Two-loader test matrix.** Any overlap doubles slots, smoke runs, manifests and companion states (RC-14, 5 to 10 days plus
  running cost). With one game lane at a time this halves game-check throughput for its duration.
- **Third-party dependence.** Eleven bundled companions from five authors; three refuse and two run reduced on 1.4.0; ADR 0004 makes
  them the first choice over own code. Every later loader update can repeat this, on either line PD2R is not in control.
- **Agent testing.** On 1.4.0 the harness, start and stop do not work today (R-HARNESS-1, R-HARNESS-2, R-PROC-1). Until RC-40 is
  done every 1.4.0 check is keys-only or the owner's. That is a standing cost of B and C from day one.

### 4.6 Opportunity cost against the roadmap

What is in flight (tracker read 2026-12-02; 70 open issues, 25 `ready-for-agent`, no open milestone):

| Stream | Items | Effect of 1.4.0 work |
|---|---|---|
| Release cadence | 0.3.0-alpha and 0.3.1-alpha on consecutive days; release PR for 0.3.2-alpha open | B freezes plugin changes on the release line for 4 to 6 weeks or forces a fork; C keeps releasing on 1.3.1 until stage 1 passes |
| Repository audit follow-up | epic #2597 closed with remediation issues; #2614 "keep native parts disabled on unqualified game images" open | **overlap, not slip**: RC-02 is the same work; do it once |
| Restructuring | next/main cutover #2444 with #2450 open, on hold behind the map work | independent of the loader; B takes its lanes for 4 to 6 weeks, C about 1 to 2 weeks |
| Engine address policy | #1080 fixed RVAs to signatures, #2143 client-only against server-only hooks | overlap: RC-01 and RC-02 push the same way; sequencing them together saves rework |
| Multiplayer | #2127 and about ten TCP/IP and hosted-game sub-issues | B and C stage 2 replace the native hooks under #2133 and #2136; doing those issues first on 1.3.1 hooks risks doing them twice. Estimated slip 2 to 4 weeks under C, 4 to 6 under B |
| Alpha exit | roadmap P15 (#247) and the plugin-area bug list | slips by the plugin-lane time taken: about 1 week (A, D), 2 to 4 weeks (C), 4 to 6 weeks (B) |
| Maps, art, data | 2.5D pipeline issues, artwork replacement | data-only lanes need no game check and are not slowed, except by orchestrator attention |

No tracker item is titled "functional audit" or "restructuring"; this lane mapped them to #2597 and its follow-ups, the patch-table
audit #1817, and #2444. The owner should correct the mapping if other work was meant. The slips are estimates from engineer-days
under the lane limits of section 4.2, not measurements.

## 5. Remediation by approach

Summary of [remediation-classes.md](remediation-classes.md) section 4; row detail is there.

| Class | Rows | Days | Sites covered | Stage here |
|---|---|---|---|---|
| 1 Configuration or data | 6: RC-11, RC-20, RC-22, RC-23, RC-24, RC-25 | about 5.5, plus third-party authors | 0 | 0 and 1 |
| 2 Straightforward compatibility fix | 14: RC-01, RC-02, RC-03, RC-07, RC-08, RC-09, RC-10, RC-12, RC-13, RC-21, RC-30, RC-32, RC-40, RC-41 | about 30 | about 207 PD2R sites and 70 slots; 12 d2r-tools hooks | 0 and 1 |
| 3 Migration to an existing SDK API | 4: RC-04, RC-05, RC-06, RC-31 | about 10 | 6 PD2R sites, 1 d2r-tools write | 2 and 3 |
| 4 Substantial rewrite | 1, optional: RC-14 one release for both loaders | 5 to 10 plus a doubled test matrix | none directly | 3, only with an overlap |
| 5 Missing upstream capability | 0 required; 1 conditional: RC-08b | waits on upstream | 1 | only if the RC-08 check fails |
| **Total required** | 24 rows | **about 45** (54 to 57 if RC-07 and RC-08 fail) | 213 PD2R sites, 70 slots | |

Two thirds of the effort is class 2, and half of class 2 is not about PD2R features at all: guard and cache (RC-01, RC-02: 7),
harness and tooling (RC-40, RC-41: 7), d2r-tools guards (RC-30: 4).

Upstream additions that would materially change feasibility (upstream-requests section 4):

1. **Answer to question 1** (does 1.4.0 serve the Stat, Combat and ChatCommand services and the command wrapper fields to an ABI 4
   plugin?). Yes: stage 2 fits the current binaries and RC-14 shrinks to the boss aura. No: every stage 2 row forces ABI 5, so
   either 1.3.1 ends at stage 2 or two builds ship. A local test plugin answers the same question (X4, X7).
2. **UR-4.** Without it boss auras are stock on one loader, or need a second plugin.
3. **UR-3.** Matters only if the RC-08 check fails; then the gold pool has no faithful route and the request becomes P0.
4. **UR-5.** Changes nothing that is possible, but until RC-40 or UR-5 every 1.4.0 check is keys-only or manual.
5. **UR-2 and UR-1.** Decide how often this audit repeats, and UR-2 is the common cause behind the companion refusals that PD2
   parity depends on.

## 6. Recommendation

### 6.1 What is recommended

**Hold the released line on 1.3.1 (option A) now, do the protective part of stage 0 immediately, run a small set of runtime
experiments (gate G1), and only then decide whether to continue as a staged migration (option C). Do not start option B, and do
not choose option D as the plan.**

Reasons, each tied to evidence:

1. **A alone is not safe.** A player on 1.4.0 with today's release is blocked by the launcher and pointed to a page that offers
   only 1.4.0 (E-06, v-review-2 2k), and outside the launcher meets a predicted crash in town (B1-01), an altar page nobody
   registers (D-02) and a one-way save upgrade (D-01). These are PD2R defects on an unsupported loader, not 1.4.0 features, and
   they stay true for every later loader.
2. **B commits about 45 days to claims nobody has run.** The first two weeks of B are stage 0 anyway (trust, tooling, harness),
   and the first run with plugins answers RC-07, RC-08, RC-12 and the start-up hang at once (remediation-classes section 5, step
   3). Deciding before that run buys nothing.
3. **D waits for requests that are not blocking.** No UR is P0, none has been sent, and the best case saves about 10 of 45 days
   (section 3, option D).
4. **Staying on 1.3.1 for long is probably not available.** The official installer offers only 1.4.0 (section 2). Unless the owner
   confirms a route to 1.3.1 for new players, A is a holding position with a shrinking audience, and the loader's own direction
   (new services, command wrappers, 247 pages) is where the multiplayer work (#2127) wants to go.
5. **A staged route keeps the cheapest exit.** Stage 0 is useful under every option; stages 0 to 2 can stay on ABI 4 binaries if
   question 1 is answered yes; the 1.3.1 line is not touched until stage 1 passes its acceptance criteria ([epic.md](epic.md)
   section 4).

Rough effort of the recommended course: about 6 to 7 days for the protective subset, about 5 days for G1 (throwaway builds,
nothing merged), then the rest of stage 0 (about 7) and stages 1 to 3 (about 32) **only if G1 passes**. Total as C: 45 to 57 days.

### 6.2 Critical blockers

| # | Blocker | Blocks | Who can lift it |
|---|---|---|---|
| 1 | R-BLOCK-1: no trust decision for the 1.4.0 test slot; the slot stays locked | every run of PD2R plugins on 1.4.0 | owner (one click or one approved config line) |
| 2 | R-BLOCK-2: the harness ends a 1.4.0 game (R-HARNESS-1), `start` times out (R-HARNESS-2), `stop` reports a stop it did not achieve (R-PROC-1) | every agent check on 1.4.0 beyond keys | RC-40, RC-41; fallback UR-5 |
| 3 | Unknown availability of 1.3.1 for new players | whether A and any overlap are real options | owner, possibly a question upstream |
| 4 | Whether an ABI 4 plugin gets the 1.4.0 services | one binary for both loaders, the shape of stage 2 | experiment X4 and X7, or upstream question 1 |
| 5 | Unexplained end of both 1.4.0 sessions in graphics start-up on the owner's install (CI-BIN-13; neither crash nor hang is proven) | any release for 1.4.0 | first run with plugins, three starts, five minutes each (X2) |
| 6 | Five companion authors, no 1.4.0 build announced (C2-08) | PD2 parity on 1.4.0: left-button auras, stash search | the authors; PD2R can only decide per entry |
| 7 | No save written by 1.4.0 has been examined; shared stash migration is a hypothesis | any promise to players about their characters | experiments R-D1, X1, X2, X3, X5 on copies |

### 6.3 Decision criteria

Gate G1 runs after the trust decision. Each criterion is measurable; "control" is the 1.3.1 slot with the same build.

| Result | Then |
|---|---|
| With a throwaway build whose guard accepts the 1.4.0 image: three starts reach the menu, per-part install counts equal the control, no access violation, no watcher stop through join, 60 s idle and Save and Exit; at most 2 of RC-07, RC-08, RC-12 fail | **continue with C**, stage 1 |
| The same, **and** the owner confirms new players cannot get 1.3.1, **and** the owner accepts the companion losses of 4.3 as deviations | **compress to B**: skip the overlap, drop 1.3.1 at the first 1.4.0 release, RC-06 by ABI 5 |
| The start-up end of CI-BIN-13 reproduces with the PD2R plugins and cannot be bisected to one plugin in a day; or the watcher stops the game on a PD2R write (X8); or more than 2 of RC-07, RC-08, RC-12 fail; or install counts fall short by more than the 16 known sites | **stay on A**, re-estimate, and send the questions upstream before any further work |
| X4 and X7 show that an ABI 4 plugin does **not** get the new services, and upstream indicates that will change | **D for stages 2 and 3 only**: do stage 1, wait for the answer before migrating hooks; otherwise end 1.3.1 at stage 2 |
| The RC-08 check fails and refuse-only gold deposits are not acceptable to the owner | UR-3 becomes P0; the gold pool waits for upstream or stays a documented deviation |
| The owner confirms 1.3.1 stays obtainable (archive, or permission to mirror), no companion author ships a 1.4.0 build within four weeks, and upstream ships another loader version in that time | **extend A** through the alpha; the stream of loader changes is then a reason to wait for UR-1 and UR-2 |
| A companion author ships 1.4.0 builds of Left Click Auras and Stash Search | removes the main parity argument against B and C |

### 6.4 Protective actions worth doing under every option

**Proposals. None is done; each needs the owner's approval.** They hold whichever option is chosen, because they concern an
unsupported or unknown loader in general.

| # | Action | Why (evidence) | Size |
|---|---|---|---|
| P1 | Player notice in the release notes, README and launcher notes: supported loader is 1.3.1-beta; do not update the loader yet; copy the save folder before trying 1.4.0; saves do not come back; no play across loader versions | D-01, D-06, vendor changelog | docs, under 1 day |
| P2 | Owner checks the production save folder for version 6 headers and makes a dated copy; any 1.4.0 trial uses its own save path | D open question, v-review-2 2a (ten rotating backups) | minutes |
| P3 | Native parts fail closed on an unknown image: no engine call with a zero image base, no process termination on a failed patch; merge with open #2614 | B1-01 to B1-03, v-review-1 gaps 2 and 4, RC-02 | about 3 days |
| P4 | Register the altar page whenever core-events loads | D-02, RC-09 | about 1 day |
| P5 | Launcher guidance for an unlisted loader stops recommending a download that only offers a newer loader, and carries the save warning | E-06, v-review-2 P21 | about 1 day, after decision 4 |
| P6 | Slot setup refuses to copy a different loader version into a slot without an explicit flag; save tools refuse an unknown version word | E-03, D-09 | about 1 day |
| P7 | Decide the state of the locked 1.4.0 test slot: trust it for G1, or restore it to 1.3.1 and release the lock | R-BLOCK-1, README checkpoints | minutes |
| P8 | Keep a hashed copy of the 1.3.1 loader files for the test slots and for rollback (the owner's own copy; redistribution is a separate question) | lane R file hashes, vendor changelog | minutes |
| P9 | One tracking entry per author-dependent companion, and move the stash settings carried by the Stash Search entry into the mod's own config so that dropping a companion can never drop the stash tabs | C2-02, C2-08 | under 1 day, data only |

### 6.5 What must be learned before committing, cheapest first

| # | Question | How | Cost | Decides |
|---|---|---|---|---|
| 1 | Can a new player still get 1.3.1? Does the update panel update in place? | owner confirms; optionally a question upstream | minutes | whether A and an overlap exist |
| 2 | Has any production character been saved by 1.4.0? | header check by the owner (D open question) | minutes | urgency of P1 and P2 |
| 3 | What does today's PD2R build do on 1.4.0? | after the trust decision: keys-only smoke on the target slot, three starts, five minutes each, every plugin log kept (X2, X3, RR-C2-01) | half a day | CI-BIN-13, B1-01, the companion table |
| 4 | Does an ABI 4 plugin get the 1.4.0 services, and with what service sizes? | test plugin in the game-wide folder on both loaders (X4, X7) | half a day to one day | one binary or two |
| 5 | Do "about 197 sites" really install and behave? | throwaway build: guard accepts the 1.4.0 image, signature cache from lane R's dump; compare install counts and logs with the control; dump with plugins loaded and diff | 1 to 2 days | the 45-day estimate, RC-07, RC-08, RC-10, RC-12 |
| 6 | What happens to saves? | on copies in a separate save path: R-D1 round trip, X1 first session, X2 gold, X3 altar item, X5 what 1.3.1 does with a version 6 file | 1 day; partly needs the harness | RC-24, RC-09, RC-20, the player notice |
| 7 | Can the harness work without writing into D2RCore? | one-day spike on RC-40 | 1 day | whether agent checks on 1.4.0 are possible without UR-5 |
| 8 | Is PD2's second aura expressible? | ABI 5 test plugin (X5) | half a day | RC-06, UR-4 |
| 9 | Upstream questions 1, 3, 5, 6, 8 and the availability of 1.3.1 | send only after owner approval | no engineering; external wait | UR priorities |
| 10 | Will the companion authors publish 1.4.0 builds, and when? | contact only after owner approval | external | parity under B and C |
| 11 | Does 1.4.0 with 1.4.0 work over TCP/IP with PD2R's channels? | two 1.4.0 slots in town (R-D5), after item 5 | half a day | RC-25, the multiplayer plan |

Items 1 to 5 cost about three days and settle most of the decision.

### 6.6 Confidence

| Part of the recommendation | Confidence | Why |
|---|---|---|
| Do not ship for 1.4.0 now; protect players first | high | rests on runtime facts (trust prompt, harness stop) and on confirmed source and binary facts (launcher block, one-way save constant, guard mechanism) |
| The protective actions are worth their 6 to 7 days under every option | high | each addresses a defect that exists on any unknown loader |
| D is not the right primary plan | medium to high | arithmetic from upstream-requests; could change if upstream answers quickly |
| A staged migration will be the right next step after G1 | medium to low | depends on runs that have not happened and on the unknown availability of 1.3.1 |
| The 45 to 57 day estimate | low | static; no PD2R plugin has run on 1.4.0; four detour sites unattributed; only first bytes compared |

## 7. Owner decisions needed

Each with this lane's recommended default.

1. **Hold the released line on loader 1.3.1 until gate G1 reports?** Default: yes.
2. **Approve the protective actions P1 to P9 of section 6.4 as work to be filed?** Default: yes, all; P3 merged into #2614.
3. **Trust for the 1.4.0 test slot (R-BLOCK-1):** click "Always allow this mod" once, approve a `trusted_mods` line for test slot
   configs, or restore the slot to 1.3.1? Default: approve the config line for test slots only, never for player installs.
4. **Confirm how players get the loader:** is 1.3.1-beta still obtainable, and does the update panel update in place? Default until
   confirmed: assume new players can only install 1.4.0.
5. **Check and copy the production save folder before any further 1.4.0 start?** Default: yes, today.
6. **Approve the G1 experiment set (section 6.5 items 3 to 8, about 5 days, throwaway builds, nothing merged)?** Default: yes.
7. **End state for 1.3.1:** drop it at the first 1.4.0 release, or support both for a time (RC-14)? Default: one loader version per
   release; an overlap of at most one release, and only if X4 shows one ABI 4 binary serves both.
8. **Companions on 1.4.0** (Stash Search, Left Click Auras, Item Roll Ranges, Controller QOL Updates, Mercenary Drop On Hire): wait
   for the authors, drop, or rebuild in house? Default: wait and list each as a deviation; no in-house rebuild; use the native
   mercenary option on 1.4.0; treat Cast Triggers (#2540) separately, because it is broken on 1.3.1 too.
9. **Boss auras on 1.4.0 (RC-06):** a separate ABI 5 plugin, stock auras until the 1.3.1 line ends, or core-rules on ABI 5 at once?
   Default: stock auras as a listed deviation during any overlap, then ABI 5.
10. **Gold pool if the RC-08 check fails:** accept refuse-only deposits? Default: accept as a deviation and send UR-3.
11. **Native option defaults (RC-11):** PD2 parity or loader defaults? Default: PD2 parity for every key; `item_percent_stat_fix`
    needs PD2 evidence first (lane B3 question Q-B3-4).
12. **Upstream contact:** send the questions of upstream-requests section 3, and which requests? Default: questions 1, 3, 5, 6, 8
    and the availability of 1.3.1 now; UR-1, UR-2, UR-4, UR-5 after G1; UR-3 only if RC-08 fails.
13. **Slots:** which slots become 1.4.0 targets, and how many 1.3.1 controls stay? Default: one target and one control for PD2R
    now; a d2r-tools pair only when stage 1 starts.
14. **Is a release for 1.4.0 during the alpha acceptable with multiplayer covered by notes only?** Default: yes for the alpha; the
    same-version TCP/IP check becomes release-blocking with the first multiplayer release.

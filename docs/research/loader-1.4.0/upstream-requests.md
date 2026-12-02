# Upstream requests for the PluginSDK and loader (Lane U)

**DRAFT. Nothing here has been submitted. Every submission and every comment is pending owner approval, and pending runtime
verification where marked.**

Requests `loader140-U`, `loader140-U2` and `loader140-U3`. Companion of `remediation-classes.md` (row IDs RC-nn). Checked against
the upstream SDK at commit `27491ca` (SDK 0.4.0, plugin ABI 5), the newest commit on 2026-12-02, and against all 20 issues of the
upstream SDK repository, read-only. Evidence IDs are those of `change-index.md` and the lane files. "Runtime" means lane R
(`lanes/r-runtime.md`). Everything else is static.

**Owner policy (2026-12-02, binding).** PD2R is in alpha. It targets exactly one loader version, with a clean cutover to loader
1.4.0-beta. There is no two-loader overlap and no backwards-compatibility guarantee. Section 1 says per item what this changes.

## Changes in this revision

**U3**

- Applied the single-loader policy. **Withdrawn:** UR-4 (aura choice without the ABI 5 gate). A 1.4.0-only build can declare
  plugin ABI 5 and call `decideAura` directly. Row RC-14 (one release for both loaders) is void.
- **Question 1 is settled** (runtime R2-6) and moved to "already supported". It is out of the ranking (review finding V3-17).
- **The exit code on close (R2-EXIT-1) is out.** Runtime R3-1 places it in the third-party companions, not in a PD2R plugin.
  It is not an SDK request from this audit.
- Rewrote the draft comments on #16 and #20 (V3-19 to V3-22). Each now states only what this audit verified, marks facts taken
  from the issue as such, and adds only the gap the issue does not cover.
- Corrected one overclaim: UR-7 would remove about 2 days, not 5 to 8. The rest of that fallback uses services that exist.
- The guard key is the header stamp, as a list of accepted stamps (V3-18). The debug record is no longer proposed as an id.
- Redid the ranking and the deferral table for a 1.4.0-only mod. Each wait now has a trigger that ends it.

**U2**

- Added the register of upstream issues (section 2). Ten of them (#12 to #21) were opened on 2026-12-02 about the same loader
  1.4.0 changes and carry no maintainer answer yet.
- Removed as redundant: UR-1 and questions 2 and 4 (covered by #16); UR-5 parts a and b (covered by #19, #20 and
  `trusted_mods`); questions 6 and 9 (already documented).
- Merged: UR-2 with questions 3 and 5 into a draft comment on #16; UR-5 parts c and d with question 10 into a draft comment on
  #20; UR-9 into a draft comment on #14; UR-10 into question 7.

## Contents

1. Categories at a glance
2. Upstream issue register
3. Already supported
4. Already requested upstream
5. Partially covered upstream, with draft comments
6. New requests warranted
7. Pending runtime verification
8. Ranking
9. Wait or build now
10. Withdrawn, and considered but not requested

## 1. Categories at a glance

Nature labels: **deficiency** = confirmed SDK deficiency (shown in headers, contract or at runtime); **undocumented** = works or
exists but is not documented; **bug** = loader or SDK bug; **assumption** = unverified, do not send until verified.
"Policy effect" is the effect of the single-loader policy on the item's value.

| Item (old ID) | Category | Upstream | Nature | Priority | Policy effect |
|---|---|---|---|---|---|
| Unattended trust for test installs (Q6, UR-5a) | Already supported | README, loader 1.4.0 | documented | none | unchanged |
| Loader version string (part of UR-1) | Already supported | `core_exports.h`, ordinal 1 | undocumented (header only) | none | unchanged |
| Saved items of a page whose plugin is missing (Q9) | Already supported | README, commit `f7528e0` | documented; outcome to check | none | unchanged |
| New services for ABI 4 plugins (Q1) | Already supported | runtime R2-6 | undocumented for this case; tables only | none | no longer needed: the build can be ABI 5 |
| Game image and loader identity, capability query (UR-1, Q2) | Already requested | #16 part 2, open | deficiency | P1 | unchanged; matters at every later cutover |
| Supported coexistence with replaced functions (Q4) | Already requested | #16 part 1, open | deficiency | P1 | unchanged |
| Stable start signal and window identity (UR-5b) | Already requested | #20, open | deficiency (runtime) | P1 | unchanged |
| Installer approval by file hash (UR-5a, players) | Already requested | #19, open | deficiency | P2 | unchanged |
| SDK tag that matches loader 1.4.0 (RC-13) | Already requested | #17, open | undocumented | P2 | unchanged |
| Item drop event | Already requested | #2, open, "will consider" | deficiency | P2 | unchanged |
| Loader-owned sites that are not thunks; integrity stop on the D2RCore import table (UR-2, Q3, Q5) | Partially covered | #16 | deficiency; watcher scope undocumented | P1 | unchanged |
| Pointer input for test plugins (UR-5c, UR-5d, Q10) | Partially covered | #20 | deficiency (runtime) | P1 | unchanged |
| Pool size keys for the block pools (UR-9) | Partially covered | #14 | assumption | P2 | unchanged |
| Function-table registration (UR-6) | New request | none | deficiency (header) | P2 | unchanged; matters at every later cutover |
| Damage dealt after the total, on clients too (UR-8) | New request | none | deficiency (header) | P2 | unchanged |
| Config sync guarantees (Q7, UR-10) | New request (question) | none | undocumented | P2 | unchanged |
| Save downgrade path (Q8) | New request (question) | none | undocumented | P2 | lower: a clean cutover does not go back |
| Command wrappers that may replace the command (UR-3) | Pending runtime | related #12, #13 | contract deficiency; the need is an assumption | P1, P0 if RC-08 fails | unchanged |
| Timed state event before the checks (UR-7) | Pending runtime | none | assumption | P2 | unchanged |

Counts: already supported 4, already requested 6, partially covered 3, new 4 (2 requests, 2 questions), pending runtime 2.
Withdrawn and outside the categories: UR-4, R2-EXIT-1 (section 10). No item is P0 today.

## 2. Upstream issue register

"Answer" is the maintainer's.

| # | State | Title (short) | Asked | Answer or shipped | Touches |
|---|---|---|---|---|---|
| 1 | closed (draft pull request, not merged) | Additional SDK services | mutation transactions, item interaction events, item moves | "Impl in v4"; in the headers since tag `v4` | baseline of every row that uses `MutationService` |
| 2 | open | Item-drop event or ground item list | event when an item lands, or enumeration; client side too | "will consider for 1.3.2"; not in 0.4.0 headers | core-events drop hook (works unchanged), loot filter companion |
| 3 | open | Overlay draws accepted but not shown (1.3.1) | bug report | "will revisit for 1.3.2"; 1.4.0 draws plugins in a separate pass (CI-LOG-10) | RC-12 |
| 6 | open | Native item stat ranges: duplicate lines, bullet glyph | bug report | none | RC-23 (native ranges replace a companion) |
| 12 | open | Client command 0x63: layout, client-side refusal before send | layout in `client_commands.h`; pre-send wrapper or stash policy | none | UR-3 (layouts), RC-08, RC-23 |
| 13 | open | Server command 0x15: layout, no process exit for a non-player unit | layout in `server_commands.h`; loader fix | none | RC-25 (native server packets) |
| 14 | open | Setting for the HD model asset cache capacity | config key next to `entity_pool_mb`, ideally all asset caches | none | RC-10, UR-9 |
| 15 | open | Post a local message-log line outside a chat command | client-only line with colour | none | evidence: the client handler of server command 0x26 is removed from the game image |
| 16 | open | Find and wrap replaced game functions; loader version and capability query | replacement registry with chainable wrap; `loaderVersion`, `loaderBuild`, `gameImageId`, feature query | none | UR-1, UR-2, Q2 to Q5, RC-01, RC-02, RC-21, RC-23, RC-30 |
| 17 | open | Tag SDK 0.4.0 | tag on the commit that 1.4.0 ships with; README says ABI 4 in two places | none | RC-13, Q1 |
| 18 | open | Bug: start-up stops at random on a text table (1 of 25 starts) | loader bug report | none | RC-41 (flaky starts in automation); not the hang of CI-BIN-13 |
| 19 | open | Installer pre-approval of exactly the installed plugin files | approval file with hashes, or a command-line approval | none | RC-22 |
| 20 | open | Stable start signal and window identity | machine-readable line, event or ready file; documented title; game window handle for plugins | none | RC-40, RC-41 |
| 21 | open | Supported classic screen size | setting or call | none | evidence only: the start-up function is removed from the game image |

Not relevant to this migration: #4 (difficulty and class on events), #5, #7, #8 (withdrawn), #9 (waypoints), #10, #11.

Facts taken from these issues as third-party evidence, not verified by this audit: thunk count 356 to 699; the client's table of
server commands goes through D2RCore for all 175 rows; whole game functions replaced by breakpoints (0x12ab40, 0x12c190, 0x159a30,
the start-up function); a slot write in a thunk section survived 16 starts without an integrity stop (#16); the game window title
changed to the loader's name (#20). PD2R sources do not use the removed addresses directly (source search by this lane).

## 3. Already supported

### Unattended trust for test installs (was question 6 and UR-5a)

- `[d2rloader.advanced] trusted_mods = ["<mod folder>"]` and `ask_before_mod_extensions` in the game-wide loader config. README,
  "Mod plugins and the trust prompt" (commits `bafb1b0`, `eeb7ba4`). Loader 1.4.0 or newer. Not tied to a plugin ABI.
- Runtime R2-1: "The active mod is in trusted_mods. Its plugins and patches load without a check." No dialog.
- Limit stated by the README: a trusted folder is never checked again. Fine for test slots (RC-22), not for players (#19).

### Loader version string (part of old UR-1)

- `CoreExports::VersionInfo` (`"Version"`, ordinal 1) in `core_exports.h` returns the loader version text. It is in the header
  since the 0.3.0 tag. This audit did not call it. It needs `GetProcAddress` on D2RCore and parsing. #16 asks for a context field
  instead. No request from this audit.

### Saved items of a page whose plugin is missing (was question 9)

- README, custom pages (commit `f7528e0`): page identity is plugin ID plus `logicalId`. For a missing page plugin "the loader
  first copies the original character save into the `Recovery` folder". Loader 1.4.0 with extended saves.
- Not stated: what the loaded character then holds. RC-09 stays. Not checked at runtime (needs clicks, R-BLOCK-2).

### New services for an ABI 4 plugin (was question 1)

- Runtime R2-6: an ABI 4 probe on loader 1.4.0 gets ChatCommand (22), Combat (23) and Stat (24) with success, and the grown
  Lifecycle (72 bytes), Network (128) and Widget (216) tables. On 1.3.1 the three new ids answer "unknown service". An ABI 5
  plugin is refused by 1.3.1 and loads on 1.4.0.
- Limit: only the tables were queried. No wrapper call, no listener and no `TownChanged` event was exercised.
- This matches the README's versioning section ("Several SDK releases can use the same plugin ABI"). Nothing to send.
- Policy effect: the answer no longer decides anything. A 1.4.0-only build can declare ABI 5.

## 4. Already requested upstream

All six keep their value under the single-loader policy. None exists only to run one binary on two loaders.

- **#16 part 2: loader version, loader build, game image id, feature query.** Covers old UR-1 and question 2. The issue shows the
  same two header stamps and the same unchanged `buildVersion` and `buildName` that lane R measured. No maintainer answer yet.
- **#16 part 1: replacement registry with a chainable wrap.** Covers question 4 and the wrap half of old UR-2.
- **#20: start signal and window identity.** Covers old UR-5b. Runtime here: R-HARNESS-2 (start line). No answer yet.
- **#19: approval of exactly the installed files.** Covers the player half of old UR-5a. No answer yet.
- **#17: tag for SDK 0.4.0.** Tells which commit loader 1.4.0 matches (RC-13). No answer yet.
- **#2: item drop event.** Maintainer: "will consider for 1.3.2". Not in the 0.4.0 headers. The PD2R drop hook is by signature
  and is expected to work once RC-01 is done, so this issue is only watched.

## 5. Partially covered upstream, with draft comments

### #16: loader-owned sites that are not thunks; the integrity stop on the import table (old UR-2, questions 3 and 5)

- **Covered by #16.** Names and chainable wraps for replaced functions. Lookup by call site or original entry (`FindByRva`).
  Loader identity. The issue also lists the watcher's tolerance of slot writes as an undocumented fact.
- **Gap that #16 does not cover.** (1) Function entries that jump straight into D2RCore without a thunk: 100 of 347 in lane R's
  1.4.0 dump. A record with only `thunkRva` cannot describe them. (2) No distinct result when a plugin stages a hook on a
  loader-owned range (`mutations.h` has `ExpectedBytesMismatch`, `Overlap`, `Conflict`). (3) One more measured point on the
  watcher: D2RCore's import table is inside its scope (runtime R-HARNESS-1).
- **Affected here.** RC-30 (d2r-tools guards on bytes after a thunk, about 22 calls and 12 hooks), `ThunkSlotRva` and
  `SwapThunkSlot` (6 call sites), five of eleven third-party companions (RC-23).
- **Not in the comment.** The debug record as an id (it is equal under both loaders, and the issue's test note 5 wants an id
  that differs). Lookup by call site (already in the issue).

> **Draft comment, not posted.**
> (Posted 2026-12-02, reworded to name PD2-Resurrected: https://github.com/D2RLoader/PluginSDK/issues/16#issuecomment-7357128077. The text below is the draft.)
> Supplementary data from an audit of another mod on 1.4.0-beta. We measured only what is marked "measured".
> Measured, on read-only dumps of the rebuilt image without plugins (game build 95032): the 1.4.0 image has 347 function entries
> that jump to D2RCore. 242 go through `.maho`, 5 through `.koishi`, and 100 jump directly with no thunk. It also has 3,229
> redirected call sites.
> 1. Could a registry record carry a `kind` field (thunk, direct entry jump, redirected call site)? For the 100 direct entries
>    `thunkRva` would be 0, and a plugin could still learn that the loader owns the function.
> 2. A distinct result from `stageInlineHook`, `stageBytePatch` and `InstallInlineHook` on a loader-owned range, for example
>    `FailureReason::LoaderOwned`, would let a plugin log "the loader owns this now" instead of a byte mismatch.
> 3. One data point for the watcher's contract. Measured: a test-only plugin that swaps USER32 entries in D2RCore's import table
>    is stopped 0.2 s after it loads ("D2RCore.dll was changed in memory", section `.rdata`, RVA 0x7D0000 to 0x7D0FFF, exit code
>    0xE0D2C001). We did not test slot writes in the thunk sections ourselves.
> 4. A question on `gameImageId`: does it change with every loader build, or only when the rebuilt image changes?

### #20: pointer input for test plugins (old UR-5c, UR-5d, question 10)

- **Covered by #20.** Start signal, window identity, the game window handle for plugins.
- **Gap that #20 does not cover.** Scripted pointer state. The PD2R harness plugin swaps USER32 import entries in the game image
  and in D2RCore, so that cursor position and button reads return scripted values. On 1.4.0 the watcher ends the game for the
  D2RCore swap (runtime R-HARNESS-1). The SDK has key listeners only (`input.h`).
- **The failure here differs from the one in the issue.** There the harness ran and its clicks failed on the window title. Here
  the game is ended before any click. This audit confirms only the start line change (runtime R-HARNESS-2). It did not check the
  window title.
- **Weak point, kept out of the request.** Forced termination was refused once, with the trust dialog open, on one process
  (R-PROC-1). A window close worked in the other runs. One observation is not enough to ask for a stop feature.
- **Affected here.** RC-40 (4 days), RC-41.

> **Draft comment, not posted.**
> (Posted 2026-12-02, reworded to name PD2-Resurrected: https://github.com/D2RLoader/PluginSDK/issues/20#issuecomment-7357128713. The text below is the draft.)
> Supplementary feedback from another test setup. Our harness fails for a different reason than the one described above.
> Measured: our start tool waits for the old "D2R startup complete." line and times out on 1.4.0-beta, as the issue describes.
> Not measured by us: the window title.
> One addition, scripted pointer state. Our test plugin made cursor position and button reads return scripted values by swapping
> USER32 import entries in the game image and in D2RCore. On 1.4.0-beta the D2RCore swap ends the game 0.2 s after the plugin
> loads (integrity stop, `.rdata` RVA 0x7D0000 to 0x7D0FFF). The game window handle from proposal 5 would not help here, because
> D2RCore reads the pointer itself. A call for plugins in the game-wide folder, for example
> `setTestPointer(context, x, y, buttons)` on the UI thread, would cover it. So would a statement that posted window messages
> reach every input read.
> A side observation, seen once: with the trust dialog open, a forced termination of the game process by the same user was
> refused. Closing the window worked. Is that intended?

### #14: pool size keys (old UR-9)

- **Covered by #14.** A capacity key for the HD model asset cache, "ideally for every asset cache".
- **Gap.** The block pools. 1.4.0 has `entity_pool_mb` and a larger renderer pool. core-events also grows the JSON, object, job
  and texture pools with the game's own pool-add call (RC-10).
- **Nature: assumption.** The pool part of core-events was off in R2 (image mismatch). Nothing shows that its growth fails or
  doubles on 1.4.0. Post only after a run with that part on.

> **Draft comment, not posted, send only after verification.**
> Related need: the block pools. A large content mod also outgrows the JSON, object, job and texture pools. We add blocks at
> load with the game's own pool call. A key like `entity_pool_mb` for these pools, and one log line per pool with its size at
> start, would let a plugin skip its own growth when the loader already did it.

## 6. New requests warranted

### UR-6 Function-table registration (P2; nature: deficiency, header; policy effect: unchanged)

- **Affected.** core-rules: 70 slots in nine skill and missile function tables, 27 table or pointer writes. core-events: monster
  AI, object operate and item spell slots (7 writes). Found by signature, written with the patch API.
- **Limitation.** No header covers these tables. `data_tables.h` is read-only. `reimplementation_exports.h` has eight helpers.
- **Proposal.** `registerTableFunction(context, TableKind, index, fn, previous*)` for skill start and do (server, client),
  missile do, hit and damage, monster AI, object operate, item spell. Called at `DataTablesLoaded`. Later registrations chain.
  `Conflict` when a non-chaining owner holds the slot. It could be a set of named entries in #16's registry; reference #16.
- **Removes.** No work for the 1.4.0 cutover. At later cutovers, 70 slots and 34 writes stop depending on signatures.
- **Send after** a run with the engine parts on confirms these writes install on 1.4.0. The request must not claim a break.

### UR-8 Damage dealt after the total, on clients too (posted 2026-12-02 as upstream #22; P2; nature: deficiency, header; policy effect: unchanged)

- **Affected.** d2r-tools dps-counter (one inline hook on damage application). Floating damage in a third-party companion.
- **Limitation.** `combat.h` `DamageEvent` is one damage type before the total. It runs only in the hosting process.
- **Proposal.** `DamageDealtEvent` (attacker, target, total, flags), read-only, after native processing. On a guest it is
  delivered for hits the client is told about.
- **Removes.** 1 hook. No cutover work: runtime R2-1 shows the hook on at the same address on 1.4.0.

### Question 7: config sync guarantees (posted 2026-12-02 as upstream #23; documentation; absorbs old UR-10; nature: undocumented; policy effect: unchanged)

- Does the config sync ever remove or reset a key a mod sets, including unknown ones? When does a migrated value take effect?
- Runtime (R-CFG-1, R2-4): the mod config was rewritten once. All values were kept and were live in the same session. The
  shared stash kept its 26 pages. So this works but is not documented. Touches RC-11, RC-20.

### Question 8: save downgrade (documentation; nature: undocumented; policy effect: lower priority)

- Runtime R2-5: version 6 saves are one-way. On 1.3.1 a version 6 character is not listed, and a version 6 shared stash stops
  every character from entering a game. The README names a `Recovery` copy only for a missing page plugin.
- Question: is a way back intended, or a longer-lived version 5 copy than the ten rotating backups? Touches RC-24.
- Under the policy nobody goes back to 1.3.1. The question matters only as a safety net if the cutover itself has to be undone.

## 7. Pending runtime verification

Both checks need the engine parts **on**. That needs a diagnostic build whose guard accepts the 1.4.0 image. Lane R could not
run them with the released binaries (R2-1: almost every engine part is off).

| Item | Exact experiment | If it passes | If it fails |
|---|---|---|---|
| UR-3: wrappers that may replace the command | RC-08: deposit above the gold pool limit and use a map item on 1.4.0. Are the native handler table and handler still reached? | nothing to send; the home-made hooks stay | send UR-3 (draft below); P0 for the gold pool rule |
| UR-7: timed state event before the checks | RC-07: one hit each with crushing blow, open wounds, thorns and slow against a dummy; compare with the old loader | nothing to send | move the four rules to `CombatService`; send UR-7 for the two parts it cannot cover |

Also still open, as part of the #14 comment: pool sizes with the pool part on. As part of RC-06, not an upstream item: experiment
X5, whether a boss keeps its native second aura when `decideAura` sets the first.

Moved out of pending: question 1 (settled, R2-6, section 3); the exit code on close (R3-1, section 10); the trust question
(R2-1); the start-up hang (not reproduced, R2-1); the boss aura failure mode (fails closed, R2-1); config stripping (did not
happen, R2-4).

### UR-3 draft, to send only if RC-08 fails (policy effect: unchanged)

- **Affected.** `core-rules/stash_gold_cap.cpp:56-116` (handler-table slot of the gold transfer command; cuts a deposit to the
  room left in a pool over all shared tabs). `core-events/map_events.cpp:496-499` (use-item handler).
- **Limitation.** `network.h`: "A wrapper cannot change the bytes of a command". Outcomes are `Done`, `Rejected`, `PassThrough`.
  `client_commands.h` publishes five layouts. Others are raw bytes with "Do not guess its fields".
- **Proposal.** `ClientCommandRequest::callNextWith(token, bytes, size)` next to `callNext`. Same opcode. Size checked against
  the opcode's native size. Once per request. The base handler validates the new bytes as real ones. Same for server commands.
  A new `FieldEnd` constant marks availability. Reference #12 and #13 for layouts. Add the item commands a lock or stack rule
  needs (from the PD2R source comments: 0x1F, 0x21, 0x45, 0x46, 0x55; to verify before sending).
- **Alternatives.** Handle the command in the wrapper and return `Done` (re-implements native validation). A per-tab gold key
  (cannot express a pool).
- **Removes.** RC-08b and the re-implementation fallbacks of RC-08. 3 sites. 4 to 6 days.

### UR-7 draft, to send only if RC-07 fails (policy effect: unchanged)

- **Affected.** `item/curses.cpp` (curse gate ahead of the native applier), the missile-hit path of `skill/thorns.cpp`.
- **Limitation.** `combat.h`: `TimedStateEvent` "runs after the curse resistance and immunity checks". `ItemEffectEvent` covers
  handlers 1 to 40. The missile-hit event path has no listener. Listeners are host only.
- **Proposal.** A listener before resistance, immunity and the replace-oldest rule, with `Cancel`, a writable duration and the
  choice of the state to replace. An item effect event for the missile-hit path.
- **Removes.** About 2 days of the RC-07 fallback. The other 3 to 6 days of that fallback use listeners that already exist.

## 8. Ranking

Under the single-loader policy. "Days" are engineer-days removed from the PD2R side.

| Rank | Item | Rows | Sites | Days removed | Why it ranks here |
|---|---|---|---|---|---|
| 1 | #16, with the draft comment | RC-30, thunk part of RC-02, the cause of RC-23, the repeat of RC-01 and RC-21 | 6 thunk-slot sites; about 22 calls and 12 hooks in d2r-tools; 5 companions | 4 now; about 8 at every later loader cutover | With one loader at a time, every loader release is a cutover. This is the only item that makes cutovers cheaper |
| 2 | #20 with the draft comment, and #19 | RC-40, RC-41, RC-22 | harness and tooling | 4 to 6 | Every agent check on 1.4.0 waits on RC-40. #19 removes one click per update for players |
| 3 | UR-3, only if RC-08 fails | RC-08, RC-08b | 3 | 4 to 6 | The only item that could block a rule (the gold pool cut) |
| 4 | UR-6 | none at this cutover | 70 slots, 34 writes | 0 now | Largest home-made surface at later cutovers |
| 5 | UR-7, only if RC-07 fails | part of the RC-07 fallback | 2 | about 2 | small |
| 6 | #14 comment, #17, UR-8, #2 | RC-10, RC-13 | 5 | about 1 | small |

Out of the ranking in U3: question 1 (settled; was second), UR-4 (withdrawn; was third). If RC-08 passes, rank 3 is empty and
UR-6 moves up.

Home-made regardless of any upstream item: the skill logic of core-rules (about 200 hook and patch sites, 53 routes), core-ui's
tooltip and stat-display work, the monster AI of core-events, map events.

## 9. Wait or build now

Only loader 1.4.0 matters. "Trigger" is the event that ends a wait.

| Row | Upstream item | Recommendation | Interim for players | Trigger that ends the wait |
|---|---|---|---|---|
| RC-01, RC-21 | #16 | **Build now.** Guard on the header stamp, as a list of accepted stamps | none | no wait. Switch to the context field when a loader release has it |
| RC-02, RC-30 for released plugins | #16 | **Build now.** RC-02 is a confirmed crash on join (R2-2) | none | no wait |
| RC-30 for the two unreleased plugins | #16 | **Wait** | none; no player has them | a maintainer answer on #16, or the plugin's first release being planned; then build home-made |
| RC-04, RC-05, RC-31 | services exist | **Build now** on the existing services. No fallback path for the old loader is needed | none | no wait |
| RC-06 boss aura | none (UR-4 withdrawn) | **Build now** with `decideAura` in an ABI 5 build | stock boss auras until it ships | no wait |
| RC-07 item event rules | UR-7 | **Run the check first.** If it fails, build on `CombatService` now and send UR-7 for the rest | none | the diagnostic build run |
| RC-08, RC-08b gold pool cut | UR-3 | **Run the check first.** If it fails, ship refuse-only and wait for UR-3 | a deposit above the limit is refused, not cut | a maintainer "no" or one loader release without it; then handle the command in the wrapper |
| RC-10 pools | #14 comment | **Build now** (half a day) | none | no wait |
| RC-13 pin | #17 | **Build now** at `27491ca`, ABI 5 declared | none | the tag; re-pin if it is on another commit |
| RC-22 for players | #19 | **Wait.** Do not write `trusted_mods` for players | one click per update | #19 ships; or the owner decides the click is not acceptable |
| RC-22 for test slots | already supported | done by the owner for the test slot | none | none |
| RC-40 harness input | #20 comment | **Build now**, home-made | none (tooling) | if the home-made way is also stopped, the #20 comment becomes blocking |
| RC-41 start line | #20 | **Build now**: accept the new line | none (tooling) | no wait |
| RC-23 companions | authors; #16 would help them | **Wait**, and decide per entry | three features off; Paladin left-button auras off; exit code on close | the cutover date: an entry without a 1.4.0 build by then is dropped or replaced (owner decision) |

Worth waiting on upstream, in short: only #19 (players' trust click), #16 for the two unreleased plugins, and UR-3 if RC-08
fails. Everything else is cheaper to build now than to wait for.

## 10. Withdrawn, and considered but not requested

Withdrawn in U3:

- **UR-4, aura choice without a plugin ABI gate.** Its only purpose was one binary for both loaders. A 1.4.0-only build declares
  ABI 5 and registers `decideAura` (`encounters.h`). RC-06 stays class 3 and loses its ABI risk. Reopen only if experiment X5
  shows that a plain boss loses its native second aura; that would be a different, narrower request.
- **The exit code 0xC0000409 on close (R2-EXIT-1).** Runtime R3-1: the four PD2R plugins alone close cleanly. The exit comes
  from the third-party companions (one of three, or a pair; not separated further). It belongs to RC-23, not to an SDK request.

Considered and not requested:

- A shared stash gold pool as a loader option: one mod's rule; UR-3 covers it generally.
- Curse resistance, crushing blow and thorns formulas as options: mod rules; the events are the general tool.
- A shared-life rule for boss pairs: expressible with the existing damage and timed state listeners (RC-05).
- Map item use and quest reward hooks: too specific; UR-3 and UR-6 cover the mechanisms.
- A client-side item stat write for tooltip splits: display only; the SDK's item tooltip functions are the better place.
- Player tick and room populate events: the hooks are by signature and no change is known; revisit if one becomes loader-owned.
- Settings dropdown access: widget setters exist on 1.4.0 (CI-SDK-02).
- The start-up hang of CI-BIN-13 as a bug report: not reproduced (R2-1).
- A supported stop for tools: one observation only (section 5, #20).

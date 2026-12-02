# Upstream requests for the PluginSDK and loader (Lane U)

**DRAFT. Nothing here has been submitted. Every submission and every comment is pending owner approval, and pending runtime
verification where marked.**

Requests `loader140-U` and `loader140-U2`. Companion of `remediation-classes.md` (row IDs RC-nn). Checked against the upstream SDK
at commit `27491ca` (SDK 0.4.0, plugin ABI 5), which is still the newest commit on 2026-12-02 (no commit after it, one closed pull
request that was a draft and was not merged, no open one), and against all 20 issues of the upstream SDK repository, read-only. Evidence IDs are those of
`change-index.md` and the lane files. "Runtime" means lane R (`lanes/r-runtime.md`); everything else is static.

## Changes in this revision (U2)

- Added the register of upstream issues (section 2). Ten of them (#12 to #21) were filed on 2026-12-02
  about the same loader 1.4.0 changes and carry no maintainer answer yet.
- **Removed as redundant:** UR-1 (identity) and questions 2 and 4: covered by #16. UR-5 parts a and b (trust, start marker): covered
  by #19 and #20, and `trusted_mods` already exists. Question 6: already supported and documented. Question 9: already documented.
- **Merged:** UR-2 with questions 3 and 5 into one draft comment on #16. UR-5 parts c and d with question 10 into one draft comment
  on #20. UR-9 into a draft comment on #14. UR-10 into question 7.
- **Kept as new requests:** UR-4, UR-6, UR-8, and two documentation questions (7 and 8).
- **Held for a runtime result:** question 1, UR-3, UR-7, and the new exit fault R2-EXIT-1. Lane R's phase R2 results up to its
  step R2-4 are worked in (section 7).
- Every item now has one category and one nature label. Added the ranking across existing and proposed requests and a deferral
  recommendation per remediation row (sections 8 and 9).
- No classification in `remediation-classes.md` changed.

## Contents

1. Categories at a glance
2. Upstream issue register
3. Already supported
4. Already requested upstream
5. Partially covered upstream, with draft comments
6. New requests warranted
7. Pending runtime verification
8. Ranking
9. Defer or build now
10. Considered and not requested

## 1. Categories at a glance

Nature labels: **deficiency** = confirmed SDK deficiency (shown in headers, contract or at runtime); **undocumented** = works or
exists but is not documented; **bug** = loader or SDK bug; **assumption** = unverified, do not send until verified.

| Item (old ID) | Category | Upstream | Nature | Priority |
|---|---|---|---|---|
| Unattended trust for test installs (Q6, UR-5a) | Already supported | README, loader 1.4.0 | documented | none |
| Loader version string (part of UR-1) | Already supported | `core_exports.h`, ordinal 1 | undocumented (header only) | none |
| Saved items of a page whose plugin is missing (Q9) | Already supported | README, commit `f7528e0` | documented; outcome to check | none |
| Game image and loader identity, capability query (UR-1, Q2) | Already requested | #16 part 2, open | deficiency | P1 |
| Supported coexistence with replaced functions (Q4) | Already requested | #16 part 1, open | deficiency | P1 |
| Stable start signal and window identity (UR-5b) | Already requested | #20, open | deficiency (runtime) | P1 |
| Installer approval by file hash (UR-5a, players) | Already requested | #19, open | deficiency | P2 |
| SDK tag that matches loader 1.4.0 (RC-13) | Already requested | #17, open | undocumented | P2 |
| Item drop event | Already requested | #2, open, "will consider" | deficiency | P2 |
| Loader-owned sites beyond thunks, watcher scope, stamp stability (UR-2, Q3, Q5) | Partially covered | #16 | deficiency; watcher scope undocumented | P1 |
| Pointer input for test plugins, supported stop (UR-5c, UR-5d, Q10) | Partially covered | #20 | deficiency (runtime); stop undocumented | P1 |
| Pool size keys for the other pools (UR-9) | Partially covered | #14 | assumption | P2 |
| Aura choice without a plugin ABI gate (UR-4) | New request | none | deficiency (header) | P1 |
| Function-table registration (UR-6) | New request | none | deficiency (header) | P2 |
| Damage dealt after the total, on clients too (UR-8) | New request | none | deficiency (header) | P2 |
| Config sync guarantees (Q7, UR-10) | New request (question) | none | undocumented | P2 |
| Save downgrade path (Q8) | New request (question) | none | undocumented | P2 |
| New services for ABI 4 plugins (Q1) | Pending runtime | related #17 | assumption | decides feasibility |
| Command wrappers that may replace the command (UR-3) | Pending runtime | related #12, #13 | contract deficiency; need is an assumption | P1, P0 if RC-08 fails |
| Timed state event before the checks (UR-7) | Pending runtime | none | assumption | P2 |
| Exit fault when a 1.4.0 game with plugins closes (R2-EXIT-1) | Pending runtime | none | assumption (possible bug, not bisected) | none yet |

Counts: already supported 3, already requested 6, partially covered 3, new 5 (3 requests, 2 questions), pending runtime 4.
No item is P0 today.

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
  "Mod plugins and the trust prompt" (commits `bafb1b0`, `eeb7ba4`). Loader 1.4.0 or newer; not tied to a plugin ABI.
- Runtime: lane R, R2-1: "The active mod is in trusted_mods. Its plugins and patches load without a check." No dialog.
- Limits stated by the README: a trusted folder is never checked again. Fine for test slots (RC-22), not for players (#19).

### Loader version string (part of old UR-1)

- `CoreExports::VersionInfo` (`"Version"`, ordinal 1) in `core_exports.h` returns the loader version text. Public ordinal range.
  Present in the header at the 1.3.1-era tags too; not run by this audit. Needs `GetProcAddress` on D2RCore and parsing, which
  #16 asks to replace by a context field. No request from us.

### Saved items of a page whose plugin is missing (was question 9)

- README, custom pages (commit `f7528e0`, "Clarify saved page ownership in 1.4.0"): identity is plugin ID plus `logicalId`,
  independent of install scope; for a missing page plugin "the loader first copies the original character save into the
  `Recovery` folder". Loader 1.4.0 with extended saves.
- Not stated: what the loaded character then holds. RC-09 stays; the outcome is one of lane D's runtime checks.

## 4. Already requested upstream

- **#16 part 2: loader version, loader build, game image id, feature query.** Covers old UR-1 and question 2. Their evidence equals
  ours (same two stamps, same unchanged `buildVersion` and `buildName`). No maintainer commitment. Nothing to add beyond the
  comment in section 5.
- **#16 part 1: replacement registry with a chainable wrap.** Covers question 4 and the wrap half of old UR-2.
- **#20: start signal and window identity.** Covers old UR-5b. Runtime here: R-HARNESS-2. No commitment.
- **#19: approval of exactly the installed files.** Covers the player half of old UR-5a. No commitment.
- **#17: tag for SDK 0.4.0.** Not in our first draft. It answers "which commit does loader 1.4.0 match" for RC-13, and points at
  the README header that still says ABI 4. No commitment.
- **#2: item drop event.** Maintainer: "will consider for 1.3.2". Not in the 0.4.0 headers. Our drop hook works unchanged, so we
  only watch it.

## 5. Partially covered upstream, with draft comments

### #16: loader-owned sites beyond thunks, watcher scope, stamp stability (old UR-2, questions 3 and 5)

- **Covered by #16:** names and chainable wraps for functions routed through thunks; lookup by call site or entry; loader identity.
- **Remaining gap.** (1) Not every loader-owned site is a thunk: lane R's 1.4.0 dump has 347 entry jumps of which 100 go straight
  into D2RCore, 3,229 redirected call sites, 25 call slots and 25 data slots. (2) `MutationService` gives no distinct result when a
  staged hook lands on a loader-owned site (`mutations.h`: `ExpectedBytesMismatch`, `Overlap`, `Conflict` only). (3) The integrity
  watcher's scope is undocumented; runtime R-HARNESS-1 shows D2RCore's import table is inside it. (4) Whether the game image id is
  fixed across the 1.4 line.
- **Affected here.** RC-30 (d2r-tools guards on bytes after a thunk, about 22 calls and 12 hooks), `ThunkSlotRva` and
  `SwapThunkSlot` (6 call sites), five of eleven third-party companions (RC-23).

> **Draft comment, not posted.**
> Independent numbers from another mod's audit of 1.4.0-beta, and four additions.
> Read-only dumps of the rebuilt image without plugins (game build 95032): 1.3.1 has 3,444 loader-owned sites; 1.4.0 has 3,839:
> 347 function entries that jump to D2RCore (100 directly, 242 through `.maho`, 5 through `.koishi`), 3,229 redirected call sites,
> 25 call slots, 25 data slots. 8,511 ranges (578,518 bytes) of game code differ between the two images.
> 1. Please let `FindByRva` answer for every kind, not only thunks: an entry jump without a thunk and a redirected call site
>    should return the same record with a `kind` field.
> 2. A distinct result from `stageInlineHook`, `stageBytePatch` and `InstallInlineHook` when the range is loader-owned (for
>    example `FailureReason::LoaderOwned`) would let a plugin log "the loader owns this now" instead of a byte mismatch.
> 3. Please document what the integrity watcher covers. Observed: a test-only plugin that swaps USER32 entries in D2RCore's import
>    table is stopped 0.2 s after load ("D2RCore.dll was changed in memory", section `.rdata`, RVA 0x7D0000 to 0x7D0FFF, exit code
>    0xE0D2C001). You report that slot writes in the game image are tolerated. Which of the two is a contract?
> 4. For `gameImageId`: does it stay the same across 1.4 builds when only D2RCore changes? Signature caches would then key on
>    `gameImageId` plus `loaderBuild`. A candidate that already exists: the game's debug record (RSDS GUID and age) sits at the
>    same RVA with the same value in the 1.3.1 and the 1.4.0 image, while the header stamp differs.

### #20: pointer input for test plugins and a supported stop (old UR-5c, UR-5d, question 10)

- **Covered by #20:** start signal, window identity, the game window handle for plugins.
- **Remaining gap.** Scripted pointer state: D2RCore reads cursor position and button state itself, and the only home-made way
  (import swap inside D2RCore) is stopped by the watcher (runtime R-HARNESS-1). Ending a run: 1.4.0 processes refuse termination
  by the same user while a loader dialog is open (runtime R-PROC-1). The SDK has key listeners only (`input.h`).
- **Affected here.** RC-40 (4 days), RC-41.

> **Draft comment, not posted.**
> Same findings in another test setup, with two additions.
> 1. Scripted pointer state. Our test plugin made cursor position and button reads return scripted values by swapping USER32
>    import entries in the game image and in D2RCore. On 1.4.0-beta the D2RCore swap ends the game (integrity stop, `.rdata` RVA
>    0x7D0000 to 0x7D0FFF). A call for plugins in the game-wide folder, for example `setTestPointer(context, x, y, buttons)` on
>    the UI thread, or a statement that posted window messages are enough for every input read, would cover it.
> 2. Ending a run. With the trust dialog or an error dialog open, terminating either process as the same user is refused
>    ("Access denied"); closing the window works. Is that intended, and is there a supported way for a tool to end a run?

### #14: pool size keys (old UR-9)

- **Covered by #14:** a capacity key for the HD model asset cache, "ideally for every asset cache".
- **Remaining gap.** The block pools: 1.4.0 has `entity_pool_mb` and a larger renderer pool; core-events also grows the JSON,
  object, job and texture pools with the game's own pool-add call (RC-10).
- **Nature: assumption.** Not shown that the home-made growth fails or doubles on 1.4.0. Post only after lane R reports pool sizes.

> **Draft comment, not posted, send only after verification.**
> Related need: the block pools. A large content mod also outgrows the JSON, object, job and texture pools; we add blocks at load
> with the game's own pool call. The same kind of key as `entity_pool_mb` for these pools, and one log line per pool with its
> size at start, would let a plugin skip its own growth when the loader already did it.

## 6. New requests warranted

### UR-4 Aura choice without a plugin ABI gate (P1; nature: deficiency, header)

- **Affected.** `core-rules/boss_aura.cpp`: thunk-slot swap of the umod 30 handler plus two redirected calls, to give bosses a
  pick from eight monster aura skills at a level from the monster level. RC-06, 3 sites.
- **Limitation.** `encounters.h`: `ProviderRegistration::decideAura` is read "only from a plugin built with plugin ABI 5 or
  newer" (`version.h`, `D2RL_PLUGIN_ENCOUNTER_AURA_ABI_VERSION`), and loader 1.3.1 loads ABI 2 to 4 only (CI-BIN-01). Apart from
  the prime evil mark, every other 1.4.0 addition is gated by service size. `auras[1]` applies only for a Herald or with a policy.
  Loader, runtime (R2-1): "boss aura pick FAILED (umod 30 table entry is not a loader thunk)", bosses 0 of 1 installed, so the
  home-made path fails closed on 1.4.0. **To verify before sending:** the second-aura behaviour (X5).
- **Proposal.** Gate `decideAura` like other fields: `HasEncounterServiceField` plus the registration's `structSize`, readable
  from an ABI 4 plugin. Server side, once per boss before the native aura is added, deterministic from `seed`; the result may name
  any skill of the loaded skill table. State whether `seed` is the monster's name seed. An invalid skill keeps the native aura.
- **Alternatives.** A second ABI 5 plugin for one rule; `ModifierPolicy` (narrows the loader's own list only).
- **Benefit.** Mods with custom boss auras keep one binary for both loader lines.
- **Removes.** The ABI split of RC-06 and its share of RC-14; 3 to 5 days.

### UR-6 Function-table registration (P2; nature: deficiency, header)

- **Affected.** core-rules: 70 slots in nine skill and missile function tables, 27 table or pointer writes; core-events: monster
  AI, object operate and item spell slots (7 writes). Found by signature, written with the patch API.
- **Limitation.** No header covers these tables; `data_tables.h` is read-only; `reimplementation_exports.h` has eight helpers.
- **Proposal.** `registerTableFunction(context, TableKind, index, fn, previous*)` for skill start and do (server, client),
  missile do, hit and damage, monster AI, object operate, item spell. Called at `DataTablesLoaded`; later registrations chain;
  `Conflict` when a non-chaining owner holds the slot. Could be expressed as named entries of #16's registry; reference #16.
- **Removes.** No 1.4.0 work; 70 slots and 34 writes stop depending on signatures. **Send after** lane R confirms these writes
  install on 1.4.0, so the request does not claim a break that is not there.

### UR-8 Damage dealt after the total, on clients too (P2; nature: deficiency, header)

- **Affected.** d2r-tools dps-counter (one inline hook on damage application); floating damage in a third-party companion.
- **Limitation.** `combat.h` `DamageEvent` is one damage type before the total and runs only in the hosting process.
- **Proposal.** `DamageDealtEvent` (attacker, target, total, flags), read-only, after native processing; on a guest, delivered
  for hits the client is told about.
- **Removes.** 1 hook; no 1.4.0 work (the hook loads on 1.4.0 per lane C).

### Question 7: config sync guarantees (documentation; absorbs old UR-10; nature: undocumented)

- Does the config sync ever remove or reset a key a mod sets, including unknown ones? When does a migrated value take effect,
  in the first session or after a restart? Runtime so far (R-CFG-1, R2-4): the mod config was rewritten once, all values were
  kept and live in the same session, and the shared stash kept its 26 pages. So this is working but undocumented behaviour. If the answer is "no guarantee", ask for a
  `required_settings` block that the loader applies and logs each start. Touches RC-11, RC-20.

### Question 8: save downgrade (documentation; nature: undocumented)

- Is there a way back for a character saved as version 6, or a way to keep the version 5 copy beyond the ten rotating backups?
  The README names a `Recovery` copy only for a missing page plugin. Touches RC-24.

## 7. Pending runtime verification

Lane R phase R2, state at the last read of `lanes/r-runtime.md` for this revision (steps R2-1 to R2-4 done):

- All four PD2R plugins see the image mismatch and resolve 361 of 367 addresses; almost every engine part is off (confirms RC-01).
- Joining a game faults at 0x34b440 two seconds later (confirms B1-01 and RC-02); with three parts on the off list it is stable.
- Padlock: "skipped PlrMsgDispatch: 0 matches"; the old dispatch address holds only padding on 1.4.0 (confirms RC-04).
- Boss aura fails closed (confirms RC-06). No integrity stop in any plugin session; 63 detours installed, none on changed bytes.
- The checks below need the engine parts **on**, which needs a build whose guard accepts the 1.4.0 image. R2 cannot run them
  with the released binaries, so they stay pending until a diagnostic build exists.

| Item | Exact experiment | If it passes | If it fails |
|---|---|---|---|
| Question 1: services 22 to 24 and the grown service sizes for an ABI 4 plugin | X4, X7: an ABI 4 build at SDK `27491ca` queries Stat, Combat, ChatCommand and checks the wrapper `FieldEnd` constants on 1.4.0 | no upstream item; README's versioning section already describes this design | loader bug or undocumented gate: file a question with the query results; class 3 rows then need ABI 5 |
| UR-3: wrappers that may replace the command | RC-08: deposit above the gold pool limit and use a map item on 1.4.0; are the native handler table and handler still reached | nothing to send; the home-made hooks stay | send UR-3 (draft below), P0 for the gold pool rule |
| UR-7: timed state event before the checks | RC-07: one hit each with crushing blow, open wounds, thorns and slow against a dummy; compare with 1.3.1 | nothing to send | move the four rules to `CombatService` and send UR-7 for the curse gate and the missile-hit path |
| Part of UR-4 | X5: `decideAura` second aura on a boss that is neither a Herald nor under a policy | UR-4 keeps its text | add the second aura to UR-4 |
| Part of the #16 comment | watcher scope: PD2R's own slot swaps on 1.4.0 without an integrity stop (so far: no stop with 63 detours in the game image, slot swaps not yet active) | drop point 3's question, keep the request to document it | report as observed |
| R2-EXIT-1 | bisect: close a 1.4.0 game with one plugin at a time; exit code 0xC0000409 two seconds after the main loop ends, saves complete | plugin-side fix, nothing to send | loader bug report with the minimal plugin and the monitor report |

Moved out of pending in this revision: the trust question (already supported, runtime R2-1); the start-up hang (not reproduced
with the same plugin set, R2-1; nothing to send; #18 is a different stop); the boss aura failure mode (runtime R2-1, now in
UR-4); config stripping and the first-session values (did not happen, R2-4; question 7 is now documentation only); game image
identity (same debug record in both images, R2-3; now in the #16 comment).

### UR-3 draft, to send only if RC-08 fails

- **Affected.** `core-rules/stash_gold_cap.cpp:56-116` (handler-table slot of the gold transfer command; cuts a deposit to the room
  left in a pool over all shared tabs), `core-events/map_events.cpp:496-499` (use-item handler), `core-ui/inventory_lock.cpp`
  (refuses moves of locked items; RC-04 uses the existing `Rejected` outcome).
- **Limitation.** `network.h`: "A wrapper cannot change the bytes of a command"; outcomes `Done`, `Rejected`, `PassThrough`.
  `client_commands.h` publishes five layouts; others are raw bytes with "Do not guess its fields".
- **Proposal.** `ClientCommandRequest::callNextWith(token, bytes, size)` next to `callNext`: same opcode, size checked against the
  opcode's native size, once per request; the base handler validates the new bytes as real ones. Same for server commands. New
  `FieldEnd` constant; older loaders keep refuse-only. Reference #12 and #13 for layouts, and add the item commands a lock or
  stack rule needs (from our sources: 0x1F, 0x21, 0x45, 0x46, 0x55; to verify before sending).
- **Alternatives.** Handle the command in the wrapper and return `Done` (re-implements native validation); a per-tab gold key
  (cannot express a pool).
- **Removes.** RC-08b and the re-implementation fallbacks of RC-08; 3 sites; 4 to 6 days.

### UR-7 draft, to send only if RC-07 fails

- **Affected.** `item/curses.cpp`, `item/crushing_blow.cpp`, `skill/thorns.cpp`, `skill/slow_prime_evil.cpp`.
- **Limitation.** `combat.h`: `TimedStateEvent` "runs after the curse resistance and immunity checks"; `ItemEffectEvent` covers
  handlers 1 to 40; the missile-hit event path has no listener; listeners are host only.
- **Proposal.** A listener before resistance, immunity and the replace-oldest rule, with `Cancel`, a writable duration and the
  choice of the state to replace; an item effect event for the missile-hit path.
- **Removes.** The RC-07 fallback, 5 to 8 days.

## 8. Ranking

By remediation removed (existing and proposed together):

| Rank | Item | Rows | Sites | Days removed | Feasibility effect |
|---|---|---|---|---|---|
| 1 | #16 with the draft comment | RC-30, thunk part of RC-02, the cause of RC-23, the repeat of RC-01 and RC-21 | 6 thunk-slot sites, about 22 calls and 12 hooks in d2r-tools, 5 companions | 4 now; about 8 per later loader update | high for upkeep; none for the first migration |
| 2 | Question 1 (runtime) | RC-04, RC-05, RC-31, RC-14 | 4 | 5 to 10 (RC-14) | the largest: one binary or two |
| 3 | UR-4 | RC-06, share of RC-14 | 3 | 3 to 5 | material while both loaders are supported |
| 4 | #20 with the draft comment, #19 | RC-40, RC-41, RC-22 | harness only | 4 to 6 | every agent check on 1.4.0 depends on RC-40 |
| 5 | UR-3 (only if RC-08 fails) | RC-08, RC-08b | 3 | 4 to 6 | material for the gold pool rule only |
| 6 | UR-7 (only if RC-07 fails) | RC-07 fallback | about 6 | 5 to 8 | low |
| 7 | UR-6 | none on 1.4.0 | 70 slots, 34 writes | 0 now | low now, high for later loader updates |
| 8 | #14 comment, UR-8, #2, #17 | RC-10, RC-13 | 5 | about 1 | none |

Home-made regardless of any upstream item: the skill logic of core-rules (about 200 hook and patch sites, 53 routes), core-ui's
tooltip and stat-display work, the monster AI of core-events, map events.

## 9. Defer or build now

| Row | Upstream item | Recommendation | Cost of waiting; interim for players; risk |
|---|---|---|---|
| RC-01, RC-21 | #16 | **Build now.** Reading the PE stamp works today | Waiting blocks everything. Adopt the context field later (S) |
| RC-02 (crash on join confirmed at runtime), RC-30 for released plugins | #16 | **Build now**, minimal: resolve the slot from the call site at run time, as #16 reports working | Waiting leaves released plugins off on 1.4.0. Risk: the registry may forbid raw slot writes later; then a second small change |
| RC-30 for unreleased plugins (better-auras, better-automap) | #16 | **Defer** | No player has them. No cost |
| RC-06 boss aura | UR-4 (new) | **Defer if both loaders stay supported**; build with `decideAura` now if 1.3.1 is dropped | Interim: stock boss auras on 1.4.0, a parity deviation to list. Risk: upstream declines; then a small ABI 5 plugin (3 days) |
| RC-08b gold pool cut | UR-3 | **Wait for the RC-08 result.** If it fails, ship refuse-only and defer the cut | Interim: a deposit above the limit is refused instead of cut. Risk: semantics of a changed command may differ from our draft |
| RC-07 fallback | UR-7 | **Wait for the RC-07 result.** If it fails, build on `CombatService` now | The four rules are core item rules; waiting is not acceptable |
| RC-22 for players | #19 | **Defer.** Do not write `trusted_mods` for players | Interim: one click per update. Risk: none |
| RC-22 for test slots | already supported | **Do now** (owner sets `trusted_mods`) | none |
| RC-41 start line | #20 | **Build now**: accept both lines | Minutes of work; adopt the signal later |
| RC-40 harness input | #20 comment | **Build now** | Waiting blocks every agent check on 1.4.0. Risk: the home-made way may also be stopped; then only upstream helps |
| RC-10 pools | #14 comment | **Build now** (half a day) | none |
| RC-13 pin | #17 | **Build now** at `27491ca`, re-pin to the tag later | Risk: the tag lands on another commit; one more bump |
| RC-23 companions | #16, #12 | **Wait** (authors and upstream); decide per entry | Interim: three features off, Paladin left-button auras off. Risk: an author does not update; then an in-house rebuild |

## 10. Considered and not requested

- A shared stash gold pool as a loader option: one mod's rule; UR-3 covers it generally.
- Curse resistance, crushing blow and thorns formulas as options: mod rules; the events are the general tool.
- A shared-life rule for boss pairs: expressible with the existing damage and timed state listeners (RC-05).
- Map item use and quest reward hooks: too specific; UR-3 and UR-6 cover the mechanisms.
- A client-side item stat write for tooltip splits: display only; the SDK's item tooltip functions are the better place.
- Player tick and room populate events: the hooks work unchanged; revisit if one becomes loader-owned.
- Settings dropdown access: widget setters exist on 1.4.0 (CI-SDK-02).
- The start-up hang of CI-BIN-13 as a bug report: not reproduced (R2-1), nothing to reproduce for upstream.

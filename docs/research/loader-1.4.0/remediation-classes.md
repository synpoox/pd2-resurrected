> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

# Loader 1.4.0 remediation classes (Lane U)

Request `loader140-U`. Draft for the migration feasibility decision. Nothing here is implemented, and the decision to support loader
1.4.0 has not been taken. Built on the lane files in `lanes/` and `change-index.md`; their IDs are cited, not repeated.

**Revision U3 (single-loader policy, 2026-12-02).** PD2R targets exactly one loader version, with a clean cutover to 1.4.0-beta.
Effects on this file: **RC-14 (class 4, one release for both loaders) is void.** RC-06 stays class 3 and loses its ABI risk: a
1.4.0-only build declares plugin ABI 5 and calls `decideAura` directly. RC-13 may declare ABI 5 instead of holding ABI 4. The
class 3 rows (RC-04, RC-05, RC-31) need no path for the old loader. No other row changes its class. The totals in section 4 still
list RC-14 as optional; read it as zero. Runtime R2-6 settled the ABI question (an ABI 4 plugin gets the new services on 1.4.0;
tables only). Runtime R3-1 placed the exit code on close (R2-EXIT-1) in the third-party companions: it belongs to RC-23 and is
no longer unclassified. RC-07 and RC-08 stay unverified until a diagnostic build accepts the 1.4.0 image.

**Revision U2 (reconciliation with upstream issues and lane R phase R2).** No row changed its class. `upstream-requests.md` now
maps rows to existing upstream issues: RC-01, RC-02, RC-21, RC-23, RC-30 to #16; RC-10 to #14; RC-13 to #17; RC-22 to #19 (and
`trusted_mods`, already supported, for test slots); RC-40 and RC-41 to #20. Its section 9 says per row whether to build now or wait.
Runtime results since the first draft (lane R, R2-1 to R2-4): RC-01 confirmed (image mismatch, 361 of 367 addresses, engine parts
off); RC-02 confirmed (fault at 0x34b440 two seconds after joining a game; stable with three parts on the off list); RC-04
confirmed (dispatch signature has 0 matches); RC-06 confirmed to fail closed; RC-20 better than feared (config values kept and
live in the first session, 26 stash pages kept); RC-24 confirmed (version word 5 to 6 written). The start-up hang did not
reproduce. **New and not yet classified:** R2-EXIT-1, exit code 0xC0000409 when a 1.4.0 game with the plugins closes (saves
complete, not bisected). RC-07, RC-08 and RC-12 are still unverified: their checks need a build whose guard accepts the image.

## 1. How to read this

- One row per **root cause** (RC). Each row has exactly one class for the planned approach on today's evidence. Where a runtime check
  can change the class, the fallback is named in the row detail.
- Classes: **1** configuration or data change; **2** straightforward compatibility fix (guard, stamp, signature cache, offset
  re-verification, pin or manifest bump, tool fix); **3** migration to an existing supported SDK API; **4** substantial architectural
  rewrite; **5** missing upstream capability (see `upstream-requests.md`).
- A hook that works unchanged on 1.4.0 once the image guard accepts the build needs no migration and stays in RC-01.
- Effort is engineer-days of one experienced plugin developer, including review and town-only game checks: S up to 1 day, M 2 to 5,
  L 1 to 3 weeks, XL more. Not included: waiting for the owner, for third-party authors, or for upstream.
- **Evidence level.** No PD2R plugin has run on 1.4.0 (R-BLOCK-1). What exists: static reading of sources and SDK headers, the target
  install's own logs (from a different PD2R build, v-review-1 section 0), and lane R's read-only memory dumps of 1.3.1 and of 1.4.0
  **without plugins**. "Dump" below means that pair. Everything else is static.

### Counts used (static)

| Plugin set | Hook and patch call sites | Other |
|---|---|---|
| core-rules (B2 inventory, 126 files) | 26 inline hooks, 30 signature hooks, 44 redirected calls, 27 table or pointer writes, 40 byte patches = **167** | 70 skill and missile function-table slots, 53 routes, 63 rules, 83 signature scans |
| core-events (source count by this lane) | 12 inline hooks, 9 signature hooks, 7 table writes = **28** | 6 memory pools grown, 2 SDK page or panel registrations |
| core-ui (source count by this lane) | 3 inline hooks, 14 signature hooks, 1 write = **18** | native calls by signature |
| settings-host | 0 | native dropdown calls by signature |
| d2r-tools, 11 plugins (lane C) | 45 hooks, 1 byte patch, 1 key-slot write | about 22 fixed-RVA calls in one plugin |

PD2R total: **213** hook and patch sites plus 70 table slots. Known or suspected to be touched by a 1.4.0 change: **16** sites
(known: RC-03 to RC-06, 8 sites; suspected: RC-07 and RC-08, 8 sites). The other **about 197** have no known change.
Of the 12 detour sites that lane R found on or next to changed bytes, this lane attributes 5 to PD2R sources (0x10CE6A Gheed store,
0x495F51 and 0x495F65 boss aura, 0x4518C9 poison hook, 0x4F2FA0 padlock), 3 to third-party companions by their logs (0x12BBE0,
0x4ACE80, 0x4BA0F0); 4 are unattributed (0x2C1DE1, 0x4A9520, 0x4BBAD1, 0x544C3B). Support for that: the dump shows 62 of 68 core-rules address constants with the same
first 16 bytes on both loaders, 6 that are loader jumps on both, none in a rewritten block; 214 of the 226 detour sites that all 17
mod plugins and the harness make on 1.3.1 land on bytes that are identical on 1.4.0; 361 of 367 signatures resolve at the same RVA
(A2, B1). Limit: first 16 bytes and signature windows only, and 1.4.0 rewrote 578,518 bytes of game code in 8,511 ranges, so a
callee deeper in a hooked function can still differ.

## 2. Summary table

| ID | Root cause | Class | Needed for 1.4.0 | Effort | Risk | Confidence | Depends on |
|---|---|---|---|---|---|---|---|
| RC-01 | Image guard compares the PE stamp at `exeBase` with the 1.3.1 loader file stamp; signature cache keyed on it | 2 | required | M (4) | medium | high (cause), medium (no second break) | RC-41 tools, RC-22 |
| RC-02 | Engine calls and thunk-slot helpers that use `imageBase` fail open when the guard refuses | 2 | required as hardening | M (3) | low | high | with RC-01 |
| RC-03 | Signatures and call sites lost or shifted by 1.4.0 code changes | 2 | required | S (1) | low | medium | RC-01 |
| RC-04 | Server message dispatch rewritten under the padlock hook | 3 | required | M (3) | medium | medium | RC-13 |
| RC-05 | Poison application now loader-owned under the shared-life hook | 3 | required | M (3) | medium | low to medium | RC-13 |
| RC-06 | Boss aura handler entry no longer a loader thunk; its call sites changed | 3 | required for the feature | M (3) | high (ABI) | medium | RC-13, RC-14 |
| RC-07 | Item event rules lean on D2RCore's private event dispatch | 2 | verify first | S (1) | high if it fails | low | RC-01 |
| RC-08 | Client command handlers replaced by table slot or fixed address | 2 | verify first | S (1) | high if it fails | low | RC-01 |
| RC-09 | Custom page registration sits behind the part gate | 2 | required (item loss) | S (1) | low | high | none |
| RC-10 | Home-made pool growth overlaps the loader's new pool settings | 2 | required check | S (0.5) | low | medium | RC-01 |
| RC-11 | New native options overlap or contradict PD2R rules | 1 | required | S (1) | medium | medium | RC-20 |
| RC-12 | core-ui and settings-host depend on UI code that 1.4.0 reworked | 2 | verify first | M (3) | medium | low | RC-01 |
| RC-13 | SDK pin predates the 1.4.0 services | 2 | required for class 3 rows | S (1) | low | high | none |
| RC-14 | One release for both loaders | 4 | optional (owner decision) | L (5 to 10) | high | medium | all class 3 rows |
| RC-20 | Mod config is rewritten by the loader's config sync; new keys and defaults | 1 | required | S (1) | medium | medium | none |
| RC-21 | Release metadata, stage check, launcher and downloader pin loader 1.3.1 | 2 | required | M (2) | low | high | RC-01 |
| RC-22 | Mod plugins need a trust decision per install and per update | 1 | required | S (0.5) | low | high (runtime) | none |
| RC-23 | Third-party companions refuse or run with parts off | 1 | required decisions | S (1) + external | high | high (logs) | authors |
| RC-24 | Save format moves one way; both installs share one save path | 1 | required | S (1) | high (data) | medium | none |
| RC-25 | Multiplayer across loader versions and Shared plugin sets | 1 | required (notes) | S (1) | medium | medium | RC-23 |
| RC-30 | d2r-tools guards and addresses that include loader thunks | 2 | required | M (4) | medium | medium | RC-13 |
| RC-31 | Automap key handled by a write into a key slot | 3 | required for the feature | S (1) | low | medium | RC-13 |
| RC-32 | d2r-tools release metadata and verification of the plugins that load | 2 | required | S (1) | low | medium | RC-30 |
| RC-40 | Test harness swaps imports inside D2RCore; the watcher ends the game | 2 | required for any agent check | M (4) | high | high (runtime) | none |
| RC-41 | Tooling keyed on 1.3.1 text, stamps and process behaviour | 2 | required | M (3) | low | high | none |

Conditional class 5 row, not counted as required: **RC-08b** (section 3).

## 3. Row detail

### RC-01 Image guard and signature cache (class 2)

- **Cause.** `build_guard::Matches` (toolkit `shared/plugin-common/src/build_guard.h`) compares the stamp at `exeBase` with
  `0x6ab3782c`. Loader 1.4.0 shows the embedded game image's own stamp `0x69a774a9` there (CI-BIN-04, E-02; dump: image size differs
  too). On a mismatch `d2r::Bind()` leaves `imageBase` at 0 and every engine part stays off (B1-04, B2-01, B2-04).
- **Covers.** All of core-rules (167 sites, 70 slots; control installs skills 140/140, items 27/27, bosses 1/1, mercai 5/5), the
  engine parts of core-events (28 sites) and core-ui (18 sites), settings-host's native calls. About 197 sites need nothing else.
- **Fix.** Accept the 1.4.0 image; build the signature cache for it from lane R's dump with `tools/make_signatures.py`; add the six
  entries the cache lacks (B1: `DamageTypeStepSlot` and `RecordOffsets` are cache-only; `PoisonApply`, `PoisonApplyHook`,
  `SpawnCheatKey`, `PathSetTargetXY`). Design point from v-review-1: key the cache on the game stamp **and** the loader build, or
  rely on per-entry byte checks, because a later loader can move loader-owned detours without changing the game stamp.
- **Assumption.** The cache generator works on a 1.4.0 dump without change (thunk sections now sit at the image end).
- **Verify at runtime.** Per-part install counts equal the control; no access violation on the first server tick (B1-01); a town
  feature sweep; three starts (CI-BIN-13 hang did not reproduce without plugins, so it needs the plugins or that install).
- **Static only:** the claim that the hooked functions behave the same.

### RC-02 Fail-open engine calls (class 2)

- **Cause.** Parts with `engine=false` or a `uses` list still install when the guard refuses and then call `imageBase + offset` with
  `imageBase` 0: nativestats `LevelOf` on the first server player tick, nativearea on a treasure-class drop (B1-01 to B1-03,
  v-review-1). `ThunkSlotRva` and `SwapThunkSlot` (6 call sites in core-rules: `charms.cpp`, `stash_stacks.cpp`, `boss_aura.cpp`)
  assume an `FF 25` thunk. `merc_rules.cpp` ends the process on a failed patch (v-review-1 gap).
- **Fix.** Resolve by `sig::` entry, make a part refuse when any address it uses is unresolved, replace process termination by a
  logged refusal. RC-01 alone removes today's crash; this row keeps the next loader update from crashing.
- **Verify.** Start once with a deliberately wrong stamp: no crash, parts off, log says why.

### RC-03 Lost or shifted signatures and call sites (class 2)

- **Covers.** `PathSetTargetXY` call-site signature (6 uses: `decoy.cpp`, `whirlwind.cpp` x3, `uber_diab_run.cpp` x2; the callee
  0x342a50 may be intact, B2-03, v-review-1); `SpawnCheatKey` 0x40fc39 (1 patch); the Gheed store call site 0x10CE6A in
  `core-events/maps/gheed_store.cpp` (dump: within 16 bytes of changed bytes); 2 cache-only values. 2 hook or patch sites, 6 calls.
- **Verify.** Decoy, Whirlwind and the Uber Diablo run move as on 1.3.1; map vendor stock; spawn cheat in a test slot.
- **Fallback.** If a callee was rewritten, that feature moves to its own row.

### RC-04 Padlock (class 3)

- **Cause.** `core-ui/inventory_lock.cpp` hooks the server message dispatch (N5, D-05). Dump: 0x4F2FA0 starts a 402-byte rewritten
  block and D2RCore now replaces the message dispatchers (CI-BIN-05). 1 hook.
- **API.** `NetworkService::wrapClientCommand` (`network.h`; service field end 88; no plugin ABI gate in the header), return
  `Rejected` for a command on a locked item. Not on 1.3.1 (service is 64 bytes there; detect with `serviceSize`).
- **Semantic differences.** One wrapper per opcode per plugin, so each item command is registered separately; commands other than
  the five published layouts arrive as raw bytes that the plugin parses itself (as it does today); wrappers run on the host only;
  the header says to treat every command as retried (CI-SDK-13).
- **Verify.** A 1.4.0 loader serves the wrapper fields to an ABI 4 plugin (experiments X4, X7); every lock path refuses; a TCP/IP
  guest cannot move a locked item.

### RC-05 Shared life of the final boss pair (class 3)

- **Cause.** `core-events/rathma_life.cpp` wraps the damage-type step slot and hooks poison application inline at 0x4518C9. Dump:
  that site is within changed bytes; 1.4.0 replaces poison and burn application (CI-BIN-05). 1 hook, 1 slot wrap.
- **API.** `CombatService::registerDamageListener` (one damage type after resistance and absorb, `damage` writable) and
  `registerTimedStateListener` (poison is state 2) in `combat.h`; `StatService::setUnitStat` on the server thread for the partner's
  life. Service ABI 1, 1.4.0 only, host only.
- **Semantic differences.** The header forbids starting a new effect on the same target from the callback; applying the poison to
  the partner is a different target but must be checked. The damage listener fires for every hit in the game, so the filter must be
  cheap.
- **Fallback.** Re-derive the hook site on 1.4.0 if the code around it is still native (class 2). Unknown until a dump with the hook.

### RC-06 Boss aura (class 3)

- **Cause.** `core-rules/boss_aura.cpp` swaps the thunk slot of the umod 30 handler and redirects two calls (0x495F50, 0x495F64).
  On 1.4.0 the table entry is not a loader thunk (B2-02) and both call sites are within changed bytes (dump). 1 slot swap, 2 redirects.
  Its header says a failed install keeps the loader's handler, so the expected 1.4.0 result is stock auras, not a crash.
- **API.** `Encounters::ProviderRegistration::decideAura` (`encounters.h`): skill and level per boss from a seed, native picks given
  in `nativeAuras`. **Read only from a plugin built with plugin ABI 5**, and an ABI 5 plugin does not load on 1.3.1 (CI-BIN-01).
- **Semantic differences.** `auras[1]` is honoured only for a Herald or with a policy; PD2R keeps the native second aura, which the
  request passes through. The seed may differ from the name seed PD2R uses today (the unit pointer is there to read it).
- **Risk.** core-rules holds this rule; raising the whole plugin to ABI 5 ends 1.3.1 support. Options: a separate small ABI 5 plugin
  for this rule, or accept stock auras on 1.4.0 until upstream lifts the gate (request UR-4). Experiment X5.

### RC-07 Item event rules and D2RCore's event dispatch (class 2, verify)

- **Covers.** Crushing blow and open wounds (`item/crushing_blow.cpp`), thorns (`skill/thorns.cpp`), slow on prime evils
  (`skill/slow_prime_evil.cpp`), the relay in `item_rules.cpp`: the unit-stat event function hook at 0x44d570, two relays in the hit
  events, two missile event calls, one aura slot write (about 6 sites, 4 rules). They hide item event nodes from D2RCore's own
  dispatcher for the call (B2-05). `item/curses.cpp` already avoids the loader-owned state-list function and is not in this row.
- **Why uncertain.** 1.4.0 changed the same area inside D2RCore (duplicate thorns fixed, crushing blow now a service; CI-LOG-05,
  CI-SDK-19). If the node layout or the dispatcher changed, the rule applies twice or not at all. Nothing writes D2RCore pages.
- **Verify.** One hit each with a known crushing blow, open wounds, thorns and slow value against a dummy; compare with 1.3.1.
- **Fallback (class 3, M to L, 5 to 8 days).** `registerCrushingBlowListener`, `registerItemEffectListener` (handlers 1 to 40),
  `registerReflectedDamageListener` in `combat.h`. 1.4.0 only, host only. Missile event 0 has no listener.

### RC-08 Client command handlers (class 2, verify) and RC-08b (class 5, conditional)

- **Covers.** N6 `stash_gold_cap.cpp` swaps a slot of the native handler table (command size 0x11); N7 `core-events/map_events.cpp`
  hooks the use-item handler at a fixed address (D-05). 2 sites.
- **Why uncertain.** D2RCore replaced the message dispatchers. If the new dispatcher no longer goes through the native table or
  handler, both changes are silently dead: no gold pool cap, no map use. Static only.
- **Verify.** Deposit above the pool limit; use a map item. Both in town.
- **Fallback.** N7: a `wrapClientCommand` wrapper that handles the command itself and returns `Done` (a re-implementation of the
  native handler path, M). N6: a wrapper can refuse (`Rejected`), which changes behaviour: PD2R cuts the deposit to the room left.
- **RC-08b.** Cutting the deposit needs the command bytes changed before the base handler, and `network.h` says a wrapper cannot
  change them. If the verify step fails and refuse-only is not acceptable, this is the one missing capability (UR-3). The native
  `shared_stash_gold_per_tab` key is per tab and cannot express a pool over all tabs (v-review-2 on D-04).

### RC-09 Custom page registration behind the gate (class 2)

- **Cause.** The altar page is registered inside the part gate (`ubers/parts.cpp`, D-02). With the part off the loader meets items
  for a page nobody registered: items removed or the load stopped. D-03: the legacy multi-page stop.
- **Fix.** Register the page whenever the plugin loads. **Verify.** Load a character with altar items with the part forced off.

### RC-10 Memory pools (class 2)

- core-events grows six pools; 1.4.0 has `entity_pool_mb` and a larger renderer pool (CI-LOG-14), so two of six may grow twice
  (v-review-1). Fix: skip the two on 1.4.0 or set the key and keep four. Verify from the pool sizes in the log.

### RC-11 Native options against PD2R rules (class 1)

- **Covers.** Gold pickup and stash gold (`gold_pickup.cpp`, `stash_gold_cap.cpp`, B2-06), `use_shared_gold_for_payments`,
  `drop_mercenary_equipment_on_hire`, `relocate_blocked_monster_drops` (B3-03), `item_percent_stat_fix` (B3-02: four jewel prefixes
  and one unique), unlimited Identify against the books and almanac rules (B2-09), the monster HUD against core-ui's monster parts,
  Refresh Stock, Recreate Game (CI-LOG-04).
- **Fix.** One decision per key, set in the mod config, listed in the settings that core-ui repairs. Nothing repairs
  `shared_stash_gold_per_tab` or `item_percent_stat_fix` today (v-review-2).
- **Verify.** Each key's value in the loader log after two starts; one check per overlapping rule.

### RC-12 UI code under core-ui and settings-host (class 2, verify)

- 1.4.0 reworked key bindings (CI-LOG-11), draws plugins in a separate render pass (CI-LOG-10) and ships new layouts (B3-06).
  At risk: padbinds, hotkeys, tabtips, the monster parts, the settings-host dropdown calls with their struct offsets. One changed
  detour site, 0x2C1DE1, is in that region and unattributed. Widget setters exist but only on 1.4.0 (optional, not counted).
- **Verify.** Full-frame and close-up screenshots of every core-ui part on both loaders.

### RC-13 SDK pin (class 2)

- Toolkit and PD2R pin `03a5af9`, d2r-tools `717f727`; both lack the headers that RC-04, RC-05, RC-31 need (E-08, C-06, C-07).
  Bump the pin and keep the declared plugin ABI at 4. Builds and 34 of 34 tests already pass at upstream HEAD (B1), where the build
  declares ABI 5 unless held.
- **Verify.** The built DLL's manifest says ABI 4; it loads on 1.3.1.

### RC-14 One release for both loaders (class 4, optional)

- If 1.3.1 stays supported, every class 3 row needs both paths with detection by service size, RC-06 needs a second binary, and the
  release, test slots and companions manifest double. If 1.4.0 replaces 1.3.1, this row disappears. Owner decision.

### RC-20 to RC-25 Data, release, saves, multiplayer

- **RC-20 (class 1).** The first 1.4.0 session rewrites the mod config (B3-01, R-CFG-1: values kept, 9,241 to 14,616 bytes) and
  runs with default tab and stack values until a restart (v-review-2, experiment X1). Ship the config already in 1.4.0 form.
- **RC-21 (class 2).** `release.toml` (`loader_versions`, `image_timestamp`), `release/stage.py` `check_game_image` (E-01), the
  package manifest, launcher readiness and its downgrade advice (E-06), the downloader's loader version (E-11).
- **RC-22 (class 1).** The trust prompt covers 17 mod DLLs, defaults to Cancel, and returns after every update (B3-05, R-SMOKE-T1).
  Player note; `trusted_mods` in test slot configs (owner action, R-BLOCK-1).
- **RC-23 (class 1).** Lane C2: Stash Search, Item Roll Ranges and Mercenary Drop On Hire refuse to load; Left Click Auras and the
  controller plugin run with most parts off; Cast Triggers is inert on game 3.4 on both loaders. PD2R can only decide per entry:
  keep, drop, or rely on the native option, and move the loader settings carried by the Stash Search entry. Fixes wait on five
  authors (C2-08). Fallback per feature is an in-house rebuild (L or more each), not estimated here.
- **RC-24 (class 1).** Save version 5 to 6 is one-way (D-01); both installs use the same save path and backups rotate after ten
  sessions (v-review-2). Separate save path or a backup step, and a release note. Tool check of the version word is in RC-41.
- **RC-25 (class 1).** Cross-version TCP/IP is refused by design (D-06); a companion that loads on one side only changes the Shared
  set (C2-10); custom pages need a local or host session. Notes only. Native server packets under stricter guest checks (N8) need
  one guest session to verify.

### RC-30 to RC-32 d2r-tools plugins

- **RC-30 (class 2).** Guards that compare bytes after an `FF 25` thunk (better-xp-bar, multispec's about 22 calls, player-bars),
  addresses inside a thunk section (better-auras `tickArg`, better-automap's key thunk; the sections moved, image size 0x5643000 to
  0x3E30000), the aura tick site where a third-party plugin's longer byte check fails on 1.4.0. Read slots at run time instead of
  fixed bytes. Covers 12 of the 45 hooks (better-auras 10, better-automap 2).
- **RC-31 (class 3).** better-automap's Tab key: `InputService::registerKeyListener` with Block (`input.h`, CI-SDK-02) instead of
  the slot write. Needs the pin bump; availability on 1.3.1 to be checked.
- **RC-32 (class 2).** `release/suite.json` names loader 1.3.1 (C-08); dps-counter, potion-counter, quick-npc and
  scrollable-waypoints load on 1.4.0 per lane C and need one in-game check each (lane R has not started this set).

### RC-40 and RC-41 Harness and tooling

- **RC-40 (class 2, high risk).** R-HARNESS-1, confirmed at runtime: the harness plugin swaps USER32 entries in D2RCore's import
  table and the integrity watcher ends the game 0.2 s later. Agent checks on 1.4.0 have keys only until the harness gets cursor
  and button state another way that writes nothing into D2RCore. Whether the game image's own import table is watched is unknown
  and must not be tested by writing blind. Fallback: UR-9.
- **RC-41 (class 2).** `startup_line` (R-HARNESS-2, confirmed), stop that reports success while the process refuses termination
  (R-PROC-1), the crash-file check against the new monitor report (E-07), the zero-plugin false pass (v-review-2 on E-04), slot
  loader sync (E-03), `dump_image.py`, `unit_probe.py` and `make_signatures.py` constants (E-10), save tools that ignore the
  version word (D-09), stale docs (E-09).

## 4. Totals per class

| Class | Rows | Effort (days) | Hook and patch sites covered |
|---|---|---|---|
| 1 Configuration or data | 6 (RC-11, 20, 22, 23, 24, 25) | about 5.5, plus third-party authors | 0 |
| 2 Compatibility fix | 14 (RC-01, 02, 03, 07, 08, 09, 10, 12, 13, 21, 30, 32, 40, 41) | about 30 | about 207 PD2R sites and 70 slots; 12 d2r-tools hooks |
| 3 Existing SDK API | 4 (RC-04, 05, 06, 31) | about 10 | 6 PD2R sites, 1 d2r-tools write |
| 4 Architectural rewrite | 1 (RC-14, optional) | 5 to 10, plus a doubled test matrix | none directly |
| 5 Missing upstream capability | 0 required; 1 conditional (RC-08b) | waits on upstream | 1 |

Required work, 1.4.0 only: about **45 engineer-days** (roughly nine weeks for one developer), if every "verify first" row passes.
If RC-07 and RC-08 fail their checks, add 9 to 12 days and one upstream dependency. Assumptions: the trust decision is made once
by the owner, lane R's dumps are reusable, third-party companions are decided but not rebuilt.

## 5. Critical path

1. **RC-22** trust decision on the test slot (owner), then **RC-41** and **RC-40** so that anything can be checked by an agent.
2. **RC-13** pin bump with ABI 4 held, then **RC-01** with **RC-02** and **RC-03**: the plugins start and about 197 sites install.
3. First 1.4.0 run with plugins: answers RC-07, RC-08, RC-12, the hang (CI-BIN-13) and whether ABI 4 plugins get the new services.
4. **RC-09**, **RC-20**, **RC-24** before any real character is loaded on 1.4.0 (item loss and one-way saves).
5. **RC-04**, **RC-05**, **RC-06**, then **RC-11** and **RC-23** decisions, then **RC-21** and the d2r-tools rows for release.

The owner decisions that shape the plan: drop 1.3.1 or keep both (RC-14, RC-06), and what to do about the three companions that
PD2 parity depends on (Left Click Auras, Stash Search, Cast Triggers).

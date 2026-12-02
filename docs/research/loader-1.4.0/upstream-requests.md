# Upstream requests for the PluginSDK and loader (Lane U)

**DRAFT. Not submitted. Pending owner approval, and pending runtime verification where marked "to verify before sending".**

Request `loader140-U`. Companion of `remediation-classes.md` (row IDs RC-nn below). Checked against the upstream SDK at commit
`27491ca` (SDK 0.4.0, plugin ABI 5) under `include/D2RLPlugin/`. Evidence IDs are those of `change-index.md` and the lane files.
No PD2R plugin has run on loader 1.4.0 yet (R-BLOCK-1), so every claim about plugin behaviour there is static or from lane R's
no-plugin memory dump unless it says "runtime".

Priorities: **P0** blocks migration, **P1** removes large remediation or risk, **P2** quality of life.
**No request is P0 on today's evidence.** UR-3 becomes P0 if the RC-08 check fails; the first question in section 3 can also block.

## 1. Summary

| ID | Request | Priority | Removes (rows; sites; days) |
|---|---|---|---|
| UR-1 | Game image and loader identity for plugins | P1 | recurring RC-01, RC-21, RC-30 work on each loader update; about 8 days per update |
| UR-2 | Query of loader-owned sites and a supported way to coexist | P1 | RC-30 guard work (4 days), most of RC-23's cause, part of RC-02 |
| UR-3 | Command wrappers that may replace the command; more published layouts | P1 (P0 if RC-08 fails) | RC-08b; simplifies RC-04 and RC-08; 3 sites; 4 to 6 days |
| UR-4 | Aura choice without a plugin ABI gate | P1 | RC-06's ABI split, most of RC-14 for that rule; 3 sites; 3 to 5 days |
| UR-5 | Supported test automation: trust, start marker, pointer input, stop | P1 | RC-40 (4 days), parts of RC-41 and RC-22 |
| UR-6 | Function-table registration (skill, missile, monster AI, object, item spell) | P2 | none now; 70 slots and 34 table writes stop depending on signatures |
| UR-7 | Timed state event before the resistance and slot checks; item effect events for the missile-hit path | P2 | RC-07 fallback (5 to 8 days) if needed; home-made curse gate |
| UR-8 | Damage-dealt event after the total, delivered to clients too | P2 | 1 d2r-tools hook; a class of display plugins |
| UR-9 | Pool size keys for the remaining pools | P2 | RC-10; 4 pool growths |
| UR-10 | Mod-declared required loader settings | P2 | part of RC-11 and RC-20 |

## 2. Requests

### UR-1 Game image and loader identity for plugins (P1)

- **Affected.** Every PD2R and d2r-tools plugin that verifies offsets: toolkit `shared/plugin-common/src/build_guard.h`,
  `sig/cache_6ab3782c.inc`, `tools/make_signatures.py`, `testing/unit_probe.py`; release `release.toml` `image_timestamp`;
  d2r-tools per-plugin guards. They read the PE stamp at `PluginContext::exeBase`.
- **Limitation.** `context.h`: `PluginContext` has `buildVersion` and `buildName` for the installed game, nothing for the embedded
  game image, the loader version or the D2RCore build. Loader 1.3.1 shows its own file stamp at `exeBase`; 1.4.0 shows the game
  image's stamp (CI-BIN-04; runtime: lane R dumps, stamps `0x6ab3782c` and `0x69a774a9`, image sizes differ). The same game code
  therefore looks like two builds, and a future loader with the same game stamp can still move its own detours.
- **Proposal.** Fields appended to `PluginContext` (found by `contextSize`), or a `DiagnosticsService` function behind a
  `FieldEnd` constant: `gameImageTimestamp`, `gameImageSize`, the debug GUID and age of the game image, `loaderVersion` (three
  numbers and a pre-release tag), `coreBuildId`. Read-only, any thread, valid from `PluginLoad`. Older loaders: field absent,
  plugin falls back to the PE header. No failure mode beyond absence.
- **Alternatives.** Parse the PE header and debug directory (works today, broke at 1.4.0); hash `.text` (slow, and loader patches
  change it).
- **Benefit.** One documented key for signature caches and offset tables across all plugins; clear refusal messages.
- **Removes.** Not the first RC-01 pass, but its repetition and the wrong-guard class of bug: RC-01, RC-21, RC-30 on each update.

### UR-2 Loader-owned sites: query and coexistence (P1)

- **Affected.** d2r-tools better-xp-bar, multispec, player-bars (guards on bytes after an `FF 25` thunk), better-auras and
  better-automap (addresses inside a thunk section); toolkit `ThunkSlotRva` and `SwapThunkSlot` (`charms.cpp`, `stash_stacks.cpp`,
  `boss_aura.cpp`); third-party companions that refuse on 1.4.0 by byte check or D2RCore fingerprint (lane C2: five of eleven).
- **Limitation.** `diagnostics.h`: `enumerateModificationRanges` reports `Tracked` only for plugin patches the loader manages and
  `Untracked` for anything else; nothing says "this site belongs to the loader" or which D2RCore function serves it.
  `mutations.h` and `patching.h` accept targets inside the game image only (CI-SDK-01). Runtime: 1.3.1 has 3,444 loader-owned
  sites, 1.4.0 has 3,839 (347 entry jumps, 3,229 call sites; lane R). Expected bytes that include a loader detour break on every
  loader update (A2). Writing into D2RCore pages ends the game (CI-BIN-02, CI-LOG-01; runtime R-HARNESS-1).
- **Proposal.** In `DiagnosticsService`: `queryLoaderOwnership(context, rva, size, LoaderOwnershipInfo* out)` giving
  `{ state: Native | LoaderEntry | LoaderCallSite | LoaderSlot, coreExportOrdinal, name }`, and an enumerator in the style of
  `enumerateModificationRanges`. In `MutationService`: accept `stageInlineHook` on a `LoaderEntry` site by chaining (plugin hook
  first, then the loader's replacement as "original"), or return a distinct `FailureReason::LoaderOwned` so a plugin can refuse
  cleanly. Document the watcher's scope: D2RCore pages only, or also thunk sections and slots in the game image.
- **Alternatives.** Dump and diff per loader build (what the audit did; days per update); per-feature services (the right answer
  where one exists, but there will always be sites without one).
- **Benefit.** Plugins stop failing closed on every loader update; conflicts with loader replacements become visible instead of
  double-applying.
- **Removes.** RC-30 guard rework, the cause behind most of RC-23, the thunk part of RC-02. **To verify before sending:** watcher
  scope, and which third-party refusals are byte checks and which are D2RCore fingerprints.

### UR-3 Command wrappers that may replace the command; more layouts (P1, P0 if RC-08 fails)

- **Affected.** `core-ui/inventory_lock.cpp` (hook on the server message dispatch, refuses moves of locked items);
  `core-rules/stash_gold_cap.cpp:56-116` (handler-table slot for the gold transfer command, cuts a deposit to the room left in a
  pool over all shared tabs); `core-events/map_events.cpp:496-499` (use-item handler). Third-party transfer and pickup modules.
- **Limitation.** `network.h`: "A wrapper cannot change the bytes of a command"; outcomes are `Done`, `Rejected`, `PassThrough`.
  `client_commands.h` publishes five layouts (0x3A, 0x47, 0x61, 0x62, 0x65); others arrive as raw bytes with "Do not guess its
  fields". Loader: dump shows the dispatch at 0x4F2FA0 rewritten, D2RCore replaces the dispatchers (CI-BIN-05). Whether the native
  handler table is still used is **to verify before sending** (RC-08).
- **Proposal.** `ClientCommandRequest::callNextWith(token, bytes, size)` next to `callNext`: same opcode, size checked against the
  opcode's native size, once per request; the base handler validates the new bytes as it does real ones. Same for
  `ServerCommandRequest`. Host game thread, wrapper order unchanged. Availability by a new `FieldEnd` constant; older loaders keep
  refuse-only. Failure: `InvalidArgument` on a wrong size, command dropped. Also publish layouts for item move, stash gold
  transfer and use-item commands.
- **Alternatives.** Handle the command fully in the wrapper and return `Done` (re-implements native validation); a per-tab gold
  key (cannot express a pool).
- **Benefit.** Server-side rules that clamp instead of refuse: gold, stack sizes, trade limits.
- **Removes.** RC-08b, the re-implementation fallbacks of RC-08, parsing risk in RC-04.

### UR-4 Aura choice without a plugin ABI gate (P1)

- **Affected.** `core-rules/boss_aura.cpp`: thunk-slot swap of the umod 30 handler plus two redirected calls, to give bosses a
  pick from eight monster aura skills at a level from the monster level.
- **Limitation.** `encounters.h`: `ProviderRegistration::decideAura` is read "only from a plugin built with plugin ABI 5 or
  newer" (`version.h`, `D2RL_PLUGIN_ENCOUNTER_AURA_ABI_VERSION`), and loader 1.3.1 loads ABI 2 to 4 only (CI-BIN-01). Apart from
  the prime evil mark, every other 1.4.0 addition is gated by service size. `auras[1]` applies only for a Herald or with a policy. Loader: the handler entry is no
  longer a loader thunk and both call sites changed (B2-02; dump), so the home-made path fails closed.
- **Proposal.** Gate `decideAura` like other fields: `HasEncounterServiceField` plus the registration's `structSize`, readable
  from an ABI 4 plugin. Server side, called once per boss before the native aura is added, deterministic from `seed`, result may
  name any skill in the loaded skill table. State whether `seed` is the monster's name seed. Failure: an invalid skill keeps the
  native aura.
- **Alternatives.** A second ABI 5 plugin for one rule; `ModifierPolicy` (narrows the loader's own list only).
- **Benefit.** Any mod with custom boss auras keeps one binary for both loader lines.
- **Removes.** The ABI split in RC-06 and its share of RC-14. **To verify before sending:** experiment X5.

### UR-5 Supported test automation (P1)

- **Affected.** Toolkit test harness plugin (import swaps for cursor position and button state; console by D2RCore ordinal),
  `game_ctl start` and `stop`, slot setup.
- **Limitation, all runtime (lane R).** The trust prompt blocks an unattended start (R-SMOKE-T1, CI-SDK-08). The harness's import
  swap inside D2RCore ends the game (R-HARNESS-1). The start line text changed (R-HARNESS-2). 1.4.0 processes refuse termination by
  the same user (R-PROC-1). The SDK has key listeners and `ExecuteConsoleCommand`, no pointer input.
- **Proposal.** (a) Documented non-interactive trust for one install: `trusted_mods` semantics, or a launch option that fails
  instead of prompting. (b) A stable start marker: a lifecycle event or a fixed log token. (c) An input function for plugins loaded
  from the global folder: `injectPointer(x, y, buttons)` on the UI thread, or a statement that swapping D2RCore imports is allowed.
  (d) A supported stop request.
- **Alternatives.** Owner clicks each prompt; hook USER32 itself (unknown against the launcher hardening, CI-BIN-07).
- **Benefit.** CI and agent checks for every mod on the loader.
- **Removes.** RC-40, half of RC-41, the automation part of RC-22.

### UR-6 Function-table registration (P2)

- **Affected.** core-rules: 70 slots in nine skill and missile function tables (server do 17, client do 16, missile server hit 10,
  server start 10, others 17), 27 table or pointer writes; core-events: monster AI slots, object operate slots, the item spell
  table (7 writes). Found by signature, written with the patch API.
- **Limitation.** No header covers these tables; `data_tables.h` is read-only; `reimplementation_exports.h` has eight helpers.
- **Proposal.** `registerTableFunction(context, TableKind, index, fn, previous*)` with table kinds for skill start and do (server,
  client), missile do, hit and damage, monster AI, object operate, item spell. Called at `DataTablesLoaded`; the registering side is
  implied by the kind; later registrations chain. `Conflict` when a non-chaining owner holds the slot.
- **Alternatives.** Keep signature-found writes (works on 1.4.0 as far as the dump shows).
- **Benefit.** The standard way classic mods add skills; removes the largest group of raw writes in any skill mod.
- **Removes.** No 1.4.0 work. **To verify before sending:** that these writes still install on 1.4.0 (first run with plugins).

### UR-7 Earlier timed state event; missile-hit item effects (P2)

- **Affected.** `item/curses.cpp` (curse resistance and slot rule done ahead of the native applier, because the applier's entry is
  D2RCore's), `item/crushing_blow.cpp`, `skill/thorns.cpp`, `skill/slow_prime_evil.cpp` (hide item event nodes from D2RCore's
  dispatcher; hook the unit-stat event function).
- **Limitation.** `combat.h`: `TimedStateEvent` "runs after the curse resistance and immunity checks"; `ItemEffectEvent` covers
  handlers 1 to 40; the missile-hit event path has no listener; all listeners are host only.
- **Proposal.** A `TimedStatePreCheck` listener before resistance, immunity and the replace-oldest rule, with `Cancel`, a writable
  duration and the choice of the state to replace; an item effect event for the missile-hit path.
- **Alternatives.** Current hooks (believed to work; RC-07 is the check).
- **Removes.** RC-07's fallback. **To verify before sending:** RC-07 result.

### UR-8 Damage dealt after the total, on clients too (P2)

- **Affected.** d2r-tools dps-counter (one inline hook on damage application); floating damage in a third-party companion.
- **Limitation.** `combat.h` `DamageEvent` is one damage type before the total and runs only in the hosting process.
- **Proposal.** `DamageDealtEvent` (attacker, target, total, flags), read-only, after native processing; on a guest, delivered for
  hits the client is told about.
- **Removes.** 1 hook; no 1.4.0 work (the hook loads on 1.4.0 per lane C).

### UR-9 Pool size keys for the remaining pools (P2)

- core-events grows six pools with the game's own allocator call; 1.4.0 has `entity_pool_mb` and a larger renderer pool
  (CI-LOG-14). Request the same key for the JSON, object, job and texture pools, and the log line that states each size. Removes
  RC-10.

### UR-10 Mod-declared required loader settings (P2)

- The config sync rewrites the mod config once (B3-01; runtime R-CFG-1 kept values) and new keys arrive with defaults that change
  mod rules (`item_percent_stat_fix`, `shared_stash_gold_per_tab`). Request a `required_settings` block that the loader applies
  and logs each start, and that the sync never strips. Removes the repair code in core-ui and part of RC-11 and RC-20.

## 3. Questions for upstream (not feature requests)

1. Does a 1.4.0 loader serve the Stat, Combat and ChatCommand services (IDs 24, 23, 22) and the command wrapper fields to a plugin
   that declares plugin ABI 4? The headers gate only `decideAura` and the prime evil mark on ABI 5. This decides whether one
   binary can serve both loaders (experiments X4, X7).
2. What is the supported identification of the embedded game build for plugins that verify offsets (see UR-1)?
3. Is the image stamp at `exeBase` (`0x69a774a9`) stable across the 1.4 line, and does the game code layout stay fixed while only
   loader-owned sites move?
4. What is the supported way to coexist with a loader-owned site: call through it, never hook it, or ask for a service?
5. Does the integrity watcher cover only D2RCore pages, or also the thunk sections and `FF 25` slots in the game image?
6. How should automated test installs handle the trust prompt and the hash lock on plugin files (`loader-state.json`,
   `trusted_mods`, `ask_before_mod_extensions`); is a per-install non-interactive mode intended?
7. Does the config sync guarantee that it never removes or resets keys a mod sets, including unknown ones, and when does a
   migrated value take effect (first session or after a restart)?
8. Is there a downgrade path for saves written as version 6, or a way to make 1.4.0 keep a version 5 copy beyond its ten backups?
9. Do custom pages registered after the load of a character still receive that character's items, and what happens to items of a
   page no plugin registered (D-02)?
10. Are the 1.4.0 processes meant to refuse termination by the same user (R-PROC-1)?

## 4. What would change feasibility

1. **Question 1.** If ABI 4 plugins get the new services, the class 3 rows fit in the current binaries and RC-14 shrinks to RC-06.
   If not, every class 3 row forces ABI 5 and the end of 1.3.1 support, or two builds.
2. **UR-4.** Without it, boss auras are stock on one loader or core-rules splits.
3. **UR-3.** Only if RC-08 fails; then the gold pool rule has no faithful path.
4. **UR-5.** Does not change what is possible, but every runtime check on 1.4.0 is manual or keys-only until RC-40 is solved.
5. **UR-2.** Decides how often this audit repeats, and it is the common cause behind the companions that PD2 parity needs.

Home-made regardless of any request here: the skill logic of core-rules (about 200 hook and patch sites, 70 table slots, 53
routes), core-ui's tooltip and stat-display work (the Stat service has no client-side item write, `stats.h`), the monster AI of
core-events, map events. These are mod content, and they appear unaffected by 1.4.0 once RC-01 is done.

## 5. Considered and not requested

- A shared stash gold pool as a loader option: one mod's rule; UR-3 covers it generally.
- Curse resistance, crushing blow and thorns formulas as options: mod rules; the events are the general tool.
- A shared-life rule for boss pairs: expressible with the existing damage and timed state listeners (RC-05).
- Map item use and quest reward hooks (Anya, Ormus): too specific; UR-3 and UR-6 cover the mechanisms.
- A client-side item stat write for tooltip splits: display only; better solved with the item tooltip functions already in the SDK.
- Player tick, treasure-class drop and room populate events: the hooks work unchanged; revisit if one becomes loader-owned.
- Settings dropdown access: widget setters exist on 1.4.0 (CI-SDK-02).

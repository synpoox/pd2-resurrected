# Native PD2 maps, phase 0A: runtime audit (#2354)

Part of #2353. Research only: no code, no game run. It sets which code the native map runtime is built from, and the
contracts its lanes share. Rule: reuse, not revert.

Sources read: old `plugin/core-maps` at `d50c5ecd^` (removed by #1058), PRs #280, #284, #287, #380, #382, #496;
Cartographer at d2r-tools `pd2-original-presets-test` `12e31573` (0.1.3 plus the #594 `fixed_layout` seam, MIT,
same owner); this branch's `plugin/`, `files/data/`, `docs/cartographer/contracts.md`, ADR 0006, `docs/features/map-*.md`
and `docs/research/pd2-original-maps-25d/`.

## Findings that drive every decision

1. **The old hooks are fixed RVAs.** Old core-maps hooks `0x5817f0`/`0x581680` (item spell check/use), `0x494a60`
   (monster spawn), `0x42e600` (player regen), `0x508f80` (area monster level), the item and preset spawns, and
   RoomPopulate by address. AGENTS.md now blocks fixed RVAs on new hooks. Cartographer finds the same sites by
   signature (patterns in `src/core/part_signatures.h`, lines 9-103: `ItemSpellCheck`, `ItemSpellUse`, `OpenRedPortal`,
   `GameCounter`, `MonsterSetup`, `PlayerTick`, `PopulateRoom`). The toolkit `d2r::sig` list already has `RoomLevelId`,
   `UnitRoom` and the stat-list calls. So: **recover old logic, put it on existing hooks or on Cartographer's or the
   toolkit's signatures.** Several old sites are already taken today (hook-owner table, section 3), so the runtime
   extends those hooks instead of adding new ones. Only the area monster level has no signature yet (small RE).
2. **The loader cannot hook one address twice** (#1032, `core-events/map_open.cpp:111-112`). Cartographer hooks about 30 sites, including both spell dispatchers,
   MonsterSetup, PlayerTick and PopulateRoom. A spell-16 item whose code is not in `maps.txt` goes to the game's own
   handler, and entry 16 has none (`uber_entry.cpp`: "a key that took 16 reached no handler"). The native runtime
   therefore cannot run beside Cartographer on those sites. It runs **only when `cartographer.dll` is not loaded**. With
   Cartographer loaded it stays off and logs one line, so today's game is unchanged.
3. **Native levels need no generator and no sync.** PD2's map levels are DrlgType 2 preset rows (`Levels.txt`
   137-210, `LvlPrest` 1091-1165). D2R builds them from the tables, and every client builds them from the same
   tables. Cartographer's maze/outdoor generators, level-row writes, map names and map sync exist because its slot
   levels are reused and rewritten at run time. None of that applies to native levels.
4. **Old state was per game, Cartographer's is per process.** Old core-maps kept the open map's lists in D2R's
   per-game counters (`GameCounter`). Cartographer keeps plans keyed by slot level, process-wide, and writes Density
   and AreaLevel into the shared `levels` row. On a host serving several games (the planned server release) that
   leaks between games. **Map context stays per game.**
5. **PD2's stat ids are still there.** `itemstatcost` 371-561 keep PD2's `map_*` stats at their port ids, and the
   old `Routes` table in `map_stats.cpp` uses exactly those ids. Existing saves carry Cartographer's stats 564-653,
   so the runtime routes both families: PD2's directly, Cartographer's through a translation table for existing items.
6. **Side bug (filed as #2356):** `map_events.cpp` `Tier()` treats only levels 138-144 (and trial 171) as map levels.
   Maps m06-m25 open on 152-169, so they roll no map event, Gheed's store never treats them as a map, and they count
   no rooms. `NativeLast = 144` dates from #1231, before #1287 added 152-169.

## 1. Every PD2R dependency on Cartographer, and its replacement

| Dependency | Where | Replaced by |
|---|---|---|
| Companion pin | `companions/manifest.json` (Cartographer 0.1.3) | Removed in the retire lane (B8), last |
| Install | `tools/install.ps1` `-Cartographer`, `$isOurs`, the "mandatory" note (#1188) | B0 adds `-NoCartographer` (skip that one companion) for gate checks; B8 drops the flag and the pin |
| Release packaging | `release.toml` `companions = true`, release rehearsal and `test_release_rehearsal.py` | Unchanged until B8; then Cartographer is not listed |
| Map catalogue | `d2rloader/cartographer/maps.txt`, `slots.txt`, `bosses.txt`, `cartographer.txt` | PD2's own `levels`/`lvlprest`/`misc` rows (Lane C tables) and the runtime's gates; the files stay until B8 |
| Stat routes | `d2rloader/cartographer/statroutes.txt` (13 mod stats, splash, `fixed_layout`) | The runtime's route table (section 3) |
| Arenas | `arenas.txt`, `arenaspots.txt`; levels 145-151 built by Cartographer; `cartographer.arena.v1` read by `arena_spots.cpp`, `uber_entry.cpp`, `dclone_ai.cpp`, `lucion.cpp`, `royal_fire.cpp`, `monster_kits.cpp`, `placements/{dclone,lucion,rathma,bitterdepths}.cpp` | PD2's original arena DS1 levels on the 2.5D route (170 Dclone works: closeout row 10), spots moved into `plugin/placements/`. Owner: the uber arenas stay on Cartographer until a Phase 3 uber lane; it blocks B8 |
| Secondary map | `horazon.cpp` uses `cartographer.open-extra.v1` | B4: native red portal (old `event_portals.cpp`) plus `ApplyMapArea` |
| Room populate | `map_events.cpp` subscribes to `cartographer.room-populate.v1` when present, else hooks RoomPopulate | Keep both paths; without Cartographer the existing own-hook path runs |
| Event link | `plugin/common/event_link.h`, `docs/features/event-link.md`, `plugin/tests/event_link_check.cpp`, `CARTOGRAPHER_SRC` in `plugin/CMakeLists.txt` | Keep the Catalyst marker contract (stat 553, layer 1); the runtime reads it itself. The check's Cartographer half goes in B8 |
| Headers | `plugin/common/cartographer_{arena,open_extra,room_populate}_v1.h` | Deleted in B8 when no consumer is left |
| Map items | `misc` m01-m25, type `cmap` 245 with t1m-t3m, affix rows on Cartographer properties, `cubemain` #1306 recipes, TCs #1307, `stash_home.h` tiers | Rows kept for saves; each m-code opens natively on an original PD2 map (Q1, B7); drops switch to PD2's original maps now (Q2, Lane C) |
| Fixed-layout trial | stat 653, `map-fixed-layout`, statroutes row, levels 171, lvlprest 1096, `map_events.cpp` `FixedCistern` | Superseded: level 171 becomes the native Ruined Cistern; the selector stat stays inert |
| Hook-ownership test | `tools/tests/test_hook_owners.py` (Cartographer owns the spell dispatchers) | B0 rewrites it to the owner table in section 3 |
| Data tests | `test_cartographer_base.py`, `test_cartographer_catalogue_{rows,stats}.py`, `test_native_catalogue.py`, `test_map_{affixes,boss_tier,icon_tiers,monsters,pd2_themes}.py`, `test_arenas.py`, `test_placements.py`, `test_install_plugins.py`, `test_horazon_drops.py`, `test_altar_guardian.py` | Kept while their tables ship; each lane that changes a table updates its test; B8 deletes the Cartographer-only ones |
| Tools | `map_immunities.py` (reads `maps.txt`), `pd2_cutmaps.py` (cuts PD2 map rows, #964), `pd2_merge.py`, `pd2_port.py`, `pd2_25d_automap.py` | `pd2_cutmaps.py`: Lane C narrows or retires the cut; the rest follow their tables |
| Game-check scripts | `tests/game/core_events_checks.py` (Dclone at 145) | The Phase 3 uber lane points it at the native arena |
| Docs | ADR 0006, `docs/cartographer/contracts.md`, `docs/features/map-*.md`, `event-link.md`, `core-rules.md`, `console-commands.md`, `deviations.md`, `agents/game-slots.md`, research notes | A superseding ADR in B0; each feature doc updated by the lane that changes it. Release notes stay as history |
| Code comments only | `leech.cpp`, `quest_drop_game.cpp`, `melee_reach.cpp`, `running_defense.cpp`, `sheet_to_hit.cpp`, `map_items.cpp`, `quantity_drops.cpp`, `map_boss_tc.cpp`, `megademon_ai.cpp`, `property_ids.h` | No change: they avoid Cartographer's hook sites and keep working without it |

## 2. Per feature: source and decision

Recover = the old `core-maps` logic from `d50c5ecd^`, moved onto signatures. Extract = port Cartographer code (MIT,
same owner, with its notice). Keep = today's PD2R code.

| Feature | Old core-maps | Cartographer | Current PD2R | Decision | Why |
|---|---|---|---|---|---|
| Spell 16 open | `map_open.cpp` hooks both dispatchers (RVA); `len` via ItemCalc names the level | Hooks both by signature; level from its `maps.txt` and slot; `UseConsume` patch keeps a refused item | Cartographer only | **Recover** the logic, **extract** the two hook parts and `UseConsume` | Old is PD2's rule (`len` names the level); Cartographer's hook parts are signature-found and already handle a refusal between check and use |
| Portal creation | D2R's `OpenRedPortal` with counter `MAPS` max 1 | The same call and the same `MAPS` key | Cartographer only | **Recover** | Identical engine path; the shared `MAPS` key keeps one map per game even across both plugins |
| Map context | Per-game counters: level, stat lists, area slots, event | Process-wide plans keyed by slot level | `map_events.cpp` keeps event and tier in per-game counters | **Recover** (per game) | Correct for a multi-game host (finding 4) |
| Entry rules | Hell, char level 80, Rite of Passage in Hell, Harrogath, one per game, free spot | Harrogath, Hell, per-map MinCharLevel, one per game | Cartographer | **Recover** | PD2's order and its Rite of Passage gate; refusal keeps the item and sends "can't do that" |
| Stat routing | `Routes` table (PD2 `Divide`: monster 1-999, player 1000s, area 2000s, phys-as-extra 3000) in port ids | `statroutes.txt` targets and its stat plan | Cartographer | **Recover** the table; add a Cartographer-stat translation (section 3) | PD2 parity, ids already right; Cartographer's plan knows no PD2 stat |
| Monster stats | State `map` 244 list on spawn (RVA hook); `item_maxhp_percent` scales maxhp | `MonsterSetup` hook by signature; safe stat-chain walk (fault fixed in its #80) | Cartographer | **Recover** routing in core-events' existing `OnSpawnCore`; **extract** the list helpers | `MonsterSpawned`/`MonsterSetup` are Cartographer's; the spawn core hook is already ours; proven chain walk |
| Player stats | List while in a map level, dropped on leaving (regen event, RVA) | Same rule from the `PlayerTick` hook | Cartographer | **Recover** the rule, **extract** the `PlayerTick` part | `PlayerRegenEvent` is taken by core-rules' gold pickup |
| Area stats | `ApplyArea` rewrites the level's monster region: density, rarity, extra groups, fortify, area level hook `0x508f80` | Writes Density/AreaLevel into the shared `levels` row; `extra_groups`, `drop_tc` behaviours | Cartographer | **Recover** | Per level instance, not the shared table row (finding 4); needs one new signature |
| Boss placement | `map_bosses.cpp`: preset rewrite of `lesserhydra1-3` placeholders by level; slot 5 extra boss (#380) | Boss at the farthest room of its own plan | Cartographer `bosses.txt` | **Recover** | PD2's DS1 presets carry the placeholders; Cartographer's plan does not exist on a preset level. Extends core-events' existing `OnPresetSpawn` |
| Map-area drops | `MapDeathDrops` (#496), `ExtraDropLevels`, unique map drop (`key_drops.cpp`); drop flags on an `ItemSpawn` hook | `drop_tc` behaviour, map-drop service | Cartographer; uber keys in `key_drops.cpp` | **Recover** the map parts into the existing death listener; drop flags at a call site or on the request | `ItemSpawn`'s entry is D2RCore's |
| Lifecycle | Re-entry by the same red portal; per-game counters reset with the game | Same portal; forgets plans on GameLeft | Cartographer | **Recover** | Nothing global to clean |
| Multiplayer (TCP/IP) | Host-side stats; clients build levels from tables | `map_sync` sends map, slot and seed to clients | Cartographer `map_sync` | **Recover** (no sync) | Native levels are table-built on every client (finding 3). A TCP/IP check proves it (B6) |
| Cleanup | Player list removed on leaving a map level | Same, plus plan and panel reset | Cartographer | **Recover** | Same behaviour, per game |
| Map events | `map_events.cpp` keyed on PD2 map levels 138-201 | Own events, off (`EventChance 0`) | `core-events/map_events.cpp` and `maps/*` (Gheed, invaders, Wanderer, Altar, Spire, Void) | **Keep**; re-key `Tier()`/`IsMapLevel` to the native map block and PD2's three tier sets | Current code has every fix since #1058; only its level test is Cartographer-shaped |
| Horazon | `event_portals.cpp`: red portal to a random map of its tier or the next, with area stats | `open-extra.v1` picks a free slot | `horazon.cpp` drops plus `open-extra.v1` | **Keep** the drops, **recover** the portal (`OpenPortalAt` and `ApplyMapArea`) | PD2's pick by tier; no slot service needed |
| Unique maps | `unique_maps.cpp`, `zhar.cpp`, `map_boss_ai.cpp` (bosses by map event value) | None | Cut (#964); `megademon_ai.cpp` kept | **Recover**, merged with `megademon_ai.cpp` | Only source; depends on the preset hook |
| Map recipes | Data (`cubemain`) on PD2 map types; cube ops 30/18 | Cube stamping off (#945) | #1306 rows on `cmap`/t1m-t3m; executor in core-rules | **Keep** the executor and #1306 rows; Lane C restores PD2's own rows | The executor is generic; recipes are tables |
| Affixes | PD2 rows on `map_*` properties | Its stats 564-651 | PD2 rows repointed to Cartographer properties (#1305) | **Keep** the row numbers; Lane C points them back at `map_*` | Saves store the row number and the stat ids, not the property |
| Quality roll | None | Roll hook | core-rules refuses magic on `cmap` (#1415) | **Keep** | Already PD2R's own |
| Panel/UI | None (PD2 shows the affixes on the item) | `map_panel` via the Panel and Resource services, host only | Cartographer | **Not carried** (owner, Q4) | Tooltips are the owner's |
| Visual fixes | None | `map_lighting`, `lut_grade`, `arcane_void`, `tomb_growers`, `automap_reset` | Cartographer | **Not carried**, except `automap_reset` if B6 sees a stale automap | They fix generated slot levels; native lighting is #2324 |
| `open-extra` | n/a | Service for a second map from an open one | Horazon only | **Replaced** by the Horazon row | One consumer |
| `fixed_layout` | n/a | #594 seam (not in any release) | Trial rows, stat 653, level 171 | **Superseded** | Every native map is a fixed layout; the upstream seam is parked: d2r-tools #593 closed as not planned (Q5) |
| Arenas 145-151 | n/a (PD2 had its own levels) | Stamped arena levels and spots | `arena_spots.cpp`, placements | **Stay on Cartographer** until the Phase 3 uber lane | Owner decision; blocks the retire lane |
| Uber keys, portal operate 60, boss-room keep | `map_open.cpp` shared spell 16 with maps | n/a | Spell 19 slot 0 (`uber_entry.cpp`), operate 60 (`map_open.cpp`) | **Keep** | Already moved off spell 16; no conflict |

## 3. Contracts for the lanes

### Plugin, folder and mode

- The runtime is part of **core-events**, in `plugin/core-events/maps/` as `native_*.cpp`/`.h` (picked up by the
  existing `core-events/maps/*.cpp` glob: no CMake edit). Reasons: ADR 0006 keeps one DLL for maps and ubers; map
  events, Horazon, the death listener and the portal operate are already there and read the map context in process.
  No restored `core-maps.dll`, so no cross-plugin service and no load-order race.
- Shared header `maps/native_map.h` (B0, frozen after B0, change = checkpoint): `NativeMapOpen(game)`,
  `NativeMapLevel(game)`, `NativeMapTier(level)`, `IsNativeMapLevel(level)`, `ApplyMapArea(game, level)`, the counter
  keys.
- **Mode:** at load, the native parts check for `cartographer.dll` in the process. Loaded: every native part stays off
  and logs `native maps: off (Cartographer loaded)`. Not loaded: they install. One owner per site at any time.
  **B8 (#2367) removed the switch:** Cartographer is retired, so the native parts always install and the "Cartographer
  loaded" column below is history. Its room-activate fallback and room-populate, open-extra and arena services are gone;
  level 145 (Private) is refused.
- Plugins keep the ADR 0004 image check. No per-event disk logging.

### Hook ownership (one owner per site)

| Site | Found by | Owner (Cartographer absent) | Owner (Cartographer loaded) |
|---|---|---|---|
Today's owners first; a native part never adds a second hook on a taken site, it extends the owner's handler.

| Site | Today's owner | Native work (Cartographer absent) | Cartographer loaded |
|---|---|---|---|
| Item spell check and use dispatchers (entries) | Cartographer | `native_open.cpp` (B1) hooks them, Cartographer's `ItemSpellCheck`/`ItemSpellUse` signatures moved to the toolkit | Cartographer; native off |
| Item spell check/use **tables**, slot 0 (spell 19) | `uber_entry.cpp:418-420` (table patch, no hook) | Untouched; B1 must not write slot 0 | same |
| Use-item handler `0x4f40c0` (`UseItem`) | `map_events.cpp:990` (entry hook) | B1 ports Cartographer's `UseConsume` patch, which edits this function: B1 proves its bytes do not overlap the entry hook, else drops the patch and keeps the item through the check hook | Cartographer patch plus core-events hook (today) |
| `OpenRedPortal`, `GameCounter` (calls only) | none | `native_open.cpp` calls them | n/a |
| Spawn core `0x493cc0` (`SpawnCore`) | `map_open.cpp:143` (uber scaling) | B2 extends `OnSpawnCore` with the monster map stats. Not MonsterSpawned `0x494a60`: Cartographer holds it (`map_open.cpp:111-112`) | same hook; native stats off |
| Player tick | Cartographer (`PlayerTick`) | `native_stats.cpp` (B2) hooks it on Cartographer's signature for player stats. Not `PlayerRegenEvent`: `core-rules/gold_pickup.cpp:151` holds it | Cartographer; native off |
| Room preset spawn | `map_open.cpp:141` (uber and Tristram rewrites) | B3 extends `OnPresetSpawn` (`map_open.cpp:76`) with the map boss swap and the slot 5 extra boss. No hook in `native_area.cpp` | same hook; native part off |
| Item spawn (`ItemSpawn`) | D2RCore (entry unhookable, `maps/invaders.cpp:18`) | B3 sets the drop flags (socketed, ethereal, corrupted) at a call site or on the drop request, not on `ItemSpawn` | n/a |
| Area monster level `0x508f80` | none | `native_area.cpp` (B3), the toolkit's `AreaMonsterLevelFn` signature | not hooked |
| Drop request `DropItemAt` `0x444680` | none | `native_area.cpp` (B3), the toolkit's signature: the map drop flags go on its flags argument (the TC drop's per-item call that fills the request) | not hooked |
| RoomPopulate entry | Cartographer when loaded, else `map_events.cpp` | `map_events.cpp` (keep) | Cartographer; core-events uses its service |
| Room activate `0x48f190` | `map_events.cpp:987` (only beside Cartographer) | Keep | same |
| Monster death | SDK listener | `key_drops.cpp` death steps (B3 adds the map steps) | same |
| Portal operate slot 60, boss-room keep | `map_open.cpp` | Keep | same |

`tools/tests/test_hook_owners.py` holds this table (B0) and fails on a second owner.

### Stat contract

| Family | Ids | Applied by | Rule |
|---|---|---|---|
| PD2 map stats (`map_*`, `treacherous`, `phasing`) | 371-561 (port ids; PD2 id + 53) | `native_stats.cpp` / `native_area.cpp` | Old `Routes` table verbatim; unlisted ear/drop stats route to themselves |
| Catalyst marker `map_force_event` | 553 | `map_events.cpp` | Layer 1 only (`event_link.h`); never a stat buff |
| `corrupted`, `corruptor` | 413, 414 | none | Item-only |
| Cartographer map stats | 564-651 | `native_stats.cpp` via a translation table | 564 `cartographer_map_level` sets the area level; 565-572 and 573-636 map to their PD2 counterparts (the #1305/#1331 pairing, reversed); 637-649 to PD2 drop and extra-group stats; 650-651 to `item_splashonhit`. Only existing saves carry them |
| `item_quantity` | 652 | core-events (keep) | Unchanged |
| `cartographer_map_fixed_layout` | 653 | none | Inert; row kept |
| State `map` | 244 | `native_stats.cpp` | The list's state, as old code |

### ID allocations

| Table | Taken | Native block |
|---|---|---|
| `levels` | 1-169 (Cartographer slots 138-144 and 152-169, arenas 145-151); 170 Dclone fort (PD2 137). Committed levels end at 171 (#2355, PR #2358); 172 and 173 were overlay-only | **171** Ruined Cistern (PD2 174); **172-223** the other 52 PD2 map levels in PD2 Id order; **224 up** the ubers, later. Hard cap 255: `SetPortalDest` takes the level as a byte (`movzx edi, dl`) |
| `lvlprest` Def | ...1094; 1095 UberDiabloLvl; 1096 Ruined Cistern | **1097-1148**, the 52 map levels' presets in the same order |
| `lvlwarp` | Ids ...84 (`ids-lvlwarp.tsv` rows ...89) | list rows **90-95**, **Ids 85-89** as in PD2 (the Barricade pair shares 85) |
| `itemstatcost` | 0-653 | **654 and up**, only if a lane needs a stat (none planned) |
| `states` | 0-290 | **291 and up**, only if needed (none planned) |
| Game counter keys | `MAPS`, `MAPX` (Cartographer), core-events' keys | `MAPS` shared (one map per game); new keys spell `NM` + two letters, listed in `native_map.h` |
| `itemtypes` | `cmap` 245; PD2 t1m-t5m, t1me-t5me | No new type; PD2 map items keep PD2's types |

Lane C writes the rows straight into `files/data` (ADR 0007) and appends only.

### Save compatibility

- Never delete or renumber: `itemstatcost` 371-653, `itemtypes` `cmap` and the t*m types, `misc` m01-m25, the map
  affix rows, `uniqueitems` rows. Stats and affixes are saved by id and row number.
- An m01-m25 item saved with Cartographer must still **load** with Cartographer gone (pure table rows: yes). Each
  m-code **opens natively on an original PD2 map** (Q1): its misc `len` is its PD2 map's level (pairing table in
  `docs/features/map-system.md`). An m-code with no distinct PD2 match (for example m01 and m24 both pair with Spider
  Map 158) is reworked so it has one: name, tier and monsters follow the PD2 map. Its saved 564-651 stats still
  apply through the translation table.
- Prove it once: a save holding a rare m21 with 564-651 stats, loaded with Cartographer unloaded (B7).
- Multiplayer (TCP/IP) is a release target: every lane's game check includes one TCP/IP client step when the feature
  has client-visible state (B1, B2, B4, B6).

## 4. Lane B issues

Lane A (2.5D assets: DS1/DT1, HD art, lighting, collision, automap, performance) and Lane C (PD2 table restoration: levels, misc, affixes, cubemain, TCs, drops, tiers, the type chain, the m01-m25 pairing rows) are outside this note. Lane cap 2.

| # | Title | Goal | Done when | Owns | Blocked by | Order |
|---|---|---|---|---|---|---|
| B0 | Native map runtime skeleton and contracts | `native_map.h`, the Cartographer-loaded switch, hook-owner test, toolkit signatures for the spell dispatchers, `OpenRedPortal`, `GameCounter`, `PlayerTick`; `install.ps1 -NoCartographer`; superseding ADR | Builds; with Cartographer loaded the log shows "off" and the game is unchanged; without it the parts report installed | `maps/native_map.h`, `test_hook_owners.py`, `tools/install.ps1`, toolkit sig entries, `docs/adr/` | none | **Serial checkpoint** |
| B1 | Spell 16 opens a native PD2 map | PD2 gates, `len` to level, red portal, map context, `UseConsume`; one map per game | With Cartographer unloaded, PD2's Ruined Cistern item opens 171 from Harrogath; each gate refuses and keeps the item; the `UseConsume` bytes are shown not to overlap the `UseItem` entry hook; re-entry works; a TCP/IP client enters | `maps/native_open.*` | B0; Lane C's one Cistern item row | Serial after B0 |
| B2 | Monster and player map stats | Recover `Routes`; monster stats in `OnSpawnCore`; player stats on the extracted `PlayerTick` part; list helpers; the Cartographer-stat translation | Unit test of the route table; in game a rare map's monster and player stats apply (log counter) and drop on leaving | `maps/native_stats.*`, the map step in `map_open.cpp` `OnSpawnCore` | B1 | Parallel with B4 |
| B4 | Map events and the Horazon portal on native levels | Re-key `Tier()`/`IsMapLevel`/`MapTier` to the native block and PD2's tier sets; Horazon's native portal to a tier map (no area stats: B3 adds them) | A forced event spawns in 171; Horazon's portal opens a map of its tier or the next | `map_events.cpp`, `horazon.cpp`, `maps/gheed_store.cpp` | B1; #2356 fixed first | Parallel with B2 |
| B3 | Area stats, map bosses, map drops, Horazon area stats | `ApplyArea` (and `ApplyMapArea` on Horazon's portal level), area level hook, boss swap and slot 5 extra boss in `OnPresetSpawn`, map death drops, drop flags off `ItemSpawn` | Signature found; density and extra groups change the counts; the Cistern boss is the Hydra; drop stats drop; Horazon's map carries the area stats | `maps/native_area.*`, `map_open.cpp` `OnPresetSpawn` map step, `key_drops.cpp` map steps, the `ApplyMapArea` call in `horazon.cpp` | B2 (shared route table), B4 (Horazon portal) | Serial after B2 and B4 |
| B5 | Unique maps and their bosses | Recover `unique_maps.cpp`, `zhar.cpp`, `map_boss_ai.cpp` (merged with `megademon_ai.cpp`) | One unique map (not Imperial Boss: #2350) runs its boss death rule | `maps/native_unique.*`, `maps/megademon_ai.cpp` | B3; Lane C unique rows; Lane A layout | Parallel with B7 |
| B7 | Cartographer map items open on original PD2 maps | Every m01-m25 gets a PD2 map's `len`; rework the ones with no distinct PD2 match; saved stats translate | A save with m01-m25 items loads with Cartographer unloaded, and each one opens its PD2 map | `maps/native_stats.*` translation, misc m01-m25 rows (with Lane C) | B2 | Parallel with B5 |
| B6 | Lifecycle, cleanup and TCP/IP gate | Open, re-entry, leave, new game, second game on the host, client entry; automap check | The epic's gate list passes on one map with Cartographer unloaded | tests and docs only (fixes go back to the owning lane) | B3, B4 | Serial |
| B8 | Retire Cartographer | Remove the pin, install flag, headers, Cartographer-only tests and docs (#2367: code side; the table data and its tests go in #2377) | Clean install with no `cartographer.dll`; every retained encounter passes | `companions/manifest.json`, `install.ps1`, `plugin/common/cartographer_*`, tests, docs | B6, B5, B7, the Phase 3 uber lane (arenas) | **Serial, last** |

Shared checkpoints: `native_map.h` and `test_hook_owners.py` change only in B0 (or by a checkpoint PR); `map_events.cpp`
only in B4; `map_open.cpp` (`OnSpawnCore`, `OnPresetSpawn`) only in B2 and then B3; the route table only in B2 and then B3.

## 5. Owner decisions

- **Q1.** Every m01-m25 maps natively to an original PD2 map. One with no PD2 match is reworked so it has one (B7).
  The stat translation stays only for stats already on saved items.
- **Q2.** Drops switch to PD2's original maps on `pd2-original-maps-25d-test` now (Lane C).
- **Q4.** No map panel.
- **Tiers:** PD2 s14 tiers. No map rolls magic naturally (core-rules' `cmap` rule extends to PD2's map types). The
  t3m -> t2m -> t1m parent chain is restored (Lane C).
- **PD2-only level types:** the 16 map levels on PD2-only level types (LevelType above 35) wait for a later engine
  lane; B1-B7 use only levels on stock level types.
- **Uber arenas** stay on Cartographer until a Phase 3 uber lane, so B8 waits on that lane too.
- **Q5.** `fixed_layout` is parked: d2r-tools #593 is closed as not planned.

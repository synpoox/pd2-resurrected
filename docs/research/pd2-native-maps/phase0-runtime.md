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
   signature (`src/core/sig.h`: `ItemSpellCheck`, `ItemSpellUse`, `OpenRedPortal`, `GameCounter`, `MonsterSetup`,
   `PlayerTick`, `PopulateRoom`). The toolkit `d2r::sig` list already has `ItemSpawn`, `PlayerRegenEvent`,
   `RoomLevelId`, `UnitRoom` and the stat-list calls. So: **recover old logic, put it on Cartographer's or the
   toolkit's signatures.** Only `PresetSpawn` and the area monster level have no signature yet (small RE).
2. **Two plugins cannot hook one entry.** Cartographer hooks about 30 sites, including both spell dispatchers,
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
   old `Routes` table in `map_stats.cpp` uses exactly those ids. Existing saves carry Cartographer's stats 564-653.
   The runtime must route both families.
6. **Side bug (filed as #2356):** `map_events.cpp` `Tier()` treats only levels 138-144 (and trial 171) as map levels.
   Maps m06-m25 open on 152-169, so they roll no map event, Gheed's store never treats them as a map, and they count
   no rooms. `NativeLast = 144` dates from #1231, before #1287 added 152-169.

## 1. Every PD2R dependency on Cartographer, and its replacement

| Dependency | Where | Replaced by |
|---|---|---|
| Companion pin | `companions/manifest.json` (Cartographer 0.1.3) | Removed in the retire lane (B8), last |
| Install | `tools/install.ps1` `-Cartographer`, `$isOurs`, the "mandatory" note (#1188) | B0 adds `-NoCartographer` (skip that one companion) for gate checks; B8 drops the flag and the pin |
| Release packaging | `release.toml` `companions = true`, release rehearsal and `test_release_rehearsal.py` | Unchanged until B8; then Cartographer is not listed |
| Map catalogue | `d2rloader/cartographer/maps.txt`, `slots.txt`, `bosses.txt`, `cartographer.txt` | PD2's own `levels`/`lvlprest`/`misc` rows (Lane A tables) and the runtime's gates; the files stay until B8 |
| Stat routes | `d2rloader/cartographer/statroutes.txt` (13 mod stats, splash, `fixed_layout`) | The runtime's route table (section 3) |
| Arenas | `arenas.txt`, `arenaspots.txt`; levels 145-151 built by Cartographer; `cartographer.arena.v1` read by `arena_spots.cpp`, `uber_entry.cpp`, `dclone_ai.cpp`, `lucion.cpp`, `royal_fire.cpp`, `monster_kits.cpp`, `placements/{dclone,lucion,rathma,bitterdepths}.cpp` | PD2's original arena DS1 levels on the 2.5D route (170 Dclone works: closeout row 10), spots moved into `plugin/placements/`. This is Lane C, not runtime; it blocks B8 |
| Secondary map | `horazon.cpp` uses `cartographer.open-extra.v1` | B4: native red portal (old `event_portals.cpp`) plus `ApplyMapArea` |
| Room populate | `map_events.cpp` subscribes to `cartographer.room-populate.v1` when present, else hooks RoomPopulate | Keep both paths; without Cartographer the existing own-hook path runs |
| Event link | `plugin/common/event_link.h`, `docs/features/event-link.md`, `plugin/tests/event_link_check.cpp`, `CARTOGRAPHER_SRC` in `plugin/CMakeLists.txt` | Keep the Catalyst marker contract (stat 553, layer 1); the runtime reads it itself. The check's Cartographer half goes in B8 |
| Headers | `plugin/common/cartographer_{arena,open_extra,room_populate}_v1.h` | Deleted in B8 when no consumer is left |
| Map items | `misc` m01-m25, type `cmap` 245 with t1m-t3m, affix rows on Cartographer properties, `cubemain` #1306 recipes, TCs #1307, `stash_home.h` tiers | Kept for saves (section 3). Their future use is owner question Q1 |
| Fixed-layout trial | stat 653, `map-fixed-layout`, statroutes row, levels 171, lvlprest 1096, `map_events.cpp` `FixedCistern` | Superseded: level 171 becomes the native Ruined Cistern; the selector stat stays inert |
| Hook-ownership test | `tools/tests/test_hook_owners.py` (Cartographer owns the spell dispatchers) | B0 rewrites it to the owner table in section 3 |
| Data tests | `test_cartographer_base.py`, `test_cartographer_catalogue_{rows,stats}.py`, `test_native_catalogue.py`, `test_map_{affixes,boss_tier,icon_tiers,monsters,pd2_themes}.py`, `test_arenas.py`, `test_placements.py`, `test_install_plugins.py`, `test_horazon_drops.py`, `test_altar_guardian.py` | Kept while their tables ship; each lane that changes a table updates its test; B8 deletes the Cartographer-only ones |
| Tools | `map_immunities.py` (reads `maps.txt`), `pd2_cutmaps.py` (cuts PD2 map rows, #964), `pd2_merge.py`, `pd2_port.py`, `pd2_25d_automap.py` | `pd2_cutmaps.py`: Lane A narrows or retires the cut; the rest follow their tables |
| Game-check scripts | `tests/game/core_events_checks.py` (Dclone at 145) | Lane C points it at the native arena |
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
| Monster stats | State `map` 244 list on spawn (RVA hook); `item_maxhp_percent` scales maxhp | `MonsterSetup` hook by signature; safe stat-chain walk (fault fixed in its #80) | Cartographer | **Recover** routing, **extract** the `MonsterSetup` part and the list helpers | Signature and a proven chain walk |
| Player stats | List while in a map level, dropped on leaving (regen event, RVA) | Same rule from the `PlayerTick` hook | Cartographer | **Recover** on toolkit `PlayerRegenEvent` (already a signature) | No Cartographer site needed; same behaviour |
| Area stats | `ApplyArea` rewrites the level's monster region: density, rarity, extra groups, fortify, area level hook `0x508f80` | Writes Density/AreaLevel into the shared `levels` row; `extra_groups`, `drop_tc` behaviours | Cartographer | **Recover** | Per level instance, not the shared table row (finding 4); needs one new signature |
| Boss placement | `map_bosses.cpp`: preset rewrite of `lesserhydra1-3` placeholders by level; slot 5 extra boss (#380) | Boss at the farthest room of its own plan | Cartographer `bosses.txt` | **Recover** | PD2's DS1 presets carry the placeholders; Cartographer's plan does not exist on a preset level. Needs a `PresetSpawn` signature |
| Map-area drops | `MapDeathDrops` (#496), `ExtraDropLevels`, unique map drop (`key_drops.cpp`) | `drop_tc` behaviour, map-drop service | Cartographer; uber keys in `key_drops.cpp` | **Recover** the map parts into the existing death listener | Already on the SDK monster-death listener |
| Lifecycle | Re-entry by the same red portal; per-game counters reset with the game | Same portal; forgets plans on GameLeft | Cartographer | **Recover** | Nothing global to clean |
| Multiplayer (TCP/IP) | Host-side stats; clients build levels from tables | `map_sync` sends map, slot and seed to clients | Cartographer `map_sync` | **Recover** (no sync) | Native levels are table-built on every client (finding 3). A TCP/IP check proves it (B6) |
| Cleanup | Player list removed on leaving a map level | Same, plus plan and panel reset | Cartographer | **Recover** | Same behaviour, per game |
| Map events | `map_events.cpp` keyed on PD2 map levels 138-201 | Own events, off (`EventChance 0`) | `core-events/map_events.cpp` and `maps/*` (Gheed, invaders, Wanderer, Altar, Spire, Void) | **Keep**; re-key `Tier()`/`IsMapLevel` to the native map block and PD2's three tier sets | Current code has every fix since #1058; only its level test is Cartographer-shaped |
| Horazon | `event_portals.cpp`: red portal to a random map of its tier or the next, with area stats | `open-extra.v1` picks a free slot | `horazon.cpp` drops plus `open-extra.v1` | **Keep** the drops, **recover** the portal (`OpenPortalAt` and `ApplyMapArea`) | PD2's pick by tier; no slot service needed |
| Unique maps | `unique_maps.cpp`, `zhar.cpp`, `map_boss_ai.cpp` (bosses by map event value) | None | Cut (#964); `megademon_ai.cpp` kept | **Recover**, merged with `megademon_ai.cpp` | Only source; depends on the preset hook |
| Map recipes | Data (`cubemain`) on PD2 map types; cube ops 30/18 | Cube stamping off (#945) | #1306 rows on `cmap`/t1m-t3m; executor in core-rules | **Keep** the executor and #1306 rows; Lane A restores PD2's own rows | The executor is generic; recipes are tables |
| Affixes | PD2 rows on `map_*` properties | Its stats 564-651 | PD2 rows repointed to Cartographer properties (#1305) | **Keep** the row numbers; Lane A points them back at `map_*` | Saves store the row number and the stat ids, not the property |
| Quality roll | None | Roll hook | core-rules refuses magic on `cmap` (#1415) | **Keep** | Already PD2R's own |
| Panel/UI | None (PD2 shows the affixes on the item) | `map_panel` via the Panel and Resource services, host only | Cartographer | **Not carried** in phase 1; owner question Q4 | Tooltips are the owner's; a panel is optional and host-only |
| Visual fixes | None | `map_lighting`, `lut_grade`, `arcane_void`, `tomb_growers`, `automap_reset` | Cartographer | **Not carried**, except `automap_reset` if B6 sees a stale automap | They fix generated slot levels; native lighting is #2324 |
| `open-extra` | n/a | Service for a second map from an open one | Horazon only | **Replaced** by the Horazon row | One consumer |
| `fixed_layout` | n/a | #594 seam (not in any release) | Trial rows, stat 653, level 171 | **Superseded** | Every native map is a fixed layout; the upstream seam is no longer needed (Q5) |
| Arenas 145-151 | n/a (PD2 had its own levels) | Stamped arena levels and spots | `arena_spots.cpp`, placements | **Lane C** (2.5D originals) | Not runtime; blocks the retire lane |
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
- Plugins keep the ADR 0004 image check. No per-event disk logging.

### Hook ownership (one owner per site)

| Site | Found by | Owner (Cartographer absent) | Owner (Cartographer loaded) |
|---|---|---|---|
| Item spell check and use dispatchers | Cartographer `sig::ItemSpellCheck`/`ItemSpellUse` (move to the toolkit) | `native_open.cpp` (B1) | Cartographer |
| Use-consume patch | Cartographer `UseConsume` | `native_open.cpp` (B1) | Cartographer |
| `OpenRedPortal`, `GameCounter` (calls only) | Cartographer signatures | `native_open.cpp` | n/a |
| Monster setup | Cartographer `sig::MonsterSetup` | `native_stats.cpp` (B2) | Cartographer |
| Player regen event | toolkit `sig::PlayerRegenEvent` | `native_stats.cpp` (B2) | not hooked by core-events |
| Area monster level | new signature from `0x508f80` | `native_area.cpp` (B3) | not hooked |
| Room preset spawn | new signature from the old `PresetSpawn` | `native_area.cpp` (B3, bosses) | not hooked |
| Item spawn (drop flags) | toolkit `sig::ItemSpawn` | `native_area.cpp` (B3) | not hooked |
| RoomPopulate | core-events' own | `map_events.cpp` (keep) | Cartographer, via its service |
| Monster death | SDK listener | `key_drops.cpp` death steps (B3 adds the map steps) | same |
| Spell 19 slot 0, operate 60, boss rooms | existing | `uber_entry.cpp`, `map_open.cpp` (keep) | same |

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
| `levels` | 1-169 (Cartographer slots 138-144 and 152-169, arenas 145-151); 170 Dclone fort (PD2 137); 171 Ruined Cistern (PD2 174); 172 Black Abyss and 173 Djinns Domain Boss (the #2330 overlay ids) | **174 up, at most 64 rows (174-237)**: the other PD2 map and uber levels in PD2 order (PvP 157/159/166 and Guilds 202-206 left out; 62 rows if Q3 keeps 172 and 173). Hard cap 255: `SetPortalDest` takes the level as a byte (`movzx edi, dl`) |
| `lvlprest` Def | ...1094; 1095 UberDiabloLvl; 1096 Ruined Cistern | **1097 up, at most 73 rows**: PD2's 1092-1165 in order, minus 1128 (placed) and the PvP, Guild and `Unused` rows |
| `itemstatcost` | 0-653 | **654 and up**, only if a lane needs a stat (none planned) |
| `states` | 0-290 | **291 and up**, only if needed (none planned) |
| Game counter keys | `MAPS`, `MAPX` (Cartographer), core-events' keys | `MAPS` shared (one map per game); new keys spell `NM` + two letters, listed in `native_map.h` |
| `itemtypes` | `cmap` 245; PD2 t1m-t5m, t1me-t5me | No new type; PD2 map items keep PD2's types |

Lane A writes the rows straight into `files/data` (ADR 0007) and appends only.

### Save compatibility

- Never delete or renumber: `itemstatcost` 371-653, `itemtypes` `cmap` and the t*m types, `misc` m01-m25, the map
  affix rows, `uniqueitems` rows. Stats and affixes are saved by id and row number.
- An m01-m25 item saved with Cartographer must still **load** with Cartographer gone (pure table rows: yes). Its
  **use** after removal is Q1. The default proposal: give each m-code the `len` of its PD2 pair (the pairing table in
  `docs/features/map-system.md`) so it opens natively, with its stats translated.
- Prove it once: a save holding a rare m21 with 564-651 stats, loaded with Cartographer unloaded (B7).
- Multiplayer (TCP/IP) is a release target: every lane's game check includes one TCP/IP client step when the feature
  has client-visible state (B1, B2, B4, B6).

## 4. Lane B issues

Lane A (tables: un-cut PD2's map rows) and Lane C (2.5D arenas and art) are outside this note. Lane cap 2.

| # | Title | Goal | Done when | Owns | Blocked by | Order |
|---|---|---|---|---|---|---|
| B0 | Native map runtime skeleton and contracts | `native_map.h`, the Cartographer-loaded switch, hook-owner test, toolkit signatures for the spell dispatchers, `OpenRedPortal`, `GameCounter`, `MonsterSetup`; `install.ps1 -NoCartographer`; superseding ADR | Builds; with Cartographer loaded the log shows "off" and the game is unchanged; without it the parts report installed | `maps/native_map.h`, `test_hook_owners.py`, `tools/install.ps1`, toolkit sig entries, `docs/adr/` | none | **Serial checkpoint** |
| B1 | Spell 16 opens a native PD2 map | PD2 gates, `len` to level, red portal, map context, `UseConsume`; one map per game | With Cartographer unloaded, PD2's Ruined Cistern item opens 171 from Harrogath; each gate refuses and keeps the item; re-entry works; a TCP/IP client enters | `maps/native_open.*` | B0; Lane A's one Cistern item row | Serial after B0 |
| B2 | Monster and player map stats | Recover `Routes`, extract MonsterSetup and list helpers, the Cartographer-stat translation | Unit test of the route table; in game a rare map's monster and player stats apply (log counter) and drop on leaving | `maps/native_stats.*` | B1 | Parallel with B4 |
| B4 | Map events and Horazon on native levels | Re-key `Tier()`/`IsMapLevel`/`MapTier` to the native block and PD2's tier sets; Horazon's native portal | A forced event spawns in 171; Horazon opens a tier map with area stats | `map_events.cpp`, `horazon.cpp`, `maps/gheed_store.cpp` | B1; #2356 fixed first | Parallel with B2 |
| B3 | Area stats, map bosses and map drops | `ApplyArea`, area level hook, preset boss swap, slot 5 extra boss, map death drops | Signatures found; density and extra groups change the counts; the Cistern boss is the Hydra; drop stats drop | `maps/native_area.*`, `key_drops.cpp` map steps | B2 (shared route table) | Serial after B2 |
| B5 | Unique maps and their bosses | Recover `unique_maps.cpp`, `zhar.cpp`, `map_boss_ai.cpp` (merged with `megademon_ai.cpp`) | One unique map (not 171 Imperial Boss: #2350) runs its boss death rule | `maps/native_unique.*`, `maps/megademon_ai.cpp` | B3; Lane A unique rows; Lane C layout | Parallel with B7 |
| B7 | Old Cartographer map items without Cartographer | Q1's answer (default: `len` pairing plus translation) | A save with m01-m25 items loads and behaves as decided, Cartographer unloaded | `maps/native_stats.*` translation, misc `len` (with Lane A) | B2; Q1 | Parallel with B5 |
| B6 | Lifecycle, cleanup and TCP/IP gate | Open, re-entry, leave, new game, second game on the host, client entry; automap check | The epic's gate list passes on one map with Cartographer unloaded | tests and docs only (fixes go back to the owning lane) | B3, B4 | Serial |
| B8 | Retire Cartographer | Remove the pin, install flag, headers, Cartographer-only tests and docs | Clean install with no `cartographer.dll`; every retained encounter passes | `companions/manifest.json`, `install.ps1`, `plugin/common/cartographer_*`, tests, docs | B6, B5, B7, Lane C arenas | **Serial, last** |

Shared checkpoints: `native_map.h` and `test_hook_owners.py` change only in B0 (or by a checkpoint PR); `map_events.cpp`
only in B4; the route table only in B2 and then B3.

## 5. Owner questions

- **Q1.** After Cartographer is gone, what do m01-m25 items do: open natively on their PD2 pair (default proposal),
  convert by a cube recipe, or stay as inert collectibles?
- **Q2.** Do new drops keep the 25 Cartographer maps, or only PD2's original map items once B1 ships?
- **Q3.** May levels 172 and 173 stay Black Abyss and Djinns Domain Boss, as the #2330 overlay used them? (The overlay
  put Imperial Boss on 171, which is now the Cistern; Imperial Boss moves into the 174 block.)
- **Q4.** Is the map panel (name, level and affixes while inside a map, host only) wanted? It would be extracted from
  Cartographer's `map_panel`.
- **Q5.** Park d2r-tools #593/#594 (`fixed_layout`), or still release it for other mods?
- **Q6.** Distribution rights for PD2's DS1/DT1 inputs (closeout: not cleared). B1 needs one shippable layout, or the
  gate runs on the local overlay only.

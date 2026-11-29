# 2.5D phase 3: one regular map item on an original PD2 layout (#2326)

Part of #2319. Decision only: no installed trial, because no public Cartographer interface can route a map item to a
fixed level and keep the map contract. The generated route stays the default and the only route.

Inspected: Cartographer pinned in `companions/manifest.json` (`release-2026.11.29.1`, `cartographer-0.1.3.zip`,
d2r-tools commit `ac4b552b`), its `docs/cartographer/*`, `plugins/cartographer/include/*_v1.h` and `src/core/tables.cpp`,
`src/engine/portal.cpp` at that tag; this repo's `docs/cartographer/contracts.md`, `docs/features/event-link.md`,
`plugin/core-events/map_events.cpp`; PD2 s14-alliance raw tables and `extract/pd2maps`.

## Representative item and layout

| | Value |
|---|---|
| Item | `m21` "Ruined Cistern" (`maps.txt`: Sewer, Winding, ExtraLarge, Level 88, MinCharLevel 80, Boss `Ancient Cistern Hydra` = `lernaeanhydra2`, Density 220) |
| Generated route today | Cartographer slot `MazeSewer`, level 165 (`slots.txt`), built from Cartographer's maze plan |
| PD2 original | Level 174 `Ruined Cistern Map`, DrlgType 2, LevelType 13 (Act 2 - Sewer), 149 x 189; `LvlPrest` Def 1128 |
| DS1 | `Expansion/Map/RuinedCistern.ds1` `52744c09223c1fca7a833144a8881aae9520ffe72c8727303147f155c6f81356` (variants `RuinedCisternV2.ds1` `a05e4776...`, `V3` `47ed1aee...`) |

Why this pair: the same name and boss on both sides, one item for one layout, and a vanilla LevelType. PD2's LevelType 13
row is not stock: it appends `PD2assets/NEW_chamb.dt1` and `PD2assets/oasisWalkable.dt1`, so a later art lane still owns
those tiles. Level 170 (the phase 0 Dclone stand-in) is a fixed encounter, not a regular map item, so it is not the
representative here.

## Routes compared

| Route | Result |
|---|---|
| Keep generated (default) | Works today. Every behaviour below is preserved because nothing changes. |
| `maps.txt` `Tileset` `Preset` | Refused at load: `tables.cpp:274` "Preset maps are gone: use Cave or Crypt." (d2r-tools #154 removed the Preset portal, room picker and map sync path). |
| Repoint the Sewer slot at a DrlgType 2 copy of PD2 174 | `slots.txt` is installer-written and names one level per tileset (`MapSlotName` derives the slot from `Tileset` only, `tables.cpp:1430`). It would turn every Sewer map fixed for good (no generated route, no refusal path), and the maze hooks would plan a preset level (outdoor slots refuse a wrong DrlgType, `tables.cpp:1412`; maze slots are not checked). Rejected. |
| `arenas.txt` + `cartographer.arena.v1` | Fixed, but stamped from stock frame-plus-fill pieces in an outdoor DrlgType 3 row, not from a DS1 file, and "an arena is not a map: no portal item, no map event, Boss or stat". The service is read-only spot lookup. |
| `cartographer.open-extra.v1` | Opens a random free `maps.txt` slot from an already open map. It cannot name a level and needs an open source map. |
| `cartographer.room-populate.v1`, `cartographer.map-drop.v1` | Per-room populate and per-drop callbacks. Neither opens a portal or binds map state to a level. |
| PD2R's own spell-16 hook opening a portal to level 174 | Bypasses Cartographer's open: its stat routes, density, Boss, drop behaviours, map panel and names, `MAPS` one-per-game counter, map sync and returns would not run, and two plugins would act on the same item use. Rejected by #2319 ("preserve the current Cartographer item, stat, event and portal contracts"). |

## Behaviour under the best existing fixed route

None of the routes above reaches a fixed level as a map, so each behaviour is judged against "a fixed level opened
outside Cartographer's map open" (the only way to get there today).

| Behaviour | Preserved? | Evidence |
|---|---|---|
| Item identity, tiers, affixes | Item yes, effect no | The item stays in `misc.txt`; its affixes only act through Cartographer's open (`tables.md` "Map item rarity and modifiers"). |
| Stats (`cartographer_mon_*`, `map-level`, `statroutes.txt`) | No | Applied by Cartographer when a map opens, keyed by the open map's slot level (`portal.cpp:405`). |
| Acquisition, recipes | Yes | Drops and `cubemain.txt` act on the item, not the level. |
| Density, Uniques | No | Written into the slot level's row at open; Uniques paced over the plan's rooms. |
| Boss and loot | No | Boss placed at the end of the plan's path; map-drop behaviours fire for map monsters. No plan on a preset. |
| Event forcing, markers, rewards | No | PD2R `map_events.cpp` keys its tier by level (`IsMapLevel`, `NativeFirst/NativeLast`); the Catalyst marker is read through the map open (`event-link.md`). |
| Extra-map source state | No | `open-extra.v1` refuses a `sourceLevel` "with no map opened through it in this game". |
| Lifecycle (`MAPS`, refusal keeps the item) | No | The one-map gate and "a refused map item is kept" are in Cartographer's open path only. |
| Returns, map sync (TCP/IP) | No | The return portal and map sync carry only Cartographer-opened slot maps. |

## Decision

Keep the generated route for `m21` and every other map. Defer the installed trial until a Cartographer build with the
seam below exists (#593, `pd2-original-presets-test`). PD2R then needs its own follow-up: `map_events.cpp` must treat the
fixed level as a map level, and the selector stat and recipe belong to PD2R.

When the player gets which route, under the proposed seam:

- **Generated:** the item carries no layout selector (every item today), the selector value is 0, or the mod has no
  route row for it.
- **Refused, item kept:** the selector names a layout and the layout is unusable: its level is not a mod-owned
  DrlgType 2 `levels.txt` row with a `lvlprest.txt` row and its DS1 in the mod, it is a slot, arena or vanilla level,
  its row was skipped at load, or the usual gates refuse (one map per game, MinCharLevel). Same path as a skipped
  `maps.txt` row (#393): message, nothing consumed. A build failure after the portal opens cannot be refused this way;
  `cartographer check` must catch it at load instead.

## Draft comment for synpoox/d2r-tools#593 (not posted)

> **Gap (from synpoox/pd2-resurrected#2326).** No public Cartographer operation can open a map item into a fixed,
> mod-owned DrlgType 2 level. `Tileset Preset` is refused (`tables.cpp:274`, #154), the slot comes from `Tileset` only
> (`MapSlotName`), arenas are stock-piece DrlgType 3 levels with no item, stats or events, and `open-extra.v1` picks a
> random slot. A consumer that opens its own portal loses the item, stat, event, lifecycle, sync and return contract.
>
> **Repro.** PD2R `maps.txt` row `Ruined Cistern ... m21`; target PD2 level 174 (`Expansion/Map/RuinedCistern.ds1`,
> sha256 `52744c09...`). Set `Tileset Preset`: refused at load. Nothing else names a level.
>
> **Smallest seam.** One new behaviour key, `fixed_layout`, read through the existing `statroutes.txt`
> (`Target Behaviour`, `Apply fixed_layout`, `Param` = the mod's `levels.txt` Id). A map item whose routed value is
> non-zero opens that level instead of its slot. Everything the open does today keys by that level: stats and routes,
> Density and AreaLevel writes, Boss (placed at a named spot from `arenaspots.txt`-style rows, or the farthest room),
> map-drop behaviours, the `MAPS` gate, map panel and names, map sync, the return portal, and `open-extra.v1` sources.
> The maze and outdoor build hooks do not run on it; the game builds the preset. Load-time check: the level is the
> mod's own DrlgType 2 row with a `lvlprest.txt` row whose DS1 exists, and is not a slot, arena or vanilla level; else
> the route row is skipped and an item that selects it is refused and kept. No selector, value 0, or no route row: the
> generated route, unchanged. Older Cartographer already logs an unknown behaviour key once and ignores it, so the
> selector is inert until the seam ships.
>
> **Tests.** Route parsing and the load-time refusals; a selected unusable layout refuses before consumption; an item
> without the selector opens its slot unchanged.
>
> **Trial (PD2R, after the seam).** One `m21` carrying the selector opens level 174 in Slot5; a plain `m21` still opens
> the generated MazeSewer 165. PD2 content and policy (the selector stat, its recipe, the level rows) stay in PD2R.

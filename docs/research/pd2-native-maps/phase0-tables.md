# Native maps phase 0B: PD2 map tables against PD2R tables (#2355)

Part of #2353. Research only, 2026-11-29: no table, code or game change. Lane C restores what this note marks `restore`.

**Sources.** PD2 `s14-alliance` raw tables (`pd2-data/s14-alliance/data/global/excel`, the hashes in
`../pd2-original-maps-25d/phase0-dclone.md`). PD2R `files/data/global/excel` and the `merge/ids-*.tsv` lists at
`pd2-original-maps-25d-test` `20b0f27b`. Pre-migration state from `d50c5ecd^` (#1058). The map docs this note builds on:
`docs/research/maps/pd2-map-system.md` (PD2's tables), `docs/pd2/map-system-dll.md` (the DLL), `docs/features/map-system.md`
and `docs/cartographer/contracts.md` (PD2R today), and `../pd2-original-maps-25d/phase5b-catalogue.md` and `phase5c-unique.md` (DS1s).
Rows were compared by key (code, `Stat`, `Name`, `Id`, `Treasure Class`). Affix and unique rows were paired by name in file
order, because PD2R keeps PD2's rows at the ids its `merge/ids-*.tsv` lists give. The local scratch scripts (`l2355_*`) are
not committed.

**Causes** used below: **Carto** (a Cartographer requirement or the #964/#1231 cut done for it), **Fix** (a later PD2R fix
worth keeping), **D2R** (a D2R engine limit), **Owner** (an owner decision that this restoration would reverse).
**Decisions:** `restore` (bring PD2's row or value back), `keep` (PD2R's row stays), `drop` (remove or neutralise it once
nothing needs it; "at removal" means when Cartographer is unloaded for good).

## Summary

| Table | PD2 map rows | Restore | Keep | Drop |
|---|---|---|---|---|
| levels | 74 (ids 137-210) | 53 map levels (29 regular, 6 T4, 17 unique, event 207 Tomb) | 170 (= PD2 137), 171 (becomes Ruined Cistern) | 13 PD2 rows stay out; 32 Cartographer levels 138-169 at removal |
| lvlprest | 74 (Def 1091-1165) | 53 | 1095, 1096 | 2 Cartographer Siege border rows at removal |
| lvltypes | 15 PD2-only types (36-50) | 12 (D2R limit blocks them) | 0-35 | 3 (41 unused, guild 46 and 50) |
| lvlwarp | 6 cut (PD2 Ids 85-89) | 6 (list rows 90-95, Ids 85-89) | all others | none |
| lvlmaze | 0 | none | none | 18 Cartographer rows at removal |
| misc | 48 map items, 11 ingredients | 40 map items | 25 `m01`-`m25` codes (each paired to a PD2 map, section 2), ingredients, keys, ears | 5 (`t41`, `t99`, `t69`, `t61`, `t62`) |
| itemtypes | 14 map types | 3 `Equiv1` links (`t3m -> t2m -> t1m`) | `Magic` 0 (no natural magic maps), `cmap` (id 245) and all ids | none |
| itemstatcost | 110 map stats | none (all present) | 110, plus 564-653 | none (ids are saved) |
| properties | 112 on map stats | 100 | 12, plus `map-force-event-l` | 94 Cartographer properties at removal |
| magicprefix / magicsuffix | 118 / 124 | 118 / 124 (mod codes), 36 / 32 `t4m` itypes, 23 / 0 params | ids, the `LargeMap` name | 3 / 2 `cmap`-only rows neutralised |
| rareprefix / raresuffix | 18 / 10 | none (same) | all | 1 / 1 `cmap`-only rows neutralised |
| uniqueitems | 8 | 8 (in place) | ids | none |
| cubemain | 191 (174 enabled) | 174 enabled + 17 disabled | the corruption rows not on maps | 93 Cartographer-shaped map rows |
| treasureclassex | 66 | 3 tier pools to `t` codes, 4 odds-only classes | 59 | 8 PD2R-only classes at removal |
| monstats / superuniques / monlvl | 348 used by map levels / 68 / 111 | none (all present, same TCs) | all PD2 rows | 22 `*map2` rows and 21 `cartoboss:` rows at removal |
| objects / objgroup | 3 / 8 cut | 3 / 8 | others | none |
| Cartographer files (`d2rloader/cartographer/`) | none | none | until removal | all 7 at removal |
| strings | | 113 level-name and warp keys, `t41`'s name is not needed | item names, stat strings, event strings | none |

## 1. Per table

### levels

- **PD2:** 74 rows, ids 137-210. Map items open the level in misc `len` (`map-system-dll.md` section 1). Area level is
  `MonLvl3Ex` (T1 87, T2 88, T3 89, T4 92). `Layer` 98 on every map row (shared, one map per game).
- **PD2R:** ids 0-171. 0-137 are D2R's (137 is D2R's Colossal Summit, which PD2's 137 collides with). 138-144 and
  152-169 are Cartographer slots, 145-151 Cartographer arenas (Dclone, Rathma 1-3, Lucion, Temple, Bitter Depths), 170
  `PD2R25D UberDiabloLvl` (PD2 137) and 171 `PD2R25D RuinedCistern` (PD2 174, the #2326 `fixed_layout` trial).
  #1231 deleted PD2's 64 cut level rows; `merge/ids-levels.tsv` keeps their names with id `-`. Pre-migration they sat at
  138-201 (`d50c5ecd^`).

| PD2 rows | Cause | Decision |
|---|---|---|
| 29 regular map levels (list in section 2) | Carto (#1231) | restore |
| 6 T4 levels (164, 165, 171, 172, 186, 187) | Carto | restore |
| 17 unique-map levels (176-184, 192, 194-200) | Carto | restore |
| 207 Tomb Event Map (the Void/Tomb event's Bitter Depths; Cartographer arena 151 stands in) | Carto | restore |
| 174 Ruined Cistern Map | PD2R 171 already holds PD2's layout, light and monster columns | restore into 171 (rename it) |
| 137 UberDiabloLvl | already PD2R 170 | keep |
| 161-163, 168, 185, 188, 189 (uber areas) | Carto (arenas 145-151) | stay on Cartographer arenas until the Phase 3 uber lane (owner decision 7) |
| 152-153 Monastery (`t41`, `spawnable` 0 in PD2) | PD2 disabled it | drop |
| 138 Mesa (`t99`, no spell), 140 Palace (no item names it) | not used by any map item | drop (reopen if the event research names them) |
| 173 Butcher Event Map | cut by decision (#152, PD2 disabled) | drop |
| 157, 159, 166 PvP; 202-206 guild halls | cut by decision (#151) | drop |

- 16 of the 53 levels use a PD2-only `LevelType` (36-49): **D2R** limit, see lvltypes.
- `Teleport` 3 on 164, 171, 194 (and 152): PD2R reads 3 as 1 today (`docs/deviations.md`); restore with the Teleport 3 check.
- Every column but `Id` and the level-type and preset links is PD2's own. Cartographer's slot rows need none of them.

### lvlprest

- **PD2:** one row per level, Def 1091-1165, `File1` `Expansion/Map/<stem>.ds1` (DS1 list in section 2).
- **PD2R:** Def 0-1096. 1091 is D2R's Colossal Summit, 1092 `Unused`, 1093-1094 Cartographer Siege borders (#1426),
  1095 UberDiabloLvl (`pd2r25d/...`), 1096 Ruined Cistern (DS1 not shipped).
- **Collision:** all of PD2's 1091-1096. Restore the 53 rows (1096 reused for Ruined Cistern, 52 appended), with PD2's
  `Files`, sizes and flags, `File1` on the 2.5D path (34-character path cap, closeout). Drop 1093-1094 at removal.
- **Plain-install rule** (closeout): a committed row may name a DS1 that is not shipped only while nothing opens that level
  without the file. The runtime's open check must refuse a map whose DS1 is missing.

### lvltypes

- **PD2R:** D2R's types 0-35, unchanged. **PD2:** 15 more (36-50). Map levels use 12 of them: 36 (Westmarch 169), 37 (Ashen
  Plains 175), 38 (Hellcaves 181, 182; also Lucion 188), 39 (Daken-Shar 186, 187), 40 (Demon Road 191), 42 (Halls of
  Torture 193), 43 (Djinn's Domain 197-199), 44 (Na-Krul 200), 45 (Kyovashad 201), 47-49 (208-210). 41 is named by no
  level; 46 and 50 are the guild halls.
- **D2R:** D2R has no automap block past type 35 and its act tile loader walks only 0-35 (#2337, `phase5b-catalogue.md`).
  It also opens every DT1 a type names at start-up, so a row naming an unshipped `pd2assets` DT1 crashes a plain install.
- **Decision:** restore the 12 only after a fix for the limit (a stock type that names the extra DT1s, or engine work). Drop 41, 46, 50.

### lvlwarp

PD2's 6 map warps were cut by #1231: Barricade Down Wall Block (x2), UrehCityToNemyrMonastery, NemyrMonasteryToUrehCity,
DjinnsDomainLeftDoorBig, DjinnsDomainPalaceLeftDoor. PD2R's `lvlwarp.txt` `Id` column ends at 84; its
`merge/ids-lvlwarp.tsv` rows end at 89 (rows, not Ids). **Restore** them as list rows 90-95 with PD2's Ids 85-89: the
Barricade Down Wall Block pair shares Id 85 (`Direction` l and r), then 86-89. The levels' `Warp*` columns hold 85-89.

### lvlmaze

PD2 has no maze row for any level past 136: every map level is a preset. PD2R's 18 rows (138-141, 152, 153, 158-169)
are Cartographer slots. **Drop at removal.**

### automap

The branch carries 3,294 automap rows for the 2.5D levels (#2337); main has none. PD2's own `AutoMap.txt` rows were never
taken (`docs/deviations.md`, "PD2's AutoMap.txt rows"). **Keep**; per-type rows belong to the 2.5D rollout, not to Lane C.

### misc

| Rows | PD2 | PD2R | Cause | Decision |
|---|---|---|---|---|
| 29 regular `t11`-`t3b`, 3 T4 `t42`-`t44`, 8 unique `t51`-`t58` | `pSpell` 12, `len` = PD2 level, types `t1m`-`t5m`, stack 50 (uniques 0), `spawnable` 0 on `t51`-`t55` | absent (#964) | Carto | **restore**: `pSpell` 16, `len` = the new PD2R level id, PD2's types, names, stack and spawn values |
| `t41` Cathedral of Light, `t99` Mesa Map, `t69` Test Map | disabled or test rows | absent | PD2 disabled | drop |
| `t61`, `t62` PvP | | absent | #151 | drop |
| `m01`-`m25` | none | Cartographer maps, `pSpell` 16, types `t1m`-`t3m` | Carto | **keep** while saves hold them (section 4) |
| `ubtm`, `dcma`, `rtma`, `luca`, `uba` and key parts | `pSpell` 12, `len` PD2 uber level | `dcma`/`rtma`/`luca` `pSpell` 19, `len` 145/146/149 | Carto arenas | keep (uber lane) |
| ingredients `imma` `imra` `rera` `upma` `scou` `upmp` `fort` `scrb` `wss` `iwss` `std`, ears `iv*` | | same codes | | keep |

`invfile`: PD2's 40 map icons (`invmpgr`, `arcanemap`, ...) were removed in #1587 (`24cf8e0e`), and
`tools/tests/test_no_pd2_map_art.py` refuses them. `files/data/hd/items/items.json` has no `t` map codes. Owner decision 5:
the `t` codes use the `cartoicon` set, so the #1587 rule and test stay.

### itemtypes

All 14 PD2 map types keep their rows and ids. PD2 chains `t3m -> t2m -> t1m -> map`; PD2R points `t1m`, `t2m` and `t3m`
at `cmap` (`Equiv1`) with `Magic` 0 (#1304, #1415). **Owner decisions 3 and 4:** restore PD2's chain (a `t1m,t2m` affix then
also matches T3) and keep `Magic` 0 (no natural magic maps). `cmap` (245) **keeps** its row and id for saves.

### itemstatcost

All 110 PD2 map stats (`map_*`, `heroic`, `treacherous`, `uber_difficulty`, `corrupted`, `corruptor`) are in PD2R under
remapped ids (for example `uber_difficulty` 185 -> 370, `corruptor` 361 -> 414, `heroic` 458 -> 511), with PD2's save and send
columns. One differs: `map_force_event` (553) has `Save Param Bits` and `Send Param Bits` 6, the event-link layer marker
(Carto; **keep**, saves carry it). PD2R adds 564-653: 89 `cartographer_*` stats and `item_quantity` (652). **Keep every row
and id** (section 4). Nothing new is needed for PD2 parity; 653 `cartographer_map_fixed_layout` becomes obsolete once
the native runtime opens fixed levels.

### properties

- PD2 has 112 properties on map stats. 12 are in PD2R (`corrupt`, `corruptnum`, `heroed`, `uber-difficulty`,
  `treacherous`, the seven `*-ear-drops`): **keep**.
- 100 were deleted by the cut (`map-glob-density`, `map-play-addxp`, `map-mon-*`, ...): **restore**, PD2's func and stat,
  under PD2R's stat ids.
- PD2R-only: 94 properties on `cartographer_*` stats (`map-level`, `mon-life`, ..., `mon-splash2`, `map-fixed-layout`):
  **drop at removal**, after the affix and recipe rows stop naming them. `map-force-event-l` (func 24, #953): **keep**.

### magicprefix, magicsuffix, rareprefix, raresuffix

- All 118 PD2 map prefixes and 124 map suffixes are still at their PD2R ids (prefixes from 723, suffixes from 787), in
  PD2's tier bands, with PD2's frequency, levels and groups. #1305 and #1335 recoded their mods to Cartographer
  properties, one-to-one: `map-glob-density -> map-density`, `map-play-mag-gold% -> mag%`, `map-play-addxp -> addxp`,
  `map-mon-hp% -> mon-life`, `map-glob-monsterrarity -> map-uniques`, `map-mon-extra-<el> -> mon-mastery-<el>`,
  `map-play-res-all -> res-all`, `map-glob-add-mon-<kind> -> map-extra-<kind>`, and 46 more pairs. **Restore** PD2's codes on
  all 118 + 124 rows (Carto).
- `t4m` was dropped from `itype2` on 36 prefixes and 32 suffixes (the third band). **Restore** with the dungeons.
- 23 prefix mod fields differ in value: the nine monster-group prefixes carry PD2's monstats row as the value (Stygian 690,
  ...; PD2R has 1 and routes the group by stat), Splashing carries skill 358 and its level, the phys-as-cold/poison rows
  their length param. **Restore** (Carto). Monstats row numbers must be re-read from PD2R's `monstats.txt` (the runtime reads
  a PD2R row number).
- Names: PD2's two `Large` prefixes are `LargeMap` in PD2R (#1384, so legacy graphics show the name). **Keep** (Fix).
- `cmap`-only rows: Teeming, Savage, Hastened (1048-1050), of the Swarm, of Embers (1082, 1083), rare Labyrinth and Warren.
  **Neutralise at removal** (`spawnable` 0), never delete: a rare map's save names these ids.
- PD2's 18 rare prefixes and 10 rare suffixes that list `map`: identical. **Keep.**

### uniqueitems

PD2's 8 unique maps (`t51`-`t58`; runtime rows 469, 470, 473, 489, 490, 509, 515, 519 per `ms4-area-map-stats.md`)
are neutralised: code `jew`, `spawnable` 0, no props (Carto). Imperial Palace's row has `invfile cartoicon_red_44`.
**Restore** in place: PD2's code, level, rarity and nine props each. The row ids do not move.

### cubemain

| | Rows |
|---|---|
| PD2 rows naming a map item or map type | 191, 174 enabled: op 18 45, op 16 67, op 30 25, none 37 |
| PD2R rows naming one | 93, all enabled, rows 2276-2368: tier orbs (24), 3-to-1 and upgrades (8), heroic (3 + op 30), corruption (3 rolls + 33 outcomes + op 30), fortify (3), Catalyst (2), ears (14), the #2326 `fixed_layout` row (`m21` + `r01`) |

Differences, all **Carto** unless stated:

- PD2's shapes use the "exc" types `t1me`-`t5me`; PD2R uses `t1m`-`t3m` and `cmap`.
- PD2 has 19 corruption outcomes per tier (10 stat outcomes and the 8 unique-map bands, 2971-3000 -> `t51`-`t58`, plus
  the T4 set of 10); PD2R has 11 per tier and no unique-map band, no T4.
- PD2-only groups: dungeons (3 dungeons -> rare dungeon, T3 + Horadrim Scarab -> rare dungeon, 4 rows), fortify on T5,
  7 upgrade rows per tier pair (PD2R 1), Catalyst per tier (PD2R one `cmap` row), the three BLOCK op-30 rows.
- PD2's outputs carry PD2 properties (`map-play-addxp`, `map-glob-skirmish-mode`, ...); PD2R's carry Cartographer ones and
  native stats (`mag%`, `gold%`, `res-all-max`).
- Op 16 and 18 `param` is a stat id: PD2's (361, 458, 276, 185) must become PD2R's (414, 511, 402, 370), as `merge` did.
- #1400 (Orb of Fortification on a stack of normal maps) is a **Fix**: carry its rule into the restored fortify rows.

**Decision:** restore PD2's 191 rows (enabled as PD2 has them) in PD2's order, as one block where PD2R's 93 rows stand now;
drop the 93. Recipe search takes the first match, so the op-30 refusals must stay directly before their real rows. The
non-map corruption and orb rows (op 16 `wss` 917, op 18 `wss` 22, the orb imbues 56) are identical in both: keep.

### treasureclassex

- 66 PD2 map classes. 59 are the same (7 differ only in quoting). **Keep.**
- `Map Tier 1`-`3` list the `m` codes (#1307); PD2 lists its own 10/10/9. **Restore** the `t` codes (Carto).
- Four odds-only classes were deleted because nothing named them: `Unique Map Monsters`, `Unique Map MapBoss` (TC 1020 and
  1021, which the DLL's unique-map drop rolls), `Map Miniboss t3`, `Corrupted Zone T1 Maps`. **Restore.**
- PD2R-only: `Cartographer Maps` A-D (Horazon's tierless pool, row 121) and `Map Boss T1`-`T3 Blood` plus `Map Blood Drop`
  (#1423, Cartographer bosses). **Drop at removal**, once Horazon drops from `Map Tier` and the bosses are PD2's.
- `merge/item-tables.txt` and `merge/z-maps-cut.txt` (`tools/pd2_cutmaps.py`) hold the cut; retire both in the same PR
  that makes maps drop, so no build drops a map that cannot open (`map-system.md`).

### monstats, superuniques, monlvl, density

- The 53 PD2 map levels name 348 monsters (`mon`, `nmon`, `umon`). All are in PD2R with the same TCs and fields.
- One name is a PD2 typo D2R cannot take: level 163's `voidknightCorridor` is monstats `voidKnightCorridor` (D2R JSON and
  ids are case-sensitive). Write the monstats case when the uber lane restores 163.
- PD2R-only: 22 `*map2` rows (#1322, Cartographer's `maps.txt` monster lists) and 18 others (D2R rows, keep). **Drop the 22
  at removal** (appended, ids not saved).
- PD2's map bosses (`SiegeBoss`, `ZharTheMad`, ...) are all present. PD2 spawns them by its preset swap (section 2), which is
  runtime, not data.
- superuniques: PD2's 68 rows unchanged. 21 `cartoboss:*` rows (Cartographer `bosses.txt`). **Drop at removal.**
- monlvl: 111 rows each, unchanged. There is no density table: density is the level's `MonDen` (restored with levels)
  and `map_glob_density` (runtime).

### objects, objgroup, monpreset

Cut with the levels: objects 616-618 `blocker_teleport_xy`/`_x`/`_y` (#1249; the Teleport 3 barriers) and objgroups
`evilurns`, `pandemoniummap` (#1249), `djinns_domain_chests`, `djinns_domain_dead_guards`, `Poisoned Well clickables`,
`Descent bodies 1-3` (#1233). **Restore** with their levels. monpreset keeps every PD2 row (`merge/ids-monpreset.tsv`, none
cut). The DS1s also hold PD2 objects and presets past D2R's tables (`docs/research/maps/pd2-only-levels.md`); that is the
2.5D build's job.

### Cartographer data files

`d2rloader/cartographer/` `maps.txt` (25), `bosses.txt` (21), `slots.txt` (25), `statroutes.txt` (18), `arenas.txt` (7),
`arenaspots.txt` (31), `cartographer.txt`. None is PD2 data. **Drop at removal**, after the uber arenas (145-151) have a native
replacement.

### Strings and HD JSON

- Item names for every `t` code are in `item-names.json` (only `t41` lacks one: dropped). The 103 map-stat strings,
  `MapTier`/`DungeonTier` and the `MapEventNotify*` keys are present.
- 113 level strings of the PD2 map levels are missing from `levels.json` (`LevelName`, `LevelWarp`, `LevelEntry`; 34 of
  them `To ...` warp names, a few are literal PD2 values such as `A4L1`). **Restore** those PD2's string tables define.
- `items.json` needs one entry per restored `t` code, keyed by the misc code as written (lower-case).

## 2. Original map catalogue

Tier is the misc type. Boss is the monster PD2's preset swap puts on the level's placeholder (`0x1038b990`, ported in #614,
`d50c5ecd^:plugin/core-maps/map_bosses.cpp`); "DS1 preset" means no swap (the boss, if any, is in the DS1). Type is the
level's `LevelType` (PD2-only if 36+). 2.5D: 5B = `phase5b-catalogue.md`, 5C = `phase5c-unique.md`, "none" = not
catalogued yet (#2329 remainder). PD2R today = the Cartographer map that shares the name.

| Code | Name | Tier | PD2 level (type) | DS1 (files) | Boss | 2.5D | PD2R today |
|---|---|---|---|---|---|---|---|
| t11 | Ruins of Viz-Jun | T1 | 143 Kurast (22) | KurastOpenWide (3) | unravelerboss | none | m13 (T2) |
| t14 | Sanatorium | T1 | 167 Library (10) | Library (3) | doomknight3LibraryBoss | none | m20 |
| t18 | Poisoned Well | T1 | 208 (47) | poisonedwell (3) | DarkTempleBoss (see note) | excluded (type) | |
| t21 | Phlegethon | T1 | 145 Lava (28) | Lava1 (3) | megademonboss | 5B validated 1x | m06 |
| t22 | Torajan Jungle | T1 | 148 Jungle (21) | Jungle1 (3) | torajanBoss | none | m04 |
| t24 | Tomb of Zoltun Kulle | T1 | 151 Tomb (17) | Tomb1 (4) | TombBoss | none | m23 |
| t26 | Shadows of Westmarch | T1 | 169 Westmarch (36) | ShadowsOfWestmarchV1 (3) | westmarchMapBoss | excluded (type) | |
| t33 | Lost Temple | T1 | 158 Spider (24) | Spider_Dungeon1 (3) | spiderboss | none | m24 |
| t34 | Ancestral Trial | T1 | 146 Ice (33) | frozenriver1 (3) | IceBoss | none | m03 (T2) |
| t36 | Fall of Caldeum | T1 | 155 Caldeum (12) | Caldeum (3) | act2hireTraitorBoss | none | |
| t12 | Horazon's Memory | T2 | 142 Arcane (19) | ArcaneMap (2) | ArcaneBoss | 5B validated 1x, 4x | m08 |
| t16 | Ruined Cistern | T2 | 174 (13) | RuinedCistern (3) | lernaeanhydra2 | 5B built; #2351 PASS in game (needs 2 PD2 DT1) | m21 |
| t17 | Halls of Torture | T2 | 193 (42) | TortureHalls (3) | TortureHallsBoss | excluded (type) | m25 (T3) |
| t25 | Sewers of Harrogath | T2 | 141 Sewers (25) | SewerMap1 (3) | SewerBoss | none | m17 (T3) |
| t29 | Fortress of Aranoch | T2 | 209 Dark Temple (48) | Darktemple (3) | succubus4Ureh (see note) | excluded (type) | |
| t2a | Descent from Mount Arreat | T2 | 210 Descent (49) | Descend (4) | TombEventBoss (see note) | excluded (type) | |
| t32 | Throne of Insanity | T2 | 150 Throne (34) | throne1 (3) | ThroneBoss | none | |
| t37 | Pandemonium Citadel | T2 | 156 (27) | Pandemonium (3) | archerBoss | none | |
| t38 | Canyon of Sescheron | T2 | 160 Frozen Forest (31) | FrozenForestV1 (3) | CanyonBoss | none | m05 (T1) |
| t3a | Ashen Plains | T2 | 175 (37) | AshenPlains1 (3) | AshenBoss | excluded (type) | m10 |
| t13 | Bastion Keep | T3 | 149 Fortress (30) | Fortress1 (3) | BastionBoss | none | m18 |
| t15 | Royal Crypts | T3 | 170 Crypts (3) | RoyalCrypts (3) | leoricMapBoss | 5B deferred (13 DT1 outside stock row 3) | m22 |
| t23 | Arreat Battlefield | T3 | 139 Siege (30) | Siege1 (2) | SiegeBoss | 5B validated 1x | m09 |
| t27 | Demon Road | T3 | 191 (40) | DemonRoad1 (4) | DS1 preset | excluded (type) | |
| t28 | Skovos Stronghold | T3 | 190 (2) | SkovosStrongholdV1 (2) | DS1 preset | none | |
| t31 | River of Blood | T3 | 144 (22) | RiverOfBlood (4) | baalminionboss, griswoldmap | 5B validated 1x, 4x | m07 |
| t35 | Blood Moon | T3 | 154 Graveyard (2) | TristMap (3) | CowBoss | none | m12 (T1) |
| t39 | Kehjistan Marketplace | T3 | 147 Desert (13) | market2 (1) | MarketBoss | none | m11 (Wasteland) |
| t3b | Kyovashad | T3 | 201 (45) | Kyovoshad1 (2) | KyovoshadBoss | excluded (type) | |
| t42 | Plains of Torment | T4 | 164 Realm of Terror (27), 165 Hole of Terror (27) | RealmOfTorment1 (3), HoleOfTerror | fingermageboss (165); dungeon boss and barriers (value 9) | 5C | |
| t43 | Sanctuary of Sin | T4 | 171 (28), 172 Black Abyss (28) | SanctuaryOfSin (3), BlackAbyss | siegebeastMapBoss (172) | 5C; 172 PASS in game | |
| t44 | Steppes of Daken-Shar | T4 | 186 Kanemith Outside (39), 187 Kanemith Dungeon (39) | dakenshar, tombsofkanemith | KanemithBoss (187) | 5C (PD2-only type) | |
| t51 | Zhar's Sanctum | T5 | 176 Library hub (15), 177 Rivers (34), 178 Ice (33), 179 Kurast (22) | ZharLibrary, ZharRivers, ZharIce, ZharKurast | ZharTheMad; ZharMiniBossBaboon, Cantor, BigHead | 5C | |
| t52 | Warlord of Blood | T5 | 181 Hellcaves (38), 182 Hellcave Fortress (38) | hellcaves, hellcavefortress | WarlordMiniBossShaman; WarlordOfBlood, demonpillar, WarlordMiniBossDefiler | 5C (PD2-only type) | |
| t53 | Fallen Gardens | T5 | 183 (34), 184 Diamond Gate (27) | FallenGardens, diamondgates | Rakanoth; Iskatu | 5C | |
| t54 | Imperial Palace | T5 | 192 (15), 194 Imperial Boss (17) | Imperial_palace, ImperialPalaceBossRoom | ImperialPalaceMiniBoss (Kamyr); ImperialPalaceBoss | 5C; 194 crashes (#2350) | m19 (T3, regular) |
| t55 | Outer Void | T5 | 180 (27) | VoidEventMap | random bosses of three sets | 5C | |
| t56 | City of Ureh | T5 | 195 (22), 196 Nemyr Monastery (22) | UrehCity, nemyrMonastery | UrehHydra, UrehRanger, CityofUrehMiniBoss; CityofUrehBoss | 5C | |
| t57 | Djinn's Domain | T5 | 197 (43), 198 Red (43), 199 Boss (43) | DjinnsDomain, DjinnsDomainRed, DjinnsDomainBoss | DjinnLightBoss; DjinnDarkBoss; DjinnLightBoss | 5C; 199 PASS in game | |
| t58 | Na-Krul's Abyss | T5 | 200 (44) | NaKrulAbyss1 (2) | NaKrulBoss | 5C (PD2-only type) | |

**Size:** 40 maps (29 regular: 10/10/9; 3 T4; 8 unique) on 52 levels, plus event level 207 (BitterDepths). Not in the
catalogue: `t41` Cathedral of Light (152-153, PD2 disabled), `t99`, `t69`, PvP. 2.5D: 5 regular DS1s validated or built,
1 deferred, 15 not catalogued, 8 excluded for their PD2-only type; all 23 T4/unique levels inventoried in 5C, 3 of them run.

Note: the ported boss names for 207-210 (Tomb Event `vilechild1Riverofblood`, Poisoned Well `DarkTempleBoss`, Dark Temple
`succubus4Ureh`, Descent `TombEventBoss`) look shifted by one level (PD2R's own `PoisonedWellBoss` exists). Check them
against `0x1038b990` in Ghidra before Lane C or the runtime uses them.

### Legacy `m01`-`m25` pairing (proposed)

Owner decision 1: every `m` map opens an original PD2 map natively (`pSpell` 16, `len` = the paired level's PD2R id), at
the PD2 tier (decision 2), so its misc `type` follows the pair. The code stays (saves). An `m` map with no PD2 namesake
is **reworked**: renamed to the PD2 map it is given. Reworks take the unpaired PD2 regular maps, stock-type ones first.
Pairs on a PD2-only level type wait for C3.

| `m` code | PD2R name (type) | PD2 map | PD2 tier | Change |
|---|---|---|---|---|
| m01 | Tunneling Depths (t1m) | t36 Fall of Caldeum | T1 | **rework** |
| m02 | Cathedral of Light (t2m) | t32 Throne of Insanity | T2 | **rework** (PD2 disabled `t41`) |
| m03 | Ancestral Trial (t2m) | t34 | T1 | tier |
| m04 | Torajan Jungle (t1m) | t22 | T1 | |
| m05 | Canyon of Sescheron (t1m) | t38 | T2 | tier |
| m06 | Phlegethon (t1m) | t21 | T1 | |
| m07 | River of Blood (t3m) | t31 | T3 | |
| m08 | Horazon's Memory (t2m) | t12 | T2 | |
| m09 | Arreat Battlefield (t3m) | t23 | T3 | |
| m10 | Ashen Plains (t2m) | t3a | T2 | waits C3 (type 37) |
| m11 | Kehjistan Marketplace (t3m) | t39 | T3 | |
| m12 | Blood Moon (t1m) | t35 | T3 | tier |
| m13 | Ruins of Viz'jun (t2m) | t11 | T1 | tier |
| m14 | Leoric's Passage (t3m) | t28 Skovos Stronghold | T3 | **rework** |
| m15 | Cursed Hold (t2m) | t37 Pandemonium Citadel | T2 | **rework** |
| m16 | Khazra Den (t2m) | t26 Shadows of Westmarch | T1 | **rework**, tier; waits C3 (type 36) |
| m17 | Sewers of Harrogath (t3m) | t25 | T2 | tier |
| m18 | Bastion Keep (t3m) | t13 | T3 | |
| m19 | Imperial Palace (t3m) | t3b Kyovashad | T3 | **rework**; waits C3 (type 45). The namesake is unique map t54, not a regular map |
| m20 | Sanatorium (t1m) | t14 | T1 | |
| m21 | Ruined Cistern (t2m) | t16 | T2 | (already opens 171 by `fixed_layout`) |
| m22 | Royal Crypts (t3m) | t15 | T3 | |
| m23 | Tomb of Zoltun Kulle (t1m) | t24 | T1 | |
| m24 | Lost Temple (t1m) | t33 | T1 | |
| m25 | Halls of Torture (t3m) | t17 | T2 | tier; waits C3 (type 42) |

Unpaired after this: t18, t27, t29, t2a (all on PD2-only types). A legacy `m` map's rolled `cartographer_*` stats stay
readable; how the native runtime treats them is #2354's.

## 3. ID collisions and allocation

The plan as of #2355. What shipped and the current rules: [map-system.md, Level ids](../../features/map-system.md#level-ids).

`levels` and `lvlprest` ids must equal their row index; `lvlwarp` ids run on. Ids lists are append-only (ADR 0003), one
PR at a time (`docs/cartographer/contracts.md`).

| Table | PD2 ids | Taken in PD2R | Proposal |
|---|---|---|---|
| levels | 137-210 | 0-171 (137 D2R; 138-169 Cartographer; 170, 171 2.5D; 172-173 were overlay-only rows, never committed) | Ruined Cistern (PD2 174) **reuses 171**. The other 52 map and event levels append at **172-223** in PD2 id order: 139, 141-151, 154-156, 158, 160, 164, 165, 167, 169-172, 175-184, 186, 187, 190-201, 207-210 (172 = Siege Map ... 223 = Descent Map). The `-` lines in `merge/ids-levels.tsv` get these ids. Uber levels later at 224+, or in the Cartographer slots after removal. All stay under D2R's 255 |
| lvlprest | 1091-1165 | 0-1096 | 1096 = Ruined Cistern; the 52 others at **1097-1148**, same order |
| lvlwarp | Ids 85-89 (6 rows; 85 twice) | Ids 0-84; `ids-lvlwarp.tsv` rows 0-89 | list rows **90-95**, **Ids 85-89** as in PD2 (`Warp*` = 85-89) |
| lvltypes | 36-50 | 0-35 | 36-47 for the 12 used types, in PD2 order, only once the D2R limit is solved |
| objects, objgroup | 616-618; 8 groups | per `merge/ids-objects.tsv`, `ids-objgroup.tsv` | append after the current maximum |
| misc | codes | `m01`-`m25`, keys | no code collides: PD2's `t` codes are free |
| magic/rare affixes, uniques, stats, itemtypes | | PD2 rows already at PD2R ids | no new id; restore in place |
| properties | codes | 94 Cartographer codes | no PD2 code collides with a Cartographer one |

- **Agreed with #2354 (PR #2357):** committed levels end at 171. This allocation (171 Ruined Cistern, 172-223 in PD2
  order, ubers 224+, lvlprest 1097-1148, lvlwarp list rows 90-95 with Ids 85-89) is the one both lanes use.
- Every level-id reference moves with the allocation: misc `len`, `Vis*`/`Warp*` columns, lvlprest `LevelId`,
  `plugin/placements/`, statroutes `fixed_layout` (171 stays), and the 2.5D stage rows. The #2329/#2330 overlay rows used
  171-175 as scratch ids; those notes are superseded by this table.
- D2R JSON is case-sensitive: `monsters.json` keys by exact monstats `Id`, `items.json` by the misc code. PD2's
  `voidknightCorridor` is the one case mismatch in the map levels.

## 4. Save compatibility

The epic requires that saves made with Cartographer maps keep loading. A D2R save stores the item code, the stat ids with
their bit widths, and the quality's row ids (magic affixes, rare names, unique row). So:

- **Item codes:** `m01`-`m25`, the orbs, `wss`, `std`, `iwss`, `fort`, `upmp`, `scrb`, the ears and
  every uber key keep their misc rows. A code that leaves misc makes the item unreadable.
- **Stat ids and widths:** 553 `map_force_event` (its param bits 6), 564-653 (every `cartographer_*` and 652
  `item_quantity`), and the PD2 stats PD2R maps already carry (`corrupted`, `corruptor` 414, `heroic` 511, `treacherous`
  402, `uber_difficulty` 370) keep their rows, ids, `Save Bits`, `Save Add` and `Save Param Bits`. Native stats on maps
  (`item_magicbonus`, `item_goldbonus`, `item_addexperience`, `regen`, `res-all`, ...) are D2R's and do not move.
- **Row ids:** magic prefixes 723-1050 and suffixes 787-1083, the rare rows, unique rows 469-519: never deleted or
  renumbered. Restoring PD2's mod codes changes no saved stat (an item keeps the stats it rolled); only a legacy map's
  displayed affix name follows its row.
- **Levels:** no item stores a level id except `cartographer_map_fixed_layout`'s route to 171, which stays Ruined Cistern.
  `.ma0` automap files key by level id; appending levels is safe, and reusing a Cartographer slot id would only drop that
  slot's explored map.
- **PD2 map items** (`t11` ...) are new to PD2R saves (`docs/deviations.md`, "Saves holding PD2 map items": none exist).

## 5. Proposed Lane C issues

Contract with #2354 (confirmed): the native runtime reads PD2's own `map_*` stats under PD2R's stat ids, as the
pre-migration `core-maps` did, and opens a map from misc `pSpell` 16 and `len`.

| # | Title | Goal | Done when | Tables | Blocked by |
|---|---|---|---|---|---|
| C1 | Native maps: PD2 map levels at 171-223 | Restore the 37 map and event levels on stock level types, their lvlprest rows, lvlwarp Ids 85-89 (list rows 90-95), the 11 objects/objgroups and the level strings | `levels`, `lvlprest`, `lvlwarp` hold PD2's rows at the section 3 ids; the 16 PD2-only-type ids hold reserved rows nothing opens (ids equal the row index); ids lists filled; a plain install starts | levels, lvlprest, lvlwarp, objects, objgroup, `levels.json`, `merge/ids-*` | none (data only) |
| C2 | Native maps: PD2 map items and types | Restore `t11`-`t58` with spell 16 and `len` on C1's ids, PD2 tiers, the type chain and `cartoicon` art; pair `m01`-`m25` per section 2 (m10, m16, m19, m25 wait on C3) | the stock-type maps' misc rows and `items.json` entries; `m` maps open their pair and carry its tier; reworked `m` names; tests updated (`test_maps_cut`) | misc, itemtypes, items.json, item strings | C1; runtime opens spell 16 (#2354) |
| C3 | Native maps: PD2-only level types (engine) | Lift D2R's 0-35 level type limit so PD2's 12 map types and their 16 levels can ship | the 16 levels, their items and `m` pairs open on their PD2 type; a plain install starts; automap draws | lvltypes, automap, the 16 reserved levels, their misc rows | a later engine lane that lifts the 0-35 type limit (#2337, #2346) |
| C4 | Native maps: PD2 map affixes, properties and unique maps | Put PD2's 100 properties back and PD2's mods on the map affix and unique rows | properties restored; 242 affix rows and 8 uniques carry PD2's codes, `t4m` bands and params; Cartographer-only rows neutralised; `test_map_affixes` updated | properties, magicprefix, magicsuffix, rareprefix, raresuffix, uniqueitems | C2; #2354 stat contract |
| C5 | Native maps: PD2 map recipes | Replace the 93 Cartographer-shaped rows with PD2's 191 | PD2's rows in PD2's order with PD2R stat ids; the #1400 fortify rule kept; `test_map_recipes` updated | cubemain | C2, C4; op 30 in the runtime |
| C6 | Native maps: drop original PD2 maps | Switch drops to PD2's maps on the 2.5D branch now: tier pools on `t` codes, the 4 odds-only classes, retire the cut rule | `Map Tier 1-3` list PD2's maps that open natively; `z-maps-cut.txt`, its `pd2_cutmaps` rule and the no-drop lines retired; `test_map_drops` updated | treasureclassex, `merge/item-tables.txt`, `merge/z-maps-cut.txt` | C2; each dropped map opens natively (C3's maps join when C3 lands). Not Cartographer retirement |
| C7 | Native maps: retire Cartographer data | Remove what only Cartographer reads | `d2rloader/cartographer/*`, `cartoboss` superuniques, `*map2` monstats, Cartographer properties, lvlmaze rows and the `Cartographer Maps`/`Blood` classes gone; Cartographer tests retired | those tables | the epic's gate; the Phase 3 uber lane (uber levels leave the Cartographer arenas) |

Lane C issues own rows, not whole tables, and run in sequence where they share a table: levels C1 then C3, misc C2 then
C3, properties C4 then C7, treasureclassex C6 then C7. C1, C2 and C3 need no stat contract; C2 needs the open contract. C4 and C5 depend on #2354's stat contract. Each PR updates
the `docs/deviations.md` rows it resolves (rows 41-43, 54, 59, 60, 136, 162, 177 at `20b0f27b`) and passes `table-diff`.

## 6. Owner decisions (2026-11-29)

1. Legacy `m01`-`m25`: each opens an original PD2 map natively; `m` maps with no PD2 match are reworked to one
   (pairing in section 2).
2. Tiers: PD2 s14's own tiers, not the #1304 re-tiering.
3. No natural magic maps (`Magic` 0 stays).
4. Restore the `t3m -> t2m -> t1m` type chain.
5. Map icons: keep the `cartoicon` set.
6. The 16 levels on PD2-only level types wait for a later engine lane that lifts the 0-35 type limit (C3); the rest ship first.
7. Uber levels stay on the Cartographer arenas until a Phase 3 uber lane; C7 waits on it.
8. Drops switch to original PD2 maps on the 2.5D branch now (C6), map by map as each opens natively.

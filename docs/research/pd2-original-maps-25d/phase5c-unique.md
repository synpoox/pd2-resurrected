# Phase 5C: original unique-map and T4 dungeon layouts (#2330)

Part of #2319. Visual-only qualification of PD2's unique-map and Tier 4 dungeon layouts as 1x classic-art 2.5D stand-ins.
Gameplay stays with #1721 (T4) and #1722 (unique maps). Cathedral of Light (`t41`, levels 152-153) is excluded. Regular
maps are #2329's. Read-only research plus one small stage change, 2026-11-29. No game run: main routes the visual check.
Nothing generated from PD2 or Blizzard files is in Git.

## Inventory

Source: PD2 s14 raw `Levels.txt`, `LvlPrest.txt` and `LvlTypes.txt` (`pd2-data/s14-alliance/data/global/excel`), the
map-to-level list in `docs/pd2/map-system-dll.md` section 1, and its multi-level stages. **11 maps, 23 levels, 28 DS1s.**
All are `DrlgType` 2, Act V world (`Act` 4), no waypoint. Every DS1 is in `pd2maps.mpq` under `expansion/map/`.

Tile sources come from ds1-hd-compiler `resolver.py` over the s14 tables, with D2R's tile files ahead of PD2's for stock
paths, as D2R loads them (it reads a CASC path before the mod's). "PD2 keys" are cell keys only PD2-only DT1s hold.
"Missing" keys have no record in any loaded library, PD2's included.

| Map | Code | Stage | PD2 level | DS1 (size) | LevelType | PD2 DT1s / PD2 keys | Missing | Objects |
|---|---|---|---|---|---|---|---|---|
| Plains of Torment | t42 | 1 | 164 Realm of Terror | RealmOfTorment1-3 (202x201), random pick | 27 Mesa | 1 / 31-35 | 0 | 817-902 |
| | | 2 | 165 Hole of Terror | HoleOfTerror (68x92) | 27 Mesa | 1 / 33 | 0 | 219 |
| Sanctuary of Sin | t43 | 1 | 171 | SanctuaryOfSin, V2, V3 (170x200), random pick | 28 Lava | 4-5 / 34-44 | 0-1 | 2729-3043 |
| | | 2 | 172 Black Abyss | BlackAbyss (150x150) | 28 Lava | **0 / 0** | 0 | 752 |
| Steppes of Daken-Shar | t44 | 1 | 186 Kanemith Outside | dakenshar (150x150) | 39 (PD2-only) | 6 / 100 | 0 | 95 |
| | | 2 | 187 Kanemith Dungeon | tombsofkanemith (150x150) | 39 (PD2-only) | 1 / 12 | 1 | 523 |
| Zhar's Sanctum | t51 | hub | 176 Zhar Library | ZharLibrary (50x50) | 15 Basement | 1 / 6 | 0 | 28 |
| | | wing | 177 Zhar Rivers | ZharRivers (170x200) | 34 Baal | 12 / 185 | 0 | 165 |
| | | wing | 178 Zhar Ice | ZharIce (149x149) | 33 Ice Caves | 3 / 47 | 0 | 1910 |
| | | wing | 179 Zhar Kurast | ZharKurast (150x150) | 22 Kurast | 1 / 10 | 0 | 372 |
| Outer Void | t55 | 1 | 180 | VoidEventMap (201x201) | 27 Mesa | 1 / 37 | 0 | 430 |
| Warlord of Blood | t52 | 1 | 181 Hellcaves | hellcaves (151x151) | 38 (PD2-only) | 2 / 225 | 0 | 213 |
| | | arena | 182 Hellcave Fortress | hellcavefortress (151x76) | 38 (PD2-only) | 3 / 253 | 0 | 93 |
| Fallen Gardens | t53 | 1 | 183 | FallenGardens (151x151) | 34 Baal | 5 / 67 | 10 | 225 |
| | | 2 | 184 Diamond Gate | diamondgates (76x76) | 27 Mesa | 2 / 46 | 1 | 1913 |
| Imperial Palace | t54 | 1 | 192 | Imperial_palace (150x150) | 15 Basement | 4 / 107 | 2 | 4062 |
| | | boss | 194 Imperial Boss Map | ImperialPalaceBossRoom (26x26) | 17 Tomb | **0 / 0** | 0 | 35 |
| City of Ureh | t56 | 1 | 195 | UrehCity (175x175) | 22 Kurast | 3 / 87 | 0 | 379 |
| | | 2 | 196 Nemyr Monastery | nemyrMonastery (33x33) | 22 Kurast | 1 / 22 | 1 | 19 |
| Djinn's Domain | t57 | 1 | 197 | DjinnsDomain (125x125) | 43 (PD2-only) | 2 / 95 | 0 | 179 |
| | | 1 alt | 198 Djinns Domain Red | DjinnsDomainRed (125x125) | 43 (PD2-only) | 3 / 144 | 0 | 271 |
| | | boss | 199 Djinns Domain Boss | DjinnsDomainBoss (20x20) | 43 (PD2-only) | 3 / 34 | 0 | 96 |
| Na-Krul's Abyss | t58 | 1 | 200 | NaKrulAbyss1, 2 (150x150), random pick | 44 (PD2-only) | 3 / 67-70 | 0 | 143-151 |

- Only **2 of 28** DS1s draw from stock D2R tiles alone: 172 Black Abyss and 194 Imperial Boss Map. Every other one needs
  PD2-only DT1s from `pd2assets.mpq`, so it needs a level type row that names them.
- PD2 overrides 3 stock tile paths. `act4/fort/foregate.dt1` (Mesa levels) and `act1/barracks/warp.dt1` (a fixed
  library of every preset room) are used here. With D2R's own copies, every key of 164, 165, 172, 180 and 199 still
  resolves. 184 misses 1 key with either copy.
- Every DS1 holds PD2 objects and monster presets past D2R's tables (`docs/research/maps/pd2-only-levels.md`). The
  visual trial installs each with an empty object list, which is the 1x Dclone rule (`--clear-objects`, removed in #2416: the build now keeps every object).
- PD2R has none of these levels, map items (`misc.txt`) or `maps.txt` rows today.

## What the pinned Cartographer implements

Cartographer is pinned in `companions/manifest.json` at `release-2026.11.29.1` (0.1.3, d2r-tools `ac4b552b`). Its
`docs/cartographer/tables.md` at that tag describes three features:

- **`maps.txt`:** a map opens the installed Maze or Outdoor level of its `Tileset`, built at random. There is no column
  for a level id, a lvlprest row or a DS1.
- **`arenas.txt`:** it stamps a fixed arena from whole stock pieces of Mesa, Desert, Wilderness or Kurast, `DrlgType` 3.
  It does not read an authored DS1.
- **`open-extra.v1`:** it opens a second `maps.txt` map.

synpoox/d2r-tools#311 (closed) covers **item quality** only: normal, rare and unique map items, where a unique map is a
`uniqueitems.txt` row with fixed stats. It opens no fixed layout. So the pinned Cartographer opens none of these 23
levels. This matches #2326's route decision (PR #2339: no public interface opens a map item into a fixed `DrlgType` 2
level and keeps the item, stat, event and return contract). Cartographer's arena rule that `Offset` plus size must stay
under 6553 tiles holds for all 23 levels (the largest is 200 at 5000+149).

## Visual-only vs playable

| | Visual-only (this lane) | Playable (deferred) |
|---|---|---|
| Entry | `cheat goto` into a test level | map item to portal to level (#1721, #1722; route #2326 / d2r-tools#593) |
| Objects, monsters | none (cleared) | PD2R-owned placements, PD2 mechanics (`map-system-dll.md` section 6: Zhar seals and tomes, Warlord pillars, Void steps, Imperial and Djinn portals, T4 boss barriers #533) |
| Stage links | none (Warp/Vis -1) | the multi-level links above |
| What it proves | draw, alignment, collision, occlusion and black void of the layout | none of the gameplay |

Gameplay is **explicitly deferred** for all 11 maps. A visual PASS here unlocks nothing in #1721 or #1722. It says only
that the layout can be drawn. Lighting (#2324, PR #2336) and the minimap (#2325, PR #2337) are open lanes and not on
this base, so both are deferred for these levels. The 1x overlays use the base's stage light, and the levels have no
automap keys of their own.

## First set (1x, offline)

Three levels, picked to cover the most different cases:

| Test level | PD2 | Why | Build | Offline audits |
|---|---|---|---|---|
| 171 | 194 Imperial Boss Map (unique boss room, 26x26) | stock tiles only, an Act 2 tomb interior on an Act V level | PASS | all keys resolve; 0 PD2 keys; 35 objects cleared; 5 hidden cells not drawn; 0 lower walls |
| 172 | 172 Black Abyss (T4 Sanctuary of Sin, stage 2, 150x150) | a large T4 lava level from stock tiles | PASS | all keys resolve; 0 PD2 keys; 752 objects cleared; **only 1333 of 22500 cells have a drawn floor** (islands in void: check in game); 0 lower walls |
| 173 | 199 Djinns Domain Boss (unique, 20x20) | a PD2-only level type with 3 PD2-only DT1s | PASS | all keys resolve with the shipped DT1s (34 PD2 keys); 96 objects cleared; **25 lower walls (16-18)**: the flat-paint cliff of Dclone r2 may repeat |

For each layout, `pd2_25d_stage.py build` checks that every scene model has its LOD files, textures and a
`model_lod_desc` entry, and that no base entry is lost. Two clean builds of each gave the same `manifest.json`.

**Stage change (a demonstrated gap):** the game loads a PD2-only DT1 from the path its `lvltypes` row names, but
`pd2_25d_stage.py` shipped only the DS1. `ship_dt1()` now copies every `--dt1` under `pd2r25d/` into the overlay, where it
is hashed into `manifest.json`. Stock tile files stay in D2R's CASC. The 1x Dclone build passes no `pd2r25d/` DT1, so it
is unchanged. A unit test covers this.

## Why no table rows are committed

The test rows name DS1s and DT1s that only the local overlay holds. A `lvltypes` row naming an unshipped DT1 crashes a
plain install at startup (#2337). So **no table row is committed**, and the overlay carries the tables. Its
`data/global/excel/` holds the branch's `levels.txt`, `lvlprest.txt` and `lvltypes.txt` with these rows appended:

- `levels.txt` 171-173: row 170's columns, with PD2's `Pal`, size, offset, light, sound and draw flags. No warps, no
  monsters. `LevelName` uses a stock string (Duriel's Lair, River of Flame, Harem Level 2), since PD2R has no PD2 level
  strings. The script checks that no rectangle overlaps a fixed Act V level.
- `lvlprest.txt` 1096-1098: PD2's flags, `File1 pd2r25d/<name>.ds1`, `Dt1Mask` 639, 2047 and 8191. Black
  Abyss uses 2047 because D2R's row 28 holds only files 1-11, and this DS1 uses none of PD2's files 12-19.
- `lvltypes.txt` 36 `PD2R25D Djinns Domain`: PD2 type 43's 13 files, with the 3 PD2-only ones at `pd2r25d/`.
- Keep every mod path short. The cap is inferred from the game result, not read from code: at `pd2r25d/expansion/map/`
  the 42- and 48-character Djinn and Imperial `File1` paths failed `hnd->IsValid()` (#2348), while the 36-character
  Black Abyss path loaded, and so does level 170's 39-character `pd2r25d/expansion/map/uberdiablolvl.ds1`. Stock
  `File1` names stop at 40 characters. Every mod path is now at most 34 characters, as a safety margin.

Copying the overlay replaces those three installed tables with the branch copies recorded in its manifest. Install it
only on an install of that commit. Without the overlay, nothing changes. #2343's runtime fallback (a key goes to 170
only when its DS1 is present) is the pattern for a later playable entry. A warp-only trial needs no fallback.

## Staged overlays

All folders are under `%USERPROFILE%\source\repos\pd2r-25d-stage\`. Each is built from hashed inputs. The scripts are
`l2330_build.ps1` (one layout, chained `-LodBase`) and `l2330_tables.py` (the combined set).

| Folder | What | `manifest.json` sha256 |
|---|---|---|
| `imperialpalacebossroom-1x` | 194's art (base `model_lod_desc`) | `f8c7f45cec161428fc472b9201eff9881c1707e0b92682a1e16ffe2b0535513f` |
| `blackabyss-1x` | 172's art (`-LodBase` the one above) | `a130b449b843c603b860e5a0d969ccf123511c23aa5fb8c931616182fe759909` |
| `djinnsdomainboss-1x` | 199's art, 3 PD2 DT1s (`-LodBase` the one above) | `914c657c133095390912688f6c1e2fe66ad95be87ffa9d42bbf47c3cae7ac465` |
| **`l2330-unique-1x`** | **install unit:** the three art folders, the last `model_lod_desc.bin` (which holds all three) and the 3 tables | `a736ad0ca0747a28bccb020da2c9008014c60537cdc7112d5c2c2b36858cbd89` |

`l2330-unique-1x` holds 161 files (27.6 MB). It replaces any Dclone overlay's `model_lod_desc.bin`, so install it on its
own. Its tables reuse ids 171+, which #2329 could also take. Overlays from two lanes are never combined.
Never install this overlay with the #2326 fixed-layout trial (`phase5d-fixed-layout-trial.md`): it replaces
`levels.txt`/`lvlprest.txt`, which drops the trial's committed rows, and its level 171 takes the trial's level Id.

Install (named slot, after `tools\install.ps1 -Game <slot> -Data . -NoValidate` at the manifest's `base_tables_commit`):
`Copy-Item %USERPROFILE%\source\repos\pd2r-25d-stage\l2330-unique-1x\data\* <slot>\mods\PD2Resurrected\PD2Resurrected.mpq\data -Recurse -Force`.

## Warps (the drawn floor cell nearest the centre; subtile = Offset*5 + tile*5 + 2)

| Level | Command | Tile | In game (#2348) |
|---|---|---|---|
| 171 Imperial Boss | `cheat goto 171,19312,5562` | (12,12) | **FAIL**: access violation at D2R+0x21D111 on 3 of 3 warps ([#2350](https://github.com/synpoox/pd2-resurrected/issues/2350)) |
| 172 Black Abyss | `cheat goto 172,21872,7622` | (74,74) | PASS |
| 173 Djinns Boss | `cheat goto 173,18047,12047` | (9,9) | PASS |

Cause (#2350): the 171 row copied PD2's `DrawEdges` 1. D2R builds an act's edge tile for Acts 1-3 only (`0x327090`), so
in Act V the floor pass `FLOOR_DRAW::DrawAll` (`0x21cb40`) draws a null one: `FUN_14021d090` reads its tile record at
`+0x14` through null (#258, the same rule `pd2_port.DERIVED` applies). `pd2_25d_stage.level_columns()` now applies
`pd2_port`'s overrides to copied PD2 columns. `l2350_tables.py` stages only Imperial Boss, at 172 (the base now has its
own 171), as `l2350-unique-1x`, using `cheat goto 172,19312,5562`. Do not warp with `l2330-unique-1x`: it still crashes.

What to check for each: the HD and legacy draw match; walls collide; occlusion; void cells stay black; no tile is missing
or misplaced. Also check the Black Abyss islands and the Djinn boss room's 25 lower walls (does a cliff show?). Then
confirm that a plain install without the overlay still starts.

## Gaps and next

1. **Lower walls (16-18)** are flat paint in MXL (phase0, Dclone r2). The Djinn boss has 25, and the larger levels likely
   have more. If the check shows no cliff, that is a no-go input for #2331, as with Dclone.
2. **Missing keys** in 171 (`SanctuaryOfSin` only), 183 (10), 184, 187, 192 (2) and 196: they have no record even in
   PD2's tiles. The game draws a placeholder, which is PD2's look too. Decide per level before building.
3. **PD2-only level types** 38, 39, 43 and 44, plus PD2's extra files in 15, 17, 22, 27, 28, 33 and 34, need overlay-only
   `lvltypes` rows. A shipped release would need these DT1s shipped (a #2331 rights question).
4. **Multi-DS1 levels** (164, 171, 200) pick a DS1 at random. Each pick needs its own build and scene, or a fixed pick
   for a test.
5. **Size:** most levels are about 150x150, against 26x26 here. Build time was a few seconds at 1x. 4x and performance
   follow #2323 and #2327 after a visual PASS.
6. **Not done here:** lighting, the minimap, 4x, the remaining 20 levels, stage links and every gameplay item (deferred
   to #1721 and #1722).

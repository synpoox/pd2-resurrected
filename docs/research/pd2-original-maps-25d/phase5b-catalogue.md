# Phase 5B: catalogue of original PD2 regular-map layouts, batch 1 (#2329)

Part of #2319. This batch covers only what #2329 allows now: the independent catalogue and offline (visual-only)
builds. Playable map-item routing stays deferred until Cartographer gets a `fixed_layout` seam (d2r-tools#593; decision
in `phase3-map-route.md`, PR #2339). Map items, Cartographer and m01-m25 are unchanged. No game run here: main routes
the visual check.

Nothing is committed beyond this note. No table row and no generated file is in Git (see "Rows" below for why).

## Method (no new converter code)

- Tables: PD2 `s14-alliance` raw `Levels.txt` `0c9bdd53…`, `LvlPrest.txt` `d1e0bebe…`, `LvlTypes.txt` `995a6ac8…`
  (full hashes in `phase0-dclone.md`). D2R 93847 tables from the shared `d2r-extract`. Map identity, tier and boss from
  `docs/features/map-system.md` and Cartographer `maps.txt`.
- DS1 and PD2-only DT1 from the shared extract `pd2-data/s14-alliance/extract/{pd2maps,pd2assets}`; stock DT1 and
  palettes from `d2r-extract` (`docs/agents/local-tools.md`).
- Build: `tools/pd2_25d_stage.py build --clear-objects` (removed in #2416), unchanged, with the DT1 in PD2's Dt1Mask order and
  `--act` = PD2 `Pal` + 1. 4x: `pd2_25d_upscale.py atlas` on the `--export` atlases, then `build --albedo`, as in
  `phase2a-4x.md` (same pins, own cache `pd2r-25d-stage\l2329-cache`). The lane scripts (`l2329_tables.py`,
  `l2329_keys.py`, `l2329_build.py`, `l2329_rows.py`) are local wrappers that only gather inputs and call these tools.
- Tools: MXL2012-D2R `71a840313da4530f2bc4bf92b6513706fcf2364d`, ds1-hd-compiler `f02a041e`.
- **#2347 (spec-0 key light, #2342) was not merged** when this batch was built, so these overlays have the old key light
  (grey sheen on blacks). A rebuild after the merge takes 10-20 s per layout at 1x.
- Rights: as in `phase0-dclone.md`. Local, authorized copies; outputs stay outside Git and release packages. MXL is MIT
  with its NOTICE kept; no Median asset is used.

## Offline audit (every layout)

- **Cell keys.** Every floor, wall and shadow key of the DS1 (hidden cells left out) is looked up in (a) PD2's Dt1Mask
  libraries and (b) what D2R would load with its stock `lvltypes` row plus the always-loaded `Blank`, `InvisWal` and
  `Warp` DT1. "Same lists" means both sets give the same candidate tiles in the same order.
- **Stock row fit.** PD2's `lvltypes` rows extend D2R's: D2R's files are an exact prefix of PD2's row in all 6 types
  checked. A layout whose DT1 all sit in that prefix keeps PD2's own `Dt1Mask` and needs no `lvltypes` change.
- **Build audit** (`pd2_25d_stage` itself): every model, LOD file, texture and `model_lod_desc` entry resolves, and all
  14,312 entries of PD2R's `model_lod_desc.bin` survive the merge. With `--albedo`, every atlas is BC3 at 4x with 7 mips.
- **Determinism.** A second clean 1x build of each layout gave a byte-identical `manifest.json`.
- **Void.** The large no-floor share on River of Blood, Siege and Lava is in the DS1 itself (cells with no floor dword
  at all), so classic draws black there too. The build's `cells_without_floor` matches the DS1 count.

## Catalogue

| Map | PD2 level (tier) | Boss (Cartographer) | Act / tileset | DS1 built (sha256) | Variants | Size | DT1 | Keys: PD2 / stock row | Objects cleared |
|---|---|---|---|---|---|---|---|---|---|
| m08 Horazon's Memory (T2) | Arcane 142 (t2), Def 1096 | Deathmaiden Madinsane | Act 2, type 19 Arcane, Pal 1 | `ArcaneMap.ds1` `50f8e13666c8162a77edf77fe43c0aac2e264e5bb44244df04dd82a9a2e12b71` | `ArcaneMap2` `39fcbd5d…` | 180x180 | 2 stock (`sanctuary`, `blank`) | 62 keys, 0 / 0 unresolved; 1 key lists `blank` at another position (fixed library) | 261 |
| m07 River of Blood (T3) | River Of Blood 144 (t3), Def 1098 | Belial Lord of Lies (`baalminionboss`) | Act 3, type 22 Kurast, Pal 2 | `RiverOfBlood.ds1` `b7c8163e749aae818a91573cdf601c33f61e0481638f23a05bde397689d60a62` | `2` `3134f9fc…`, `3` `26442cba…`, `4` `1f73bd95…` | 241x241 | 4 stock (Kurast floors, Travincal floors/terraces/walls) | 142, 0 / 0, same lists | 356 |
| m09 Arreat Battlefield (T3) | Siege Map 139 (t3), Def 1093 | Armorsmith of Equality | Act 5, type 30 Siege, Pal 4 | `Siege1.ds1` `67275a49b793c035f4141b1db39c2d2c8ae56c941419376c4b75f1746ae32357` | `Siege2` `d2905297…` | 200x200 | 11 stock (`expansion/siege/*`) | 609, 1 / 1 (key 18/3/1, 4 cells, unresolved in PD2 too), same lists | 102 |
| m06 Phlegethon (T1) | Lava 145 (t1), Def 1099 | Lieutenant of Sin (`megademonboss`) | Act 4, type 28 Lava, Pal 3 | `Lava1.ds1` `6c56a6dbc9d320f060ad8ffbca9cb96298c803114dc0032d6934db9b2020aea6` | `Lava3` `a8b4a083…`, `Lava5` `da31154a…` | 250x250 | 11 stock (`act4/lava`, `act4/diab`, `mesa/surf_wall`) | 664, 0 / 0, same lists | 3,477 |
| m21 Ruined Cistern (T2) | Ruined Cistern Map 174 (t2), Def 1128 | Ancient Cistern Hydra (`lernaeanhydra2`) | Act 2, type 13 Sewer, Pal 1 | `RuinedCistern.ds1` `52744c09223c1fca7a833144a8881aae9520ffe72c8727303147f155c6f81356` | `V2` `a05e4776…`, `V3` `47ed1aee…` | 150x190 | 9 stock + 2 PD2 (`pd2assets/new_chamb.dt1` `4c93ceadb3cf7d49ffd275d06781899e90aade428ce0afdd0bd7c3c4adf6e98f`, `pd2assets/oasiswalkable.dt1` `0b7f7a1582dfbef64321cdf960d6a791b781e8eb38f556c5a9c20e16211845c4`) | 223, 0 / **189 (26,151 cells)** | 309 |
| m22 Royal Crypts (T3) | Crypts Map 170 (t3), Def 1124 | King Leoric | Act 1, type 3 Cave, Pal 0 | not built | `RoyalCrypts` `0abdcece…`, `V2` `33e00dfa…`, `V3` `93ddcea0…` | 150x150 | 1 stock in row + 13 stock outside D2R's row 3 | 286, 0 / **118 (2,013 cells)** | - |

Variants: the build uses File1 only. All variants were key-checked and give File1's verdict in every row (the same unresolved keys,
within a few cells).

## Builds

All under `%USERPROFILE%\source\repos\pd2r-25d-stage\`. Manifest = sha256 of `manifest.json` (it holds every input and
output hash). Each 1x folder also has `rows\levels.txt.row` and `rows\lvlprest.txt.row` (overlay-only rows, below).

| Layout | 1x folder, manifest | 1x stats | 4x folder, manifest |
|---|---|---|---|
| m08 Arcane | `arcanemap-1x` `3a74bfe492ce54bd14f249fc536e09aadfca0d701053526ee087b137ae39a8c6` | 179 files, 23 MB, 2,127 wall pieces, 24 tiles, 168 models, 9 s | `arcanemap-4x` `b906a4d48d14b41d8da4f68f7aac03100e0b52621ffedaa03a33feb3a1a97bd1` (53 MB, 2 atlases, about 1 min) |
| m07 River of Blood | `riverofblood-1x` `9025ec92b691e5f91a6292dc92d928589baecce69fa164911f97600f02ead2fd` | 172 files, 25 MB, 52 tiles, 158 models, 8 s | `riverofblood-4x` `544a29fb6b1a78564b0774d8f87c8a3c75e2f9cbbd739e66748da8300f822436` (90 MB, 4 atlases) |
| m09 Siege | `siege1-1x` `12aadcd19c858b8a3d2067a7161758f86c1110d84090b3c14ffff4a1d499cfca` | 269 files, 51 MB, 175 tiles, 252 models, 14 s | **no 4x**: `pd2_25d_upscale` cell check fails on `siege1_floor` (0, 33, 11), "alpha outside its art" |
| m06 Lava | `lava1-1x` `915cee05c8945785a4f7fff73770b1fb530094ebc3125a7e093346a10e0e6157` | 329 files, 44 MB, 120 tiles, 312 models, 17 s | **no 4x**: the same check fails on 6 `lava1_floor` cells, for example (0, 23, 13) |
| m21 Ruined Cistern | `ruinedcistern-1x` `402e675e0aac7ee3ed1a76bf254c5436d0ddad5b70c32ee0b84965f0d66754d5` | 171 files, 27 MB, 35 tiles, 155 models, 8 s | `ruinedcistern-4x` `4c1003965c37a315b6400bd62cef6d4f73e3bd68944970ba373108cc015e157d` (133 MB) |

## Rows (overlay notes, not committed)

The branch rule is that a plain install must start and play normally, and no committed row may name an unshipped DS1
or DT1. Level 170 is safe on a plain install only because #2343 checks for its DS1 before the Dclone key sends anyone
there. A catalogue level has no such guard, so its rows stay with the overlay. Each `rows\*.row` is one line cloned
from PD2R's row 170 / 1095, with PD2's `Pal`, size, offset, `LevelType`, light, `SoundEnv` and preset flags, `File1`
`pd2r25d/expansion/map/<stem>.ds1`, and `Layer` 98 (shared with 170: every layer 1-99 is in use; layers are shared
in stock too, for example Kurast 75-83). `LevelName` stays row 170's string, so the name plate reads "The Pandemonium
Fortress".

| Layout | levels Id | lvlprest Def | Offset (tiles) | Dt1Mask (stock row) | `lvltypes` change |
|---|---|---|---|---|---|
| m08 Arcane | 171 | 1096 | 3000, 2300 | 1 (`blank` comes from the fixed libraries) | none |
| m07 River of Blood | 172 | 1097 | 3000, 2750 | 53256 (PD2's) | none |
| m09 Siege | 173 | 1098 | 3000, 1600 | 2047 (PD2's) | none |
| m06 Lava | 174 | 1099 | 3300, 1000 | 2047 (PD2's) | none |
| m21 Ruined Cistern | 175 | 1100 | 4400, 1450 (PD2's 4000, 1450 overlaps PD2R 133) | 65159183 (PD2's row 13 only) | **needed**: row 13 would have to name 7 more stock DT1 and the 2 `pd2assets` DT1 |

No offset lies within 50 tiles of any PD2R Act V level with a fixed offset, or of another row here.

## Status

| Layout | Status | Reason |
|---|---|---|
| m08 Arcane | **validated** (offline) | Keys resolve on the stock row, 1x and 4x build and audit clean, deterministic. Visual check pending (main) |
| m07 River of Blood | **validated** (offline) | as above |
| m09 Siege | **validated** (offline, 1x only) | Keys, 1x build and audit as above; the 1 unresolved key is unresolved in PD2 as well. 4x is blocked by the cell check (Gaps) |
| m06 Lava | **validated** (offline, 1x only) | as above; 4x blocked by the cell check (Gaps) |
| m21 Ruined Cistern | **deferred** (in game); offline build validated | Its tiles need PD2-only DT1. D2R opens every DT1 that `lvltypes` names at start-up, so naming them crashes a plain install without the files (the #2337 crash). A visual check needs the DT1 shipped with an overlay-only row 13, which only main can approve. Playable routing also waits on d2r-tools#593 |
| m22 Royal Crypts | **deferred** | 118 keys need 13 stock DT1 that D2R's row 3 lacks. Adding them to stock row 3 changes what stock cave presets with wide masks load. Needs its own check before any row |
| PD2 levels on new level types (for example 175 Ashen Plains, m10; 193 Halls of Torture, m15 and m25) | **excluded** for now | Their `lvltypes` row is past 35. D2R has no automap block there and its act tile loader walks only types 0-35 (#2337). They need a stock type with all their DT1 first |

## Visual check (for main)

One layout per install. Each overlay carries its own merged `model_lod_desc.bin`, so copying two overlays keeps only
the last one's models.

1. In a scratch checkout, append the layout's `rows\levels.txt.row` to `files/data/global/excel/levels.txt` and
   `rows\lvlprest.txt.row` to `lvlprest.txt`. Install as usual (`tools\install.ps1 -Game <slot> -Data . -NoValidate`),
   then copy `<layout>-1x\data\*` (or `-4x`) into the slot's `mods\PD2Resurrected\PD2Resurrected.mpq\data`. Revert the
   two tables afterwards.
2. Warp, on a floor cell with no wall nearest the centre (subtile = `Offset*5 + tile*5 + 2`):

| Layout | Warp | Tile |
|---|---|---|
| m08 Arcane | `cheat goto 171,15447,11947` | 89, 89 |
| m07 River of Blood | `cheat goto 172,15602,14352` | 120, 120 |
| m09 Siege | `cheat goto 173,15457,8482` | 91, 96 |
| m06 Lava | `cheat goto 174,17122,5622` | 124, 124 |
| m21 Ruined Cistern | deferred (needs the row 13 change above) | 74, 94 → `cheat goto 175,22372,7722` |

3. The one proof per layout is the same as #2322's: HD and legacy draw the same layout, and walls block movement where
   classic does. Objects and monsters are absent by design (`--clear-objects`, removed in #2416; MonDen and NumMon from the 170 row are 0).

## Covered elsewhere

- Lighting: #2324 (classic light on the stage) and #2342 / #2347 (no key-light specular). These builds predate #2347.
- Minimap: #2325 (`phase2c-automap.md`). Catalogue levels share stock level types, so the same rule applies: automap rows
  key by level type, and a new floor row draws on the stock levels of that type too. Not built for this batch.
- Performance: #2327 (`phase4-bench.md`). These layouts are 14x to 54x the cells of UberDiabloLvl; no bench here.
- Map-item route: `phase3-map-route.md` (#2326) and d2r-tools#593.

## Gaps

- No game run (by brief). The four validated layouts still need the visual check above.
- The variants (File2+) are key-checked but not built.
- 4x was proved deterministic only for UberDiabloLvl (#2323). Here each 4x layout was built once.
- **4x cell check fails on Siege and Lava floors** ("alpha outside its art": 4x alpha beyond the classic art grown by 2
  pixels). The gate works as designed and blocks those overlays; the limit was set on UberDiabloLvl's 25 floor tiles
  only. Whether these are real halos or the limit is too tight for outdoor floor art needs a look at the cells before
  any change. The exports for a rerun are in `pd2r-25d-stage\l2329-work\<stem>\export`.

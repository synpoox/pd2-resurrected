# 2.5D phase 0: the native fixed Dclone test

Spec for #2320 (part of #2319). It is the input to #2321 (install the 1x candidate) and #2322 (the game check). Read-only
research, 2026-11-28. No game run and no converter code. Nothing generated from PD2 or Blizzard files is in Git.

## Branch and base

- Testing branch `pd2-original-maps-25d-test`, cut from main `ff9d7450f39c06c208cdb2c113c932918c5e60ba`. Every #2319
  lane PR targets it. Promotion to main is out of scope (#2319).
- Upstream branch `pd2-original-presets-test`, only if #593 is activated.

## Candidate

PD2's only Dclone fixed preset is level 137 `UberDiabloLvl` ("The Pandemonium Fortress"). It is one DS1, 48x24 tiles,
and its tiles come from one stock level type. It is the smallest original uber layout (`docs/research/maps/pd2-only-levels.md`,
row 137). Row values below come from PD2 `s14-alliance` raw tables, never from merged `files/data`.

| Table | Row | Values that matter |
|---|---|---|
| `Levels.txt` | Id 137 | Act 4 (Act V world), Pal 3 (Act IV palette), LevelType 26, DrlgType 2, SizeX/Y 47/23 (all modes), OffsetX/Y 3000/1300, Warp0-7 -1, Waypoint 255, MonDen 0, NumMon 0, Teleport 1, SoundEnv 31, Intensity 140 |
| `LvlPrest.txt` | Def 1091, LevelId 137 | Populate 1, Logicals 1, Outdoors 1, Animate 0, KillEdge 1, FillBlanks 1, Scan 1, Pops 1, PopPad -5, Files 1, File1 `Expansion/Map/UberDiabloLvl.ds1`, **Dt1Mask 127** |
| `LvlTypes.txt` | Id 26 `Act 4 - Town` | File 1-7: `Act4/Fort/Plaza`, `Act4/Fort/Interior`, `Act4/Fort/Exterior`, `Act4/Fort/ForeGate`, `Act4/Mesa/Floor`, `Act4/Mesa/Inv_Wall`, `Act4/Mesa/Stairs` (`.dt1`) |

Dt1Mask 127 sets bits 0-6, so all 7 files load in this order. D2R 93847's `lvltypes.txt` row 26 has the same 7 files.
No new level type is needed (see the ForeGate gate below).

## Sources and hashes (SHA-256)

All files are local, authorized copies. They are read only and never redistributed.

| Input | Source | SHA-256 |
|---|---|---|
| `pd2maps.mpq` (holds the DS1) | `pd2-data/s14-alliance/` | `e42428e61f67bfdcbe180032bd2864d8fbacf61067c88e79ec69a4fe1fb60061` |
| `pd2assets.mpq` (holds PD2's `act4/fort/foregate.dt1` override) | same | `6945dc862f2360df61ce9d21652a5587b4637b1251ae51d0d1e2ce1713588cd9` |
| `Levels.txt` | `s14-alliance/data/global/excel/` | `0c9bdd537009f79d580b07213ed8ec14a2b8f534f90c8b98320fb18caa3f31c2` |
| `LvlPrest.txt` | same | `d1e0bebeb32c3b0543376494a521d4dbdd7e6ed48cefad96b32ae2f170385711` |
| `LvlTypes.txt` | same | `995a6ac852fee952a5b30a4a11337e12778d6c3393a615db2900819bfd0707a7` |
| `act4/fort/plaza.dt1` | D2R 93847 (toolkit `d2r-data/93847`) | `32c14adab36c80f36618f39ec7ee643484454b0e5cf3e998bf9fafd11d38e024` |
| `act4/fort/interior.dt1` | same | `6fb24ac4ee0a646d020e72f6e774bd5c073304664f5513af73f941c74cd114a6` |
| `act4/fort/exterior.dt1` | same | `be7893d321d457d6d9ee2def5672323ee3bcbd86a5d9ff4a9091df49f50d7a48` |
| `act4/fort/foregate.dt1` (D2R's) | same | `df1b346085ced8ca47b8f1f38e05fe994c77d06499cea1cc3c6b9702bc281d2b` |
| `act4/mesa/floor.dt1` | same | `a93e65f2288cc58a607f97c3507232c817068dc498bd58dc4520c8a82817ad01` |
| `act4/mesa/inv_wall.dt1` | same | `e417f5f302bad044399179bcf5e9e077872a1e1d8ab582bb2db0d0043651ef28` |
| `act4/mesa/stairs.dt1` | same | `cbe93246960489155024a725610442e3f3b0a025e608e7e79aa661d631a09af7` |
| `expansion/map/UberDiabloLvl.ds1` (v18, 48x24) | `pd2maps.mpq` | `4d51c26470d5c6d5beb48028be7834d59f6acebc42cc0eaab198bfeddf612880` |
| `act4/fort/foregate.dt1` (PD2's) | `pd2assets.mpq` | `ac542592be5d31bc3a5760f1a2371718a92f6cde487fc313ddc02c0aac55f9f6` |
| Palette `data/global/palette/act4/pal.dat` | D2R 93847 CASC | `4f179e231870ec49b242752fc388d0a307d9f8bab2c9c2157a31665e22c41bf7` |

#2321 filled in the last three (MXL `mpq_extract.py --any-mpq`, `casc_extract.py`); #2322 reports against them.

**#2321 results.** ForeGate gate: with D2R's `foregate.dt1` every one of the DS1's 59 cell keys still resolves (ds1-hd-compiler
`resolver.py`); only key 7/3/0 has a different candidate list, so D2R's file stays and no `lvltypes` row is added. Objects:
the DS1 holds 47, among them `uberdiablonew`, five `ubertrappedsoul*` and `WaypointOutsideAct4`, so the installed copy has
an empty object list (`--clear-objects`, removed in #2416; MXL `ds1_remap.py --check`: 0 changes). Build: `tools/pd2_25d_stage.py build`
(the command line is in its PR); two clean builds gave the same 39 files byte for byte.

**#2322 alignment fails, r2.** Void: the 236 void cells (floor 0/18/7) carry the DS1 hidden bit (31), which classic never
draws; MXL `sprite_scene.py` ignores the bit and painted them, so the stage now feeds it a copy with hidden dwords blanked
(the game keeps the real DS1). Cliff: the plateau's cliff faces are lower walls 16-18 (`mesa/inv_wall.dt1`, 38 cells along
row 15, row 16 x 19-21 and column 31). MXL draws them only as flat paint (`lower_mesh`, 0.02 over the black ground, no
flag changes it); r1 had all 38 with the cliff pixels in the atlas, and the game showed no cliff. MXL's own docs judge
that paint on viewer crops only. An upright face would sit under the ground plane: that needs generated terrain (MXL
method option E, new 3D models). Unless the r2 check shows the cliff, that is a no-go input for #2331.

## Rights and provenance

- **PD2 DS1/DT1 and Blizzard files:** this is a local experiment on authorized copies. Outputs stay outside Git and
  release packages. Distribution rights are not cleared here; that is a #2331 decision.
- **MXL2012-D2R tools:** pinned checkout `mxl2012-d2r` at `71a840313da4530f2bc4bf92b6513706fcf2364d`
  (<https://github.com/Nugwa628/mxl2012-d2r/tree/71a840313da4530f2bc4bf92b6513706fcf2364d>). MIT,
  "Copyright (c) 2026 mxl2012-d2r contributors". Per its
  [NOTICE](https://github.com/Nugwa628/mxl2012-d2r/blob/71a840313da4530f2bc4bf92b6513706fcf2364d/NOTICE.md), the MIT
  license covers its code and docs, not Median XL content. This experiment uses only its tools and no Median asset.
  The bundled StormLib and CascLib are MIT (Ladislav Zezula). Any file that copies MXL code keeps the MIT notice.
- **ds1-hd-compiler:** readers on branch `claude/ds1-hd-compiler-orchestration-84b66c` at `f02a041e`
  (`compiler/legacy/{ds1,dt1,tables,resolver,inventory}.py`, synthetic fixtures only). Main holds only the scaffold.
- **Donor (HD):** MXL `walls_sprite.DONOR` = D2R's `data/hd/env/model/global/prop/objects/wood/wood_burning06.model`
  (one mesh, AlphaThresholdMaterial) and its LODs, plus D2R's `data/hd/model_lod_desc.bin`, both from D2R 93847 CASC.
  Biome: D2R `act4_fort` (`--biome act4_fort`; without the flag `--act 4` defaults to `act4_mesa`).
- **Retired pipeline:** the ADR 0005 generator and painter (#942/#965, #1030) stay out of the build. Nothing here imports them.

## Output policy

Generated files (the extracted DS1/DT1, the scene JSON, models, textures, the merged `model_lod_desc.bin` and atlases)
live in a local work folder outside Git and are copied into the named slot's installed mod. They are never committed,
pushed or uploaded. Screenshots follow the same rule (AGENTS.md). #2321 commits only the table rows (`files/data`) and
its lane note, plus a recorded command line that rebuilds the outputs from the hashed inputs.

## Wiring for the test level

The live Dclone encounter on level 145 (Cartographer arena, `docs/cartographer/contracts.md`) is left alone. The test
uses a new level of its own:

- **`levels.txt`:** new row Id **170** (max Id on the base is 169; #2321 rechecks it). Copy PD2 137's values from the
  table above into PD2R's D2R-schema columns: `MonLvl*` names differ from PD2's `MonLvl1..3`, and `*StringName` is
  D2R's. Act 4, Pal 3, LevelType 26, DrlgType 2, 47x23, OffsetX/Y 3000/1300, no warps, no waypoint, MonDen 0,
  NumMon 0, LevelName = the existing "The Pandemonium Fortress" string.
- **`lvlprest.txt`:** new row Def **1095** (max on the base is 1094), LevelId 170, the PD2 flags above, Dt1Mask 127,
  File1 `pd2r25d/expansion/map/uberdiablolvl.ds1`.
- **`lvltypes.txt`:** unchanged (row 26).
- **Paths, all lower-case.** D2R keeps lvlprest cells in mixed case (`Act4/Fort/Fortress.ds1`) but its scene is
  `data/hd/env/preset/act4/fort/fortress.json`, so the scene key is the lower-cased DS1 path. Writing every part in
  lower case removes any doubt:
  - DS1: `data/global/tiles/pd2r25d/expansion/map/uberdiablolvl.ds1`
  - HD scene: `data/hd/env/preset/pd2r25d/expansion/map/uberdiablolvl.json`, with its models next to it. Set it through
    `sprite_scene.py --name pd2r25d/expansion/map/uberdiablolvl.ds1`.
  - The `pd2r25d/` prefix follows MXL `ds1_paths.py`. D2R's CASC has no such path, so D2R loads the mod's file.
    Rollback is one folder plus two table rows.
- **ForeGate gate (decide in #2321 before building).** MXL `ds1_paths.py` found that D2R reads a preset DS1 from its
  CASC whenever the CASC holds that path. If DT1 files behave the same way, PD2's `act4/fort/foregate.dt1` override is
  ignored. Compare the DS1's ForeGate tile keys with D2R's `foregate.dt1` keys (MXL `dt1.py` or ds1-hd-compiler
  `dt1.py`). If they are all present, keep D2R's file. If not, install PD2's copy at
  `data/global/tiles/pd2r25d/act4/fort/foregate.dt1` and add one `lvltypes` row naming it (the only reason for a new type).

## Rectangle and coordinates

- The level is 47x23 tiles, PD2's own size (the DS1 is 48x24), at world tile (3000,1300) in the Act V world. No PD2R
  Act V level with a fixed offset lies within 50 tiles of it (checked on the base).
- Subtile = `Offset*5 + tile*5 + 2` (toolkit `knowledge/cheat-commands.md`), so `x = 15002 + 5*tileX` and
  `y = 6502 + 5*tileY`.
- HD scene units are 10 per tile (`hdX = tileX*10`, `hdZ = tileY*10`), so subtile = `Offset*5 + hd/2`.
- Centre tile (23,11) is subtile (15117, 6557).

## Objects and spawns

- **Original objects:** not yet listed. The DS1 is unread until gap 1 is fixed. #2321 lists them with ds1-hd-compiler
  `ds1.decode(...).objects` and runs MXL `ds1_remap.py --check` (pd2-only-levels records "monpreset past D2R").
- **Warp-only trial:** no monsters. MonDen 0 and NumMon 0 already stop random spawns. If `--check` reports any type-1
  or type-2 id that does not resolve, or any Dclone unit, the installed copy gets an empty object list (lossless
  ds1-hd-compiler decode/encode; tile layers stay byte-identical). This is the only conditional new code.
- **One owner for test spawns:** the #2322 game-check lane. It needs none. If one is ever needed, it is a
  `cheat monster` typed by that lane, never a DS1 object.
- **Encounter trial (later):** placements stay PD2R-owned: `arenaspots.txt` through `cartographer.arena.v1` and
  `plugin/common/placements.h`. Fight rules stay in `dclone_ai.cpp`. DS1 objects never spawn fight units.

## Frozen minimal manifest

- **Read-only inputs:** the hashed files above, the D2R donor LODs plus `model_lod_desc.bin`, and the biome `act4_fort`.
- **Committed by #2321:** `levels.txt` row 170, `lvlprest.txt` row 1095 and, only if the ForeGate gate needs it, one
  `lvltypes.txt` row. Nothing else in `files/data`.
- **Generated, local only:** `tiles/pd2r25d/expansion/map/uberdiablolvl.ds1` (plus PD2's foregate copy if the gate
  needs it); `hd/env/preset/pd2r25d/expansion/map/uberdiablolvl.json` and its models and textures; the merged
  `hd/model_lod_desc.bin`.
- **Build (1x, no upscaling):** `sprite_scene.py build <ds1> <OUT> --dt1 <the 7 in order> --act 4 --classic --biome act4_fort --name pd2r25d/expansion/map/uberdiablolvl.ds1`

## Warp and entry

- **Primary:** `cheat goto 170,15117,6557` (centre).
- **Fallback:** `cheat goto 170` (the level's entry). A DrlgType-2 level with no warp tile may have no usable entry,
  so the explicit form comes first.
- **How verified:** the rule and its formula are in toolkit `knowledge/cheat-commands.md` (`goto <level>[,<x>[,<y>]]`,
  with the worked example for level 144), and repo game checks use `cheat goto` (`docs/agents/game-check.md`).
  `docs/console-commands.md` does not list it. The first live proof on level 170 is #2322.
- The level has no warps and no waypoint, so `goto` is the only way in during the rendering trial.

## Two trials

- **#2322, warp-only rendering trial:** level 170 only, 1x art, `cheat goto`, named slot, no monsters, no Dclone
  logic, and not reachable in normal play. It checks the HD and legacy draw and walks the walls for collision. A no-go
  records the failure and goes to #2331.
- **Later, normal-key encounter trial:** entry through the existing uber route (`uber_entry.cpp`, binding `dclone`)
  onto an original layout, with spots re-anchored in `arenaspots.txt` and fight rules unchanged. It starts only after
  #2322 passes and normal Dclone entry is proven (handoff step 3).

## Contracts (by reference)

`docs/cartographer/contracts.md` (placements, levels 145-151, arena spots), ADR 0006,
`files/data/global/excel/d2rloader/cartographer/arenaspots.txt` and `docs/research/maps/uber-arenas.md`. This note
changes none of them.

## Reuse map (tool to step), with what was tried

| Step | Tool | Use | Tried here |
|---|---|---|---|
| Extract the DS1 and PD2 ForeGate from the MPQs | MXL `mpq_extract.py --any-mpq --src <mpq> --out <dir>` | direct | **FAIL, gap 1:** `StormLib library not found`. No `build/StormLib`, and the `third_party/StormLib` submodule is empty. Fix with no new code: build StormLib with MXL `tools/build_native.ps1 -Source <StormLib src>` and set `MXL_NATIVE_DIR` |
| D2R baseline extract with `filelist.txt` and palette | MXL `casc_extract.py` (CascLib; toolkit `build/CascLib/Release/CascLib.dll` exists) | direct | not run. Needed for gap 2 |
| Table rows | ds1-hd-compiler `tables.py` | direct | **PASS:** reads PD2 `Levels` 137 and `LvlTypes` 26 from the raw s14 files |
| Dt1Mask to libraries, cell candidates | ds1-hd-compiler `resolver.py` | direct | needs the DS1 (gap 1) |
| DS1 decode and object list | ds1-hd-compiler `ds1.py` (v18 verified, lossless) | direct | needs the DS1 |
| Object id check | MXL `ds1_remap.py --check <tiles> --mod <s14 excel> --d2r <D2R excel>` | direct | **PASS (smoke):** runs on PD2 s14 and D2R tables (D2R `act4/fort`: 1 file, 0 changes) |
| ForeGate key compare | MXL `dt1.py` or ds1-hd-compiler `dt1.py` | direct | needs PD2's DT1 |
| 1x HD scene | MXL `sprite_scene.py build` (draws through `walls_sprite.tile_mesh`, adds entries through `model_lod_desc`) | thin input adapter: env vars and folder layout only | **FAIL, gap 2:** fails before drawing. `maps_hd.Inputs.load` always reads `MXL2012_EXTRACT` (a `data/global/{excel,tiles}` tree) and `MXL2012_D2R_EXTRACT/filelist.txt`. With the toolkit cache: `FileNotFoundError ... 93847\filelist.txt`. Fix: point `MXL2012_EXTRACT` at a folder holding s14 `excel` and the extracted MPQ `tiles`, and `MXL2012_D2R_EXTRACT` at a full casc_extract. Donor LODs then come from that extract or `MXL_SLOT` |
| Structured HD walls | MXL `walls_scene.py` | not used | `--classic` does not need it |
| PD2-only path prefix | MXL `ds1_paths.py` | convention only | not run (its build is Median-specific) |
| 4x atlases | MXL `maps_upscale.py` | after a #2322 PASS (#2323+) | not run |
| Minimap rows | MXL `automap_rows.py --map` | later minimap trial | not run |
| Parity score | MXL `maps_audit.py` (needs MXL `hdkit` mapview) | later | not run |

**Gaps found:** (1) StormLib is missing for MPQ extraction, and (2) sprite_scene needs full extract trees even for an
on-disk DS1. Both close with builds, extracts and env vars, so no converter code is planned. The only new code allowed
is the conditional object clear above.

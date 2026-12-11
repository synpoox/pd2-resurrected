# 2.5D phase 2B: tile coverage and classic light

Notes for #2324 (part of #2319), 2026-11-29. Builds on the merged 1x proof (`phase0-dclone.md`, dc9ff53e). No game run here;
main routes the game check. Nothing generated from PD2 or Blizzard files is in Git.

## What changed

- `tools/pd2_25d_light.py` (new), with `tools/tests/test_pd2_25d_light.py`. `tools/pd2_25d_stage.py` is unchanged: the light
  step runs on a finished stage build, so it needs no call site there.
- `survey` counts a DS1's cells per wall orientation, floor, shadow and object, and gives each class its verdict.
- `light` copies a stage build and gives it the level's classic light, using MXL code only:
  - MXL `write_classic_biome` writes the levels.txt ambient (Intensity, Red, Green, Blue) and the player's light.
  - MXL `point_entity` adds one point light per stationary lamp of the original DS1.
- `verify` checks an overlay for depth order, fade (occlusion), black ground, normals, z-fighting and stock-file
  replacement.

## Gap closed (new code)

MXL `sprite_scene` lights a map from levels.txt only when the map is a table map (`handles_for` sets `h.ambient`, `h.lamps`,
`h.lit`). A `.ds1` file on disk goes through `MapHandle.from_file`, which sets none of them. So `write_classic_biome` gets
no ambient: the biome keeps its own light (act4_fort's day file, key 25, player 2125 at reach 1.333) and the map has no lamps.
The #2321 overlay had that light. `light` passes the PD2 row's ambient to the same MXL function and adds the lamps with
MXL's own finders (`scenery_lights`, `object_lights`, `light_monsters`, `lit_objects`).

MXL `object_lights` reads a classic `objects.txt` (column `Id`), so the "mod excel" must be PD2's s14 tables even for a D2R
fixture. D2R's own `objects.txt` has `*ID` and yields 0 lamps.

## Light translation (MXL LIGHT_RULE, classic factor f becomes f^2.2 in HD)

The light is scaled to D2R's own level on the same biome (`--stock-level`: act4_fort is level 103, act4_lava is 107):

| Classic | D2R native | UberDiabloLvl (PD2 137: 140, 255/255/255; stock 103: 140, white) |
|---|---|---|
| ambient Intensity x RGB | `global_key_light` colour (linear, brightest = 1). Power = the stock day file's key x (linear ambient / the stock level's linear ambient) | key (1, 1, 1), power 25 (stock act4_fort_day: 25) |
| ambient fill | the stock day file's `iblIntensity`, unscaled (D2R's dungeon biomes light the floor by it alone; at 0 the floor past the player's pool was black, #2944). Fog densities 0, LUT `env/lut/default.dds` | 0 (stock ibl is 0) |
| key light direction | the biome's; one that points up (`expansion_baallair`'s unused key) is turned to act4_fort's, down at 45 degrees (#2944) | act4_fort's |
| no specular light | `global_key_light` `specularContribution` 0. The player's lights keep theirs. This follows the #2342 rule (PR #2347): blacks stay black | 0 |
| player light | the stock day file's `playerUnitLightPower`, `DistanceScaler`, `Attenuation` | 2125, 1.333, 5.5 |
| lamp (objects.txt Lit0 / Lit1-2 with InitFn, or a light monster that never moves and cannot be killed) | `PointLightDefinitionComponent` in the stock form (D2R fortress.json fireplace): power 3500, attenuation 4, radius 2 x Light, height 6, colour linear | 22 lights: 18 red (255,100,100) Light 8/12, 3 warm (255,236,176) Light 19, 1 blue (100,100,255) Light 19 |

The scaling goes through MXL's own per-map override (`CLASSIC_LIGHT`, a `gain` plus the player values), so MXL
`write_classic_biome` still writes the files. The biome copy (`pd2r25d_<map>`) points all six time-of-day slots
at the one visual data file, so the light does not follow the day. That matches classic: Intensity > 0 is a fixed light.

A stock day file with no key light (act2_sewer under 171) would give a key of 0. Such a level takes the act4_fort scale
above for its own row instead (`REF_KEY`: 25 at 140 white). The light step fails when a key light is 0 or under a quarter
of that scale for its row (#2397).

**Why the rule changed (#2336 r1 check, FAIL).**
- Light format: stock D2R presets hold 2,373 `PointLightDefinitionComponent` lights (toolkit `d2r-data/93847`, 461
  presets). Their component and field set is the same as MXL `point_entity`'s, and the lights are read from the preset
  JSON, so the format was not the fault. A unit test now pins the lamp entity to the stock fields.
- Key light: MXL `LIGHT_RULE` (key 250 per linear unit, player 3500 at reach 4.5, lamps 2500 at attenuation 2) was tuned
  on Median's dark maps and judged in MXL's viewer. Here it gave a key 2.7 x stock's (66.8 against 25) for the same
  classic ambient that D2R itself lights at 25. That washed out the lamps: the lamp-to-key ratio was a quarter of stock's.
- Player pool: the reach was 3.4 x stock, so the pool spread past the screen and the floor looked flat.

**Restoring light after leaving the area.** All light lives in the level's own scene, biome and visual data file. They are
new paths, not CASC paths. `verify --d2r` checks that no output except the merged `model_lod_desc.bin` replaces a D2R file:
0 for all three overlays. Another level loads its own biome, so its light is unchanged. The legacy (classic) renderer reads
levels.txt row 170, which already has Intensity 140 and 255/255/255 (#2321).

## Tile coverage: supported and ignored

| Orientation | Verdict | Reason |
|---|---|---|
| 1-9 walls, 12 props, 14 trees | drawn | upright curtain on the cell's back edges (`walls_sprite.tile_mesh`), with D2R wall fade |
| 15 roofs | drawn | picture on a level plane at its roof height (`roof_mesh`). They fade in front of the player, as classic roofs do |
| 16-19 lower walls (cliffs, kerbs, ledges) | drawn | flat paint 0.02 over the black ground, under the floor art (`lower_mesh`), with no fade |
| 10, 11 specials | ignored | warp or door markers. Classic shows them only as triggers. MXL draws them only on `DOOR_MAPS` |
| 13 shadows (shadow layer) | ignored | classic blends them over the floor. D2R casts its own shadows from the models, and MXL draws none |
| hidden cells (bit 31) | ignored | classic never draws them (stage `drawn_only`, #2321) |
| animated floors | first frame only | MXL `floors()` draws the first tile of an animated key. The lava does not move |
| objects | not drawn | the stage clears them (`--clear-objects`, removed in #2416: the build now keeps every object). Their light still comes from the original DS1, so the lamps stand in HD only |

## Fixtures (independent of UberDiabloLvl)

Built locally with `pd2_25d_stage.py build --clear-objects` (removed in #2416), then `light`, `verify --d2r` and `survey`. They are under
`pd2r25d-stage/l2324-fixtures/` and are not installed.

| Fixture | Level row (ambient) | Holds | Verify |
|---|---|---|---|
| D2R `act4/fort/fortress.ds1` (33x25), act4 fort DT1s | PD2 103 (140, white) | walls 111, **roofs 53**, **lower walls 50 (o16 23, o17 22, o18 5: plaza ledges)**, 22 stationary lamps (torches and braziers, 1 blue, 2 red) | 117 meshes, 0 problems, 0 z-fight pairs |
| PD2 `expansion/map/lucionarena.ds1` (50x50), 15 lava, mesa and PD2assets DT1s | PD2 188 (180, 255/240/240: key (1, 0.8751, 0.8751), power 4.88 on stock 107's act4_lava) | **lower walls 81 (o16 30, o17 24, o18 3, o19 24: the cliff rim)**, 25 lava floor cells (3 animated), **51 thin crack overlays** (floor layer 1, `hellcaves_obj.dt1`), 1 special (o10, ignored), 0 lamps | 26 meshes, 0 problems |
| PD2 `UberDiabloLvl.ds1`, the installed candidate | PD2 137 (140, white) | walls 33, lower walls 38 (mesa cliff), 22 lamps, no roofs | 25 meshes, 0 problems |

Shadows: none of the three has a shadow cell. D2R `expansion/town/townwest.ds1` has 289, all ignored as above.

## Verify results (all three overlays)

- **Depth:** lower walls lie at 0.02, floor art at 0.04 plus 0.01 per floor layer (Lucion's crack layer at 0.05), and
  skirts at 0.06. Roofs lie above the floor. Upright layers in one cell step 0.03 apart (`LAYER_GAP`).
- **Occlusion:** walls, props and roofs carry D2R's wall-transparency component. Lower walls and floor art do not.
- **Black voids:** each biome's terrain layers use MXL's black ground textures. Cells without a floor show black.
- **Normals:** every vertex normal is unit length and points up (MXL `--light up`). No face turns away from the camera.
  All flat pieces face straight up.
- **Entity ids:** unique. Lamp ids start past the scene's highest id, because MXL `count_ids` leaves its own `mxt_`/`mxc_`
  ids out of the used set, and reusing it gave duplicates (review of 7b59ddda).
- **Z-fighting:** no two flat pieces (lower wall, roof, floor chunk) share a position. Upright layers are offset as above.
- **Cliff (#2322 r1 to r2):** the missing cliff in r1 came from the hidden void painted over it. The r2 check shows the cliff at
  the SW edge and the south tip. Flat paint is enough at 1x.

## Lucion rim (PR #1030) comparison

The #1030 HD preset came from the retired converter and had no lava rim. A hand-added `lavaglow` rim did not render. Here
the rim is the map's own classic art: all 81 lower-wall cells, all 25 lava floor cells and all 51 crack overlays resolve and
are drawn (stage audit and verify, 0 problems). This is a data-level comparison, not a game check. Lucion's arena stays
unqualified until a game check of this fixture. Expect two differences:
- the lava is the first frame, so it does not animate;
- it is lit only by the ambient (key 0.8751 red-white tint), with no glow of its own, as in classic.

## Gaps

- **Light calibration:** the light is scaled to D2R's stock light, not compared with PD2 frames. Lamp power is the one
  stock act4_fort lamp's. Whether it shows at a classic Light radius of 8-12 is the r2 game check's question.
- **HD-only lamps:** lamps from cleared objects light HD only. Legacy mode shows no torch light there.
- **Animated floors:** they are static.
- **Fixture coverage:** only UberDiabloLvl is installed. The roof fixture (fortress) and the lava fixture (Lucion) are
  built and verified offline only.

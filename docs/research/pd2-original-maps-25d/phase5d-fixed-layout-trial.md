# Phase 5d: Cartographer fixed_layout trial (#2326)

Trial of Cartographer's `fixed_layout` route (d2r-tools#594) with PD2's Ruined Cistern (PD2 levels 174, lvlprest 1128).

**Never install the #2329 or #2330 (`phase5c-unique.md`) overlays together with this trial.** They replace
`levels.txt`/`lvlprest.txt` and reuse Ids 171+, so the trial's rows are dropped and its route points at their level.

## Committed rows

- Selector stat `cartographer_map_fixed_layout` (property `map-fixed-layout`), routed by statroutes `fixed_layout` to level 171.
- levels 171 `PD2R25D RuinedCistern`: PD2's layout, light and monster columns (MonDen 1800/1800/1980, 8 Cistern types).
- lvlprest 1096: `File1 pd2r25d/ruinedcistern.ds1`. The DS1 is **not shipped**. Cartographer's load check refuses the
  route without it and keeps the map, and the pinned 0.1.3 has no `fixed_layout` handler, so 171 is never opened then.
- cubemain: m21 + El (`useitem`) adds the selector stat and keeps the map's affixes and tier.

## Overlay (test only, never committed)

- `tools/pd2_25d_stage.py build --name pd2r25d/ruinedcistern.ds1 --act 2 --biome act2_sewer --clear-objects` (`--clear-objects` removed in #2416; the Cistern DS1s now keep PD2's objects), with
  PD2's 11 row-13 DT1s in PD2 order.
- PD2's `PD2assets/NEW_chamb.dt1` and `oasisWalkable.dt1`, and PD2's lvltypes row 13, go into the installed
  `lvltypes.txt` only.

## Cartographer

The d2r-tools#594 head `40daf78204b93b76b604c9a00fe8360ac2e4e8bb` was built with `tools/build.ps1 -Plugin cartographer`.
The DLL's sha256 is `67DE736C4358C950CA226E90D8075CB637A32326057D358CC6BAAA245C5F2539`. Install it with
`install.ps1 -Game <slot> -Data . -NoValidate -Cartographer <dll>`. The "through level N (fixed layout)" line needs
`CARTOGRAPHER_DEBUG_LOGS=1`.

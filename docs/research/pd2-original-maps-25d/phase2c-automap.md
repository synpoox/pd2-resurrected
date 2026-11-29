# 2.5D phase 2C: automap of the fixed Dclone level

Lane notes for #2325 (part of #2319), 2026-11-29. Level 170 `PD2R25D UberDiabloLvl` (see `phase0-dclone.md`). No game
run here; the game check is routed by main. Nothing generated is in Git.

## Result

**No automap row can be added for level 170 without changing the Pandemonium Fortress (level 103).** The level keeps
D2R's own automap behaviour: nothing is revealed up front, no picture is drawn, and its tiles draw no line, exactly as
the stock fortress tiles do. No table changes (no `files/data/global/excel/automap.txt`).

| Input | Value |
|---|---|
| Installed DS1 | `pd2r-25d-stage/uberdiablolvl-1x-r2/.../uberdiablolvl.ds1` (`--clear-objects` copy of PD2's, #2321) |
| Level type | 26 `Act 4 - Town`, automap block `4 Town`: 19 rows, all `fl` style 12 (mesa stairs) |
| Drawn tiles | 253: 182 floors, 33 walls (14 keys, style 3, `act4/fort/foregate.dt1`), 38 lower walls (style 10, `act4/mesa/inv_wall.dt1`) |
| Keys with a row | 0. Every wall and lower-wall key is also drawn by D2R's `act4/fort/fortress.ds1` |
| Rows added | 0 (MXL `automap_rows.py`: every key is in a stock tile set of the type and on a stock map of it) |
| Collision | 3,720 walkable subtiles: one area of 3,563 plus five closed pockets (25-35). 72 boundary tiles, 0 with a line |
| Markers | 0 in PD2's DS1 (its 47 objects have objects.txt `AutoMap` 0, the waypoint included), 0 in the installed copy |
| Layer | 98, shared with level 131 (Throne of Destruction) at (3000,1000) 40x52; no overlap with (3000,1300) 47x23 |
| Checks | cels 0..1498, no duplicate rows or lines, no misaligned row, no line on an open tile: pass |

## Why the fortress blocks it (D2R 93847/95032, Ghidra)

- The per-tile automap add (`0xd5160`) looks up every revealed tile through `0x32bdf0` by the level's type, with no level
  check. Orientations above 15 (lower walls) are drawn too, 0x18 lower. A `4 Town` row for a fortress key would draw on
  level 103 as well, over its town picture (duplicate lines).
- The town picture (`AutoMapAddTown`, `0xd22f0`) is hard-coded to level ids 40, 103 and 109; any other id asserts and
  returns. Level 170 gets no picture: the "no full-map image" condition holds without any data.
- Level types are fixed at 36 for the automap (`knowledge/engine-limits.md`), so the level cannot get a block of its own.

## Tool

`tools/pd2_25d_automap.py build` stages the PD2R tables and the installed DS1 the way MXL reads them, runs MXL
`automap_rows.py` unchanged (its stock check fails the build if a stock level would change), and checks the result on
the DS1's own tiles and DT1 flags (cels, duplicates, alignment, layer, collision, markers; the list is in its
docstring). Fixtures: `tools/tests/test_pd2_25d_automap.py` (custom wall rows, cel and layer ranges, alignment,
connectivity, collision boundaries, duplicate lines).

Gap against MXL (why new code): MXL has no check of alignment, collision boundaries, layers or duplicate lines, and its
map list and renderer read Median's tree; `automap_rows.py --map` is reused as it is.

```
py -3 tools/pd2_25d_automap.py build --mxl <mxl2012-d2r-71a8403> --ds1 <stage>/uberdiablolvl-1x-r2/data/global/tiles/pd2r25d/expansion/map/uberdiablolvl.ds1
  --source-ds1 <pd2-data>/s14-alliance/extract/pd2maps/data/global/tiles/expansion/map/UberDiabloLvl.ds1
  --name pd2r25d/expansion/map/uberdiablolvl.ds1 --level 170 --excel files/data/global/excel --d2r <d2r-extract>
  --out <stage>/uberdiablolvl-automap
```

The run's `manifest.json` and `automap_plan.json` are in `pd2r-25d-stage/uberdiablolvl-automap` (nothing to install).
The D2R extract needed the automap art (`data/global/ui/automap`, `data/hd/global/ui/automap`, 49 files), read from the
game's CASC.

## Ways to readable walls (not done here)

1. **PD2R-owned wall keys.** Copy the 14 wall and 8 lower-wall tiles into a new DT1 under keys no stock map uses, add it
   as `lvltypes` row 26 File 8, set level 170's `Dt1Mask` to 255 (level 103 keeps 127, so it never loads it), remap the
   installed DS1's cells, and add `4 Town` rows for the new keys only. The HD scene build must take the new DT1. This
   touches the stage tool and the DS1 writes (#2323's files).
2. **Plugin.** Answer the `0x32bdf0` lookup for level 170 from rows of its own (by signature). Engine work.
3. **Accept shared rows.** `4 Town` wall rows would also draw lines over the Pandemonium Fortress's picture. Owner call.

## In-game proof for the check (main routes it)

- Initial reveal: entering 170 (`cheat goto 170,15117,6557`) reveals nothing up front and draws no Pandemonium picture; walking the plateau still draws no wall line (no row).
- HD and legacy minimap: both empty of walls along the plateau and the gate (as the stock fortress tiles); no crash.
- Leave and re-entry: the map memory of Layer 98 survives a town trip; Throne of Destruction's map does not show in 170.
- Ordinary area: the Pandemonium Fortress (103) minimap is unchanged.

## Rollback

Nothing installed. Delete the tool, its test and this note.

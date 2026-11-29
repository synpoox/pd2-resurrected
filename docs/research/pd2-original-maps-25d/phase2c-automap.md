# 2.5D phase 2C: automap of the fixed Dclone level

Lane notes for #2325 (part of #2319), 2026-11-29. They cover level 170 `PD2R25D UberDiabloLvl` (see `phase0-dclone.md`).
No game was run here; main routes the game check. Nothing generated is in Git.

## Problem

Level 170 uses level type 26 `Act 4 - Town`, the same as the Pandemonium Fortress (103). D2R matches automap.txt rows to
its 36 built-in level types and looks each revealed tile up by its level's type, with no level check (Ghidra: the room
reveal `0xd6550`, called from `AutoMapUpdate` `0xd4310` and `0xd2240`, adds every tile through `0xd5160`, which calls
`0x32bdf0`). The `4 Town` block has 19 rows, all `fl` style 12 (mesa stairs). Level 170 draws 57 keys: 42
of them, including every wall and lower-wall key, are also drawn by D2R's `act4/fort/fortress.ds1` (level 103's only
preset). A `4 Town` row on any of those would also draw on level 103, on top of its town picture.

The town picture (`AutoMapAddTown`, `0xd22f0`) is hard-coded to level ids 40, 103 and 109; any other id asserts and
returns. Level 170 gets no picture.

## What does not work (fix cycle 2)

The first fix (game check of 96412083) moved level 170's tiles to new keys in a PD2R DT1 listed as lvltypes row 26
File 8. It failed:

- **Start-up crash without the overlay.** D2R opens every DT1 that lvltypes names while it loads the tables, before
  any level is built: a missing one asserts `hnd->IsValid()` (D2CMP `TileProjects.cpp:133`) and then reads null. The DT1
  was generated, not shipped. `CommittedTableTests.test_every_lvltypes_dt1_ships_or_is_d2rs` now fails any lvltypes
  File that neither ships under `files/data/global/tiles` nor is in D2R's own lvltypes.
- **Its own level type is not possible in data.** A lvltypes row past 35 gets no automap block (`knowledge/engine-limits.md`:
  AutoMap rows match 36 built-in names, and `0x32bdf0` indexes a 36-entry array unchecked). The act tile loader
  (`0x86bc0`) also walks only types 0-35. Every type 1-35 has stock levels, and changing one's file list changes those
  levels' tile sets, so row 26 and every other stock row stay as D2R has them.

`BC_ASSERT: totalTiles == foundTiles` (D2Client `automap.cpp:671`) seen on the first Act 4 entry is not from this
change: it is raised in the automap art loader (`0xd4570`), which counts the cels of a tile-sheet set and compares
the count with the other graphics mode's. The same assert is in the loader logs of Slot2, Slot3 and lane 1562
(2026-11-21), installs without any of this work.

## Fix: rows only on level 170's own keys

No lvltypes or lvlprest change, no remap and no extra DT1. Of the 15 keys of level 170 that no stock `4 Town` map draws, the 6
that `4 Mesa` has a row for (the same `act4/mesa/floor.dt1` tiles, D2R's own cels) get those rows: `fl 11`
sequences 1, 5, 7, 9 and `fl 15` sequences 19, 20. MXL's `automap_rows.py`, run as it is, adds no wall row, because every
wall key is a stock key.

| Check | Result |
|---|---|
| D2R maps of `4 Town` | `fortress.ds1`: 252 keys, all with the same lookup as before (MXL stock check and `stock_changes`) |
| Drawn on level 170 | 33 floor cells (6 keys) |
| Not drawn | every wall and lower-wall key (42 shared keys), fortress floors (style 1), mesa styles 16/17, cliffs |
| Collision | 3,720 walkable subtiles; 72 boundary tiles, none with a line (no wall rows) |
| Cels, duplicates | 0..1498, no overlapping rows, no stacked lines |
| Layer | 98, shared with level 131 (3000,1000 40x52); no overlap with (3000,1300 47x23) |
| Markers | 0 in PD2's DS1 (its objects have objects.txt `AutoMap` 0, the waypoint included), 0 in the installed copy |

What is left for walls: a per-level lookup (a plugin hook on `0x32bdf0` that answers level 170's rows) or a shipped DT1
on a level type no stock level uses. Neither is a data-only change.

## Build

```
py -3 tools/pd2_25d_automap.py build --mxl <mxl2012-d2r-71a8403>
  --ds1 <stage>/uberdiablolvl-1x-r2/data/global/tiles/pd2r25d/expansion/map/uberdiablolvl.ds1
  --source-ds1 <pd2-data>/s14-alliance/extract/pd2maps/data/global/tiles/expansion/map/UberDiabloLvl.ds1
  --name pd2r25d/expansion/map/uberdiablolvl.ds1 --level 170 --borrow "4 Mesa"
  --excel files/data/global/excel --d2r <d2r-extract> --out <stage>/uberdiablolvl-automap
```

Output and manifest: `pd2r-25d-stage/uberdiablolvl-automap`. Its `automap.txt` equals files/data's; there are no tile
files. The D2R extract needed the automap art (`data/global/ui/automap`, `data/hd/global/ui/automap`, 49 files), read
from the game's CASC. A later DS1 of level 170 (#2323's 4x) must go through this tool again.

## In-game proof (main routes it)

1. Install without any overlay: the game reaches the menu. Enter the Pandemonium Fortress: its minimap is the stock
   picture, with no extra lines.
2. Copy the 1x overlay (`uberdiablolvl-1x-r2`), then `cheat goto 170,15117,6557`. On arrival, nothing is revealed
   beyond the player's surroundings and there is no Pandemonium picture. Walking over the mesa ledge reveals a few floor
   cels (HD and legacy minimap, Tab). No wall lines are expected.
3. Leave by town portal and come back: the explored part is still there, and the Throne of Destruction's map does not
   show.
4. Pandemonium Fortress spot check after visiting 170: its minimap is unchanged.

## Rollback

Revert `files/data/global/excel/automap.txt`.

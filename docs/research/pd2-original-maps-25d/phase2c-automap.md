# 2.5D phase 2C: automap of the fixed Dclone level

Lane notes for #2325 (part of #2319), 2026-11-29. They cover level 170 `PD2R25D UberDiabloLvl` (see `phase0-dclone.md`).
No game was run here; main routes the game check. Nothing generated is in Git.

## Problem

Level 170 uses level type 26 `Act 4 - Town`, the same as the Pandemonium Fortress (103). D2R matches automap.txt rows to
its 36 built-in level types and looks each revealed tile up by its level's type, with no level check (Ghidra: the tile
add `0xd5160` calls `0x32bdf0`). The `4 Town` block has 19 rows, all `fl` style 12 (mesa stairs). Every wall and
lower-wall key of level 170, and most of its floor keys, are also drawn by D2R's `act4/fort/fortress.ds1`. So a `4 Town`
row for any of them would also draw on level 103, on top of its town picture. Unchanged, level 170 draws nothing.

The town picture (`AutoMapAddTown`, `0xd22f0`) is hard-coded to level ids 40, 103 and 109; any other id asserts and
returns. Level 170 gets no picture. A new level type cannot have an automap block (`knowledge/engine-limits.md`: 36
types).

## Fix: PD2R-owned keys in type 26

- `lvltypes` row 26 gets File 8 `pd2r25d/act4/uberdiablolvl.dt1`. `lvlprest` 1095 (level 170) gets `Dt1Mask` 255.
  Level 103's row 797 keeps 127, so it never loads File 8. The type, its other files and #2324's per-level lighting are
  unchanged.
- That DT1 (local, generated) holds copies of the moved tiles under a new main index (style): 3 -> 63, 11 -> 62,
  15 -> 61. Those are the highest indexes no type-26 DT1 uses. Tile data, collision flags and rarities are byte-identical
  (26 of 26 tiles checked). The installed DS1 (local) has the same cells with those styles moved. Hidden bits,
  sequences and every other field are kept, and the tool checks that the tiles match one for one.
- Moved keys: every wall key (MXL `automap_rows.py` gives each a row, since no stock tile set or stock map has the new
  key), except `wl 3 0` at (20, 12). That wall piece has no blocked subtile, so a line there would mark a wall you can
  walk through. Also moved: every floor key that `4 Mesa` has a row for (same `act4/mesa/floor.dt1` tiles, D2R's own
  cels).
- Rows: 13 wall rows (MXL; template cels 20-25 of `1 Catacombs`, see below) and 10 floor rows (`4 Mesa`'s), appended to
  D2R's table as `files/data/global/excel/automap.txt`. D2R's 19 `4 Town` rows are untouched.

| Check | Result |
|---|---|
| D2R maps of `4 Town` | `fortress.ds1`: 252 keys, all with the same lookup as before (MXL stock check and `stock_changes`) |
| Drawn on level 170 | 50 floor cels, 33 wall cels (wl 10, wr 10, wbr 9, wtlr 1, wtr 1, wbl 1) |
| Not drawn | fortress floors (style 1, no stock row anywhere), mesa styles 16/17 and cliffs `ld/rd/fd` 10 (no `4 Mesa` row: D2R draws none either) |
| Collision | 3,720 walkable subtiles: one area of 3,563 plus five closed pockets. 72 boundary tiles, 28 with a line, 0 lines on open tiles |
| Cels, duplicates, alignment | 0..1498, no overlapping rows, no stacked lines, each wall row on its code's template cel |
| Layer | 98, shared with level 131 (3000,1000 40x52); no overlap with (3000,1300 47x23) |
| Markers | 0 in PD2's DS1 (its objects have objects.txt `AutoMap` 0, the waypoint included), 0 in the installed copy |
| Determinism | two builds give the same manifest byte for byte |

Gaps against MXL (why there is new code): MXL adds rows for wall codes only, so floors come from `--borrow`. MXL has no
key remap and no alignment, collision, layer or duplicate-line checks, and its map list reads Median's tree. `automap_rows.py --map` runs
unchanged. One more change: `4 Town` reads dim in legacy (ink ratio 0.50), so MXL picks bright copies (cels 1176-1181)
that need its `automap_art.py` sheets. The tool keeps MXL's template cels instead. Legacy walls are thinner than HD ones;
no art files are shipped.

## Build

```
py -3 tools/pd2_25d_automap.py build --mxl <mxl2012-d2r-71a8403> --dhc <ds1-hd-compiler worktree>
  --ds1 <stage>/uberdiablolvl-1x-r2/data/global/tiles/pd2r25d/expansion/map/uberdiablolvl.ds1
  --source-ds1 <pd2-data>/s14-alliance/extract/pd2maps/data/global/tiles/expansion/map/UberDiabloLvl.ds1
  --name pd2r25d/expansion/map/uberdiablolvl.ds1 --dt1 pd2r25d/act4/uberdiablolvl.dt1 --level 170 --borrow "4 Mesa"
  --excel files/data/global/excel --d2r <d2r-extract> --out <stage>/uberdiablolvl-automap
```

Output and manifest: `pd2r-25d-stage/uberdiablolvl-automap`. `data/global/tiles/` holds the remapped DS1 and the new DT1,
and `data/global/excel/automap.txt` equals files/data's. The D2R extract needed the automap art
(`data/global/ui/automap`, `data/hd/global/ui/automap`, 49 files), read from the game's CASC. A later DS1 build (#2323's
4x) must go through this tool again, or level 170 loses its rows.

**Missing DT1 risk.** A slot without the overlay still has File 8 listed. Level 103 does not load it (mask 127), but
the game check confirms that.

## In-game proof (main routes it)

1. Before the overlay (files/data only): enter the Pandemonium Fortress. It loads and its minimap is the stock picture.
2. With the overlay: `cheat goto 170,15117,6557`. On arrival, nothing is revealed beyond the player's surroundings and
   there is no Pandemonium picture. Walking reveals mesa floor cels and the gate walls (HD and legacy minimap, Tab).
3. Leave by town portal and come back: the explored part is still there, nothing new is revealed, and the Throne of
   Destruction's map does not show.
4. Pandemonium Fortress spot check after visiting 170: its minimap is unchanged, with no extra wall lines on the picture.

## Rollback

Revert `automap.txt`, lvltypes row 26 File 8 and lvlprest 1095 `Dt1Mask`, then reinstall the 1x DS1.

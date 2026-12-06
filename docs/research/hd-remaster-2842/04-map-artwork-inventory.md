# 04 Map artwork inventory (#2842)

Planning input for #2842 (HD remaster of every native PD2 map with image generation). Everything below is measured
unless it is labelled ESTIMATE. Measured on `origin/next` `9a4628fe`, 2026-12-05, read-only: no build, no GPU, no game.

- Script and data (outside the repo): the local research folder `inventory/`.
  `py -3 -B inventory.py scan` (about 40 s) then `py -3 -B inventory.py report` (about 10 s) rebuild every TSV and
  `summary.json`. `make_doc.py` fills this doc's tables from the TSVs.
- Level ids: "PD2R id" is the id in this repo's `files/data` tables; "PD2 id" is the id in PD2 season 14's `Levels.txt`
  (mapping: `merge/ids-levels.tsv`).
- "Picture" means one tile image as the game draws it (pixels under the level's act palette). "M px" is million pixels.

## 1. Headline numbers

| What | Number |
| --- | --- |
| Levels the 2.5D pipeline builds | 62 (PD2R ids 170-231) |
| Layouts (DS1 files) | 132, equal to the expected 132 |
| PD2 map levels in the tracker ("X/74") | 74 (PD2 ids 137-210, 144 DS1); 12 levels and 12 DS1 are cut or not yet |
| DT1 files the 62 levels load | 366 (207 stock Blizzard, 159 PD2-only); tiles are drawn from 332 (180 stock, 152 PD2-only) |
| Tiles present in those DT1s | 33,160 (32,984 with a picture; 226.3 M opaque px) |
| Tiles the 132 layouts draw | 13,625 (41% of present); 2,027,589 placements |
| Unique pictures drawn | 13,058 (8,304 stock art, 4,754 PD2 art); 104.3 M opaque px at 1x, 1,668.8 M at 4x |
| Unique after exact recolours are merged | 12,442 |
| Unique after near-duplicates are merged (ESTIMATE, heuristic) | 10,580 (85.4 M px at 1x) |
| PD2 pictures with no stock look-alike (ESTIMATE, heuristic) | 2,106 (16.1 M px at 1x) |
| Art families (levels joined by shared pictures) | 42 (12 with more than one level) |
| Tileset kits (stock folder, PD2 recolour of one, PD2 new art) | 66 |
| Atlas textures the pipeline makes today at 4x | 1,091 (697 distinct; the installed build has 697) |

## 2. Method and cross-checks

The script adds no DT1 or DS1 reader. It calls the repo's own enumeration (`tools/pd2_25d_install.py` `maps()`) and the
same tile pick the stage uses (`tools/pd2_25d_stage.py` on top of MXL `sprite_scene.py`, `dt1.py`, `dt1_pixels.py`),
then hashes each tile picture:

- `index`: the palette-index image. `rgba`: the image under the level's act palette (this is "unique pictures").
- `canon`: the index image up to a one-to-one swap of palette indices (a pure recolour). `mask`: the alpha shape.
- `look`: a 144-comparison gradient hash on a 9x9 grid of box means over opaque pixels only. Near-duplicate means the
  same mask and a look that differs in under 10% of its informative comparisons. This is a heuristic.

Cross-checks against what the pipeline really built (shared cache, read only):

| Check | Result |
| --- | --- |
| Floor tile set per layout, script against the cache's newest export | 132 of 132 equal |
| Wall tile set per (layout, DT1 group) | 935 of 935 equal |
| Distinct 4x atlas band textures against the installed tree `229ef103e26b8aa7c00a3249` | 697 against 697 `_alb` files. Floor 141 against 141. Wall 556 against 555, and the tree has one extra `black_alb`, so the totals agree by chance: the script is one wall atlas high (it compares tile sets and group names, the pipeline compares bytes) |
| Issue text "jungle1 = 398 floor tiles across two atlas bands" | Confirmed: 398 floor keys, 2048x4096 at 1x, 8192x16384 at 4x, cut into 2 bands of 8192 |

## 3. Levels and layouts

The tracker's 74 is PD2 levels 137-210: 74 levels with 144 DS1 files. The pipeline builds 62 levels with 132 DS1.
The whole difference is the 12 levels below, one DS1 each (74 - 12 = 62, 144 - 12 = 132). No built level has a
different DS1 count than PD2. The retired Cartographer slots (PD2R ids 138-169) are cut and out of scope.

| PD2 id | PD2 name | DS1 | Why it is out |
| --- | --- | --- | --- |
| 153 | Monastery Map Basement | 1 | cut: PD2's map and uber levels (#1231) |
| 157 | Pvp Map | 1 | cut: PvP (#151) |
| 159 | Pvp Map 2 | 1 | cut: PvP (#151) |
| 166 | BR Arena | 1 | cut: PvP (#151) |
| 168 | Uber Ancients | 1 | cut: PD2's Uber Ancients (#153) |
| 173 | Butcher Event Map | 1 | cut: the Butcher's Lair (#152) |
| 185 | PD2 Pandemonium Finale | 1 | cut: PD2's map and uber levels (#1231) |
| 202 | Guild 1 | 1 | beta: guild halls (#151) |
| 203 | Guild 2 | 1 | beta: guild halls (#151) |
| 204 | Guild 3 | 1 | beta: guild halls (#151) |
| 205 | Guild 4 | 1 | beta: guild halls (#151) |
| 206 | Guild 5 | 1 | beta: guild halls (#151) |

One oddity: PD2R 192 (Westmarch) has `Files` = 3 in `lvlprest.txt`, but files 2 and 3 are the same
`shadowsofwestmarchv3.ds1`, so it has 2 layouts.

Per-level table (PD2R id, PD2 id; "Pal" is the act palette; "Tiles in loaded DT1s" counts tiles with a picture;
"Only this level" is unique pictures no other level draws):

| PD2R id | PD2 id | Name | LvlType (id, name) | Pal | DS1 layouts | Cells | DT1 loaded (PD2-only) | DT1 drawn from | Tiles in loaded DT1s | Tiles drawn | Unique pictures (PD2 art) | Only this level | Family |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 170 | 137 | PD2R25D UberDiabloLvl | 26 Act 4 - Town | 4 | 1: uberdiablolvl | 48x24 | 7 (0) | 3 | 486 | 68 | 68 (0) | 25 | F01 |
| 171 | 174 | PD2R25D RuinedCistern | 13 Act 2 - Sewer | 2 | 3: ruinedcistern;ruinedcisternv2;ruinedcisternv3 | 150x190 | 11 (2) | 9 | 717 | 233 | 227 (7) | 67 | F02 |
| 172 | 139 | Siege Map | 30 Act 5 - Siege | 5 | 2: siege1;siege2 | 200x200 | 11 (0) | 11 | 779 | 575 | 567 (0) | 225 | F03 |
| 173 | 141 | Sewers | 25 Act 3 - Sewer | 3 | 3: sewermap1;sewermap2;sewermap3 | 180x180 | 3 (0) | 3 | 139 | 115 | 115 (0) | 59 | F04 |
| 174 | 142 | Arcane | 19 Act 2 - Arcane | 2 | 2: arcanemap;arcanemap2 | 180x180 | 2 (0) | 2 | 83 | 77 | 76 (0) | 28 | F05 |
| 175 | 143 | Kurast | 22 Act 3 - Kurast | 3 | 3: kurastopenwide;kurastopenwide2;kurastopenwide3 | 151x151 | 14 (0) | 13 | 1178 | 611 | 587 (0) | 204 | F06 |
| 176 | 144 | River Of Blood | 22 Act 3 - Kurast | 3 | 4: riverofblood;riverofblood2;riverofblood3;riverofblood4 | 241x241 | 4 (0) | 4 | 281 | 185 | 185 (0) | 122 | F07 |
| 177 | 145 | Lava | 28 Act 4 - Lava | 4 | 3: lava1;lava3;lava5 | 250x250 | 11 (0) | 11 | 1282 | 771 | 745 (0) | 507 | F08 |
| 178 | 146 | Ice Map | 33 Act 5 - Ice Caves | 5 | 3: frozenriver1;frozenriver2;frozenriver3 | 200x200 | 1 (0) | 1 | 288 | 237 | 236 (0) | 65 | F09 |
| 179 | 147 | Desert Map | 13 Act 2 - Sewer | 2 | 1: market2 | 250x250 | 18 (0) | 16 | 1291 | 608 | 608 (0) | 302 | F02 |
| 180 | 148 | Jungle Map | 21 Act 3 - Jungle | 3 | 3: jungle1;jungle2;jungle3 | 251x251 | 9 (0) | 9 | 867 | 585 | 574 (0) | 96 | F10 |
| 181 | 149 | Fortress Map | 30 Act 5 - Siege | 5 | 3: fortress1;fortress2;fortress3 | 181x106 | 27 (0) | 18 | 1870 | 433 | 418 (2) | 61 | F11 |
| 182 | 150 | Throne Map | 34 Act 5 - Baal | 5 | 3: throne1;throne2;throne3 | 150x150 | 6 (1) | 5 | 542 | 177 | 177 (38) | 134 | F12 |
| 183 | 151 | Tomb Map | 17 Act 2 - Tomb | 2 | 4: tomb1;tomb2;tomb3;tomb4 | 250x250 | 11 (0) | 7 | 807 | 385 | 384 (0) | 346 | F13 |
| 184 | 154 | Graveyard Map | 2 Act 1 - Wilderness | 1 | 3: tristmap;tristmapv2;tristmapv3 | 191x241 | 27 (0) | 20 | 1457 | 857 | 855 (0) | 412 | F14 |
| 185 | 155 | Caldeum Map | 12 Act 2 - Town | 2 | 3: caldeum;caldeum2;caldeum3 | 180x160 | 15 (2) | 8 | 1003 | 346 | 346 (158) | 66 | F15 |
| 186 | 156 | Pandemonium Map | 27 Act 4 - Mesa | 4 | 3: pandemonium;pandemonium2;pandemonium3 | 180x180 | 13 (0) | 6 | 614 | 109 | 107 (0) | 53 | F16 |
| 187 | 158 | Spider Map | 24 Act 3 - Dungeon | 3 | 3: spider_dungeon1;spider_dungeon2;spider_dungeon3 | 250x250 | 2 (1) | 2 | 292 | 236 | 221 (66) | 187 | F17 |
| 188 | 160 | Frozen Forest Map | 31 Act 5 - Barricade | 5 | 3: frozenforestv1;frozenforestv2;frozenforestv3 | 150x150 | 28 (0) | 10 | 1852 | 251 | 250 (0) | 52 | F18 |
| 189 | 164 | Realm of Terror | 27 Act 4 - Mesa | 4 | 3: realmoftorment1;realmoftorment2;realmoftorment3 | 202x201 | 14 (1) | 11 | 698 | 350 | 350 (35) | 32 | F01 |
| 190 | 165 | Hole of Terror | 27 Act 4 - Mesa | 4 | 1: holeofterror | 68x92 | 14 (1) | 11 | 698 | 227 | 225 (33) | 15 | F01 |
| 191 | 167 | Library Map | 10 Act 1 - Catacombs | 1 | 3: library;library_v2;library_v3 | 125x125 | 18 (0) | 13 | 561 | 269 | 269 (0) | 128 | F19 |
| 192 | 169 | Westmarch Map | 36 36 | 5 | 2: shadowsofwestmarchv1;shadowsofwestmarchv3 | 160x150 | 21 (0) | 21 | 1485 | 588 | 588 (4) | 358 | F11 |
| 193 | 170 | Crypts Map | 3 Act 1 - Cave | 1 | 3: royalcrypts;royalcryptsv2;royalcryptsv3 | 150x150 | 14 (0) | 14 | 596 | 313 | 312 (0) | 175 | F20 |
| 194 | 171 | Sanctuary Of Sin Map | 28 Act 4 - Lava | 4 | 3: sanctuaryofsin;sanctuaryofsinv2;sanctuaryofsinv3 | 170x200 | 19 (5) | 17 | 2064 | 239 | 236 (41) | 62 | F21 |
| 195 | 172 | Black Abyss Map | 28 Act 4 - Lava | 4 | 1: blackabyss | 150x150 | 19 (5) | 6 | 2064 | 185 | 175 (0) | 21 | F08 |
| 196 | 175 | Ashen Plains Map | 37 37 | 5 | 3: ashenplains1;ashenplains2;ashenplains3 | 201x201 | 13 (13) | 13 | 563 | 331 | 329 (329) | 279 | F22 |
| 197 | 176 | Zhar Library | 15 Act 2 - Basement | 2 | 1: zharlibrary | 50x50 | 3 (1) | 3 | 244 | 53 | 52 (6) | 8 | F23 |
| 198 | 177 | Zhar Rivers | 34 Act 5 - Baal | 1 | 1: zharrivers | 170x200 | 20 (13) | 15 | 1872 | 260 | 260 (180) | 232 | F24 |
| 199 | 178 | Zhar Ice | 33 Act 5 - Ice Caves | 5 | 1: zharice | 149x149 | 6 (3) | 5 | 781 | 211 | 207 (34) | 29 | F09 |
| 200 | 179 | Zhar Kurast | 22 Act 3 - Kurast | 3 | 1: zharkurast | 150x150 | 21 (1) | 16 | 1724 | 476 | 469 (6) | 128 | F25 |
| 201 | 180 | Outer Void Map | 27 Act 4 - Mesa | 4 | 1: voideventmap | 201x201 | 14 (1) | 7 | 651 | 116 | 116 (37) | 1 | F01 |
| 202 | 181 | Hellcaves | 38 38 | 4 | 1: hellcaves | 151x151 | 15 (3) | 8 | 1722 | 332 | 332 (255) | 87 | F26 |
| 203 | 182 | Hellcave Fortress | 38 38 | 4 | 1: hellcavefortress | 151x76 | 15 (3) | 4 | 1722 | 316 | 315 (275) | 104 | F26 |
| 204 | 183 | Fallen Gardens | 34 Act 5 - Baal | 5 | 1: fallengardens | 151x151 | 7 (5) | 7 | 809 | 155 | 152 (64) | 104 | F27 |
| 205 | 184 | Diamond Gate | 27 Act 4 - Mesa | 4 | 1: diamondgates | 76x76 | 5 (2) | 4 | 319 | 66 | 66 (45) | 31 | F28 |
| 206 | 186 | Kanemith Outside | 39 39 | 5 | 1: dakenshar | 150x150 | 18 (6) | 18 | 1499 | 436 | 433 (111) | 128 | F03 |
| 207 | 187 | Kanemith Dungeon | 39 39 | 5 | 1: tombsofkanemith | 150x150 | 4 (1) | 4 | 777 | 259 | 258 (6) | 82 | F29 |
| 208 | 190 | Skovos Stronghold Map | 2 Act 1 - Wilderness | 1 | 2: skovosstrongholdv1;skovosstrongholdv2 | 180x150 | 27 (2) | 25 | 1378 | 533 | 519 (51) | 141 | F14 |
| 209 | 191 | Demon Road Map | 40 40 | 5 | 4: demonroad1;demonroad2;demonroad3;demonroad4 | 201x201 | 7 (7) | 6 | 718 | 383 | 350 (350) | 350 | F30 |
| 210 | 192 | Imperial Palace Map | 15 Act 2 - Basement | 2 | 1: imperial_palace | 150x150 | 6 (4) | 6 | 394 | 132 | 132 (118) | 121 | F31 |
| 211 | 193 | Halls of Torture Map | 41 42 | 5 | 3: torturehalls;torturehalls2;torturehalls3 | 150x150 | 4 (4) | 4 | 273 | 205 | 205 (204) | 197 | F32 |
| 212 | 194 | Imperial Boss Map | 17 Act 2 - Tomb | 2 | 1: imperialpalacebossroom | 26x26 | 8 (0) | 4 | 646 | 126 | 126 (0) | 92 | F33 |
| 213 | 195 | Ureh City Map | 22 Act 3 - Kurast | 3 | 1: urehcity | 175x175 | 11 (3) | 11 | 856 | 237 | 237 (87) | 88 | F34 |
| 214 | 196 | Nemyr Monastery Map | 22 Act 3 - Kurast | 3 | 1: nemyrmonastery | 33x33 | 5 (1) | 2 | 725 | 21 | 21 (20) | 18 | F35 |
| 215 | 197 | Djinns Domain Map | 42 Djinns Domain | 2 | 1: djinnsdomain | 125x125 | 13 (3) | 12 | 743 | 376 | 375 (145) | 14 | F05 |
| 216 | 198 | Djinns Domain Red Map | 42 Djinns Domain | 2 | 1: djinnsdomainred | 125x125 | 13 (3) | 13 | 743 | 422 | 421 (189) | 78 | F05 |
| 217 | 199 | Djinns Domain Boss Map | 42 Djinns Domain | 2 | 1: djinnsdomainboss | 20x20 | 13 (3) | 7 | 743 | 84 | 84 (36) | 15 | F05 |
| 218 | 200 | Na-Krul's Abyss Map | 43 Na-Krul's Abyss | 5 | 2: nakrulabyss1;nakrulabyss2 | 150x150 | 3 (3) | 3 | 194 | 173 | 170 (170) | 170 | F36 |
| 219 | 201 | Kyovoshad Map | 44 Borq S13 Map | 5 | 2: kyovoshad1;kyovoshad2 | 201x201 | 10 (9) | 10 | 670 | 374 | 346 (337) | 337 | F37 |
| 220 | 207 | Tomb Event Map | 18 Act 2 - Lair | 2 | 1: bitterdepths | 101x51 | 11 (2) | 11 | 573 | 162 | 162 (46) | 150 | F38 |
| 221 | 208 | Poisoned Well Map | 45 47 | 5 | 3: poisonedwell;poisonedwellv2;poisonedwellv3 | 150x150 | 9 (9) | 9 | 8154 | 659 | 468 (468) | 468 | F39 |
| 222 | 209 | Dark Temple Map | 46 48 | 5 | 3: darktemple;darktemplev2;darktemplev3 | 175x175 | 22 (22) | 19 | 1511 | 474 | 467 (466) | 466 | F40 |
| 223 | 210 | Descent Map | 47 49 | 5 | 4: descend;descend_2;descend_3;descend_4 | 150x150 | 28 (28) | 28 | 1823 | 868 | 864 (842) | 700 | F41 |
| 224 | 161 | Necropolis Jungle | 24 Act 3 - Dungeon | 3 | 1: necropolis_2 | 180x160 | 16 (0) | 15 | 1409 | 649 | 637 (0) | 19 | F10 |
| 225 | 162 | Necropolis Swamp | 24 Act 3 - Dungeon | 3 | 1: necropolis_1 | 180x160 | 16 (0) | 15 | 1409 | 454 | 448 (0) | 99 | F10 |
| 226 | 163 | Necropolis Void | 27 Act 4 - Mesa | 4 | 1: necropolis_3 | 151x151 | 14 (1) | 9 | 651 | 299 | 298 (37) | 0 | F01 |
| 227 | 188 | Lucion Arena | 38 38 | 4 | 1: lucionarena | 50x50 | 15 (3) | 4 | 1722 | 81 | 81 (69) | 0 | F26 |
| 228 | 189 | Lucion Vault | 22 Act 3 - Kurast | 3 | 1: lucionvault | 61x61 | 22 (2) | 9 | 1759 | 128 | 128 (15) | 38 | F42 |
| 229 | 138 | Mesa | 27 Act 4 - Mesa | 4 | 6: mesa1;mesa2;mesa3;mesa4;mesa5;mesa6 | 151x151 | 9 (0) | 8 | 387 | 281 | 279 (0) | 3 | F01 |
| 230 | 140 | Palace | 15 Act 2 - Basement | 2 | 6: palace1;palace2;palace3;palace4;palace5;palace6 | 151x151 | 3 (0) | 2 | 231 | 133 | 128 (0) | 84 | F23 |
| 231 | 152 | Monastery Map | 4 Act 1 - Crypt | 1 | 1: monastery | 191x241 | 21 (6) | 20 | 1338 | 573 | 546 (126) | 241 | F20 |

Per-layout detail (size, cells by class, atlas sizes, objects, shadows): `layouts.tsv`. DT1 list per layout:
`layout_dt1.tsv`.

## 4. DT1 files, and how stock tilesets are treated

366 DT1 files are loaded (lvltypes `File 1..32` filtered by each lvlprest `Dt1Mask`): 207 stock (read from the
player's D2R data) and 159 PD2-only (`files/data/global/tiles/PD2assets/`). Per-DT1 rows (tiles by class, opaque
pixels, animated tiles, tallest tile, levels, tiles drawn, closest stock folder): `dt1.tsv`.

Tiles present, by orientation class:

| Class (DT1 orientation) | Present | Unique pictures drawn | Drawn M px 1x |
| --- | --- | --- | --- |
| Floor (0) | 22,676 | 7,799 | 45.76 |
| Wall (1, 2, 5-9) | 5,512 | 3,441 | 38.53 |
| Corner right and left part (3, 4) | 870 | 455 | 4.94 |
| Special (10, 11) | 329 | 9 | 0.22 |
| Pillar or prop (12) | 889 | 503 | 3.49 |
| Shadow (13) | 1,136 | 0 (never drawn) | 0 |
| Tree (14) | 344 | 260 | 2.88 |
| Roof (15) | 734 | 406 | 1.61 |
| Lower wall (16-19) | 494 | 185 | 6.87 |
| Total | 33,160 (32,984 with a picture) | 13,058 | 104.30 |

Stock or PD2-only: 13,425 picture tiles are stock and 19,559 are PD2-only. Of the PD2-only tiles, 2,211 are
pixel-equal to a stock tile.

**The pipeline treats stock and PD2-only tilesets the same way.** Both go: classic DT1 sprite pixels, one floor atlas
per layout, one wall atlas per (layout, DT1 group), Real-ESRGAN 4x. It never uses D2R's own HD art, even for a stock
tileset D2R ships in HD. The reason is that D2R's HD art is authored per DS1 preset (a 3D scene), not per DT1 tile, and
none of PD2's DS1 files has an HD preset (`docs/research/maps/pd2-only-levels.md`). So the 8,304 stock pictures are as
much in scope for #2842 as the 4,754 PD2 ones, unless the plan finds a way to reuse D2R HD material per tileset.

## 5. Tiles used against tiles present

| | Present | Drawn |
| --- | --- | --- |
| Tiles with a picture | 32,984 | 13,625 (41%) |
| Opaque px at 1x | 226.3 M | 109.4 M (104.3 M once equal pictures are counted once) |
| DT1 files | 366 | 332 |

- Most of the unused tiles are animation frames (7,709 present, 354 drawn, section 10) and PD2 DT1s that carry a whole
  stock tileset for a few changed tiles.
- 13,822 (tile, palette) pairs are drawn; 13,058 are different pictures.
- The floor atlas keeps one picture per floor key (`{v.key: v.pixels}` in the stage). The pick logic selects 26,389
  floor tiles over the 132 layouts, the atlases hold 21,255. So about a fifth of floor rarity variants are not shown
  by today's build. The 7,799 unique floor pictures count every picked variant, so they are an upper bound for a
  like-for-like remaster. ESTIMATE: about 6,300 floor pictures if one per key is kept (same 0.81 ratio).
- Every drawn tile with its hashes, class, size and where it is used: `tiles_used.tsv`.

## 6. Dedup, sharing and near-duplicates

| Measure | Pictures |
| --- | --- |
| Unique as drawn (rgba) | 13,058 |
| Unique index images | 12,929 |
| Unique alpha masks | 5,999 |
| Unique up to a palette-index swap | 12,902 |
| Unique looks (exact recolours merged) | 12,442 (7,476 floor, 4,966 upright) |
| Unique after near-duplicates merged (ESTIMATE, 10% threshold) | 10,580 (6,218 floor, 4,362 upright; 85.4 M px) |

Sharing:

| Measure | Pictures |
| --- | --- |
| Drawn by one level only | 8,904 |
| Drawn by two or more levels | 4,154 (32%) |
| Drawn by one layout only | 2,600 |
| Same picture in two or more DT1 files | 329 |
| Index images drawn under two or more palettes | 240 |

PD2 art against stock art, for the 4,754 unique PD2 pictures that are drawn:

| Relation to the closest stock tile | Pictures | M px 1x |
| --- | --- | --- |
| Pixel-equal | 332 | 2.91 |
| Palette-index swap | 23 | 0.28 |
| Same look (recolour) | 579 | 4.80 |
| Near (ESTIMATE, heuristic) | 1,671 | 13.29 |
| Same outline only | 43 | 0.39 |
| New (ESTIMATE: no stock look-alike) | 2,106 (1,321 floor, 785 upright) | 16.05 |

Pair-wise sharing between levels: `level_sharing.tsv`.

## 7. Art families

Two groupings, both from the data.

**Families (42)** join levels: two levels are in one family when the smaller one shares at least half of its picture
area with the other. A family is a set of maps one art direction can cover. "New pictures in order" counts each picture
once, for the first family (F01, F02, ...) that uses it; those columns sum to the overall totals. Sheet columns are
explained in section 9.

| Family | PD2R levels | Level names | Layouts | Pal | Ambient (intensity/rgb) | Tile folders | Pictures | Floor / wall+prop / tree / roof | PD2 art | M px 1x | Sheets 1024 (+ oversize cut) | Sheets 1536 (+ oversize cut) | New pictures in order | New sheets 1024 / 1536 | Atlas bands 4x (distinct atlases) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F01 act4/mesa (UberDiabloLvl) | 170,189,190,201,226,229 | PD2R25D UberDiabloLvl; Realm of Terror; Hole of Terror; Outer Void Map; Necropolis Void; Mesa | 13 | 4 | 1/255,255,255 ; 140/255,255,255 ; 50/255,255,255 | act4/mesa 77%; act4/fort 14%; pd2assets 9% | 490 | 311 / 179 / 0 / 0 | 74 | 3.93 | 132 (+108) | 77 (+108) | 490 | 240 / 185 | 105 (59) |
| F02 act2/town (RuinedCistern) | 171,179 | PD2R25D RuinedCistern; Desert Map | 4 | 2 | 150/255,255,255 ; 80/255,255,220 | act2/town 60%; act2/outdoors 28%; act2/sewer 6% | 678 | 427 / 186 / 17 / 48 | 7 | 5.17 | 205 (+76) | 114 (+76) | 678 | 281 / 190 | 32 (21) |
| F03 expansion/siege (Siege Map) | 172,206 | Siege Map; Kanemith Outside | 3 | 5 | 110/255,255,255 ; 160/255,255,255 | expansion/siege 85%; pd2assets 9%; expansion/wildtemple 4% | 774 | 517 / 179 / 48 / 30 | 111 | 8.12 | 215 (+236) | 115 (+236) | 774 | 451 / 351 | 34 (21) |
| F04 act3/sewer (Sewers) | 173 | Sewers | 3 | 3 | 50/255,255,255 | act3/sewer 60%; act3/kurast 40% | 115 | 102 / 13 / 0 / 0 | 0 | 0.68 | 36 (+0) | 19 (+0) | 115 | 36 / 19 | 6 (4) |
| F05 act2/palace (Arcane) | 174,215,216,217 | Arcane; Djinns Domain Map; Djinns Domain Red Map; Djinns Domain Boss Map | 5 | 2 | 100/200,45,60 ; 175/200,165,255 ; 90/255,255,255 | act2/palace 41%; pd2assets 36%; act2/arcane 12% | 510 | 289 / 177 / 4 / 40 | 209 | 3.46 | 143 (+68) | 79 (+68) | 439 | 174 / 122 | 27 (22) |
| F06 act3/kurast (Kurast) | 175 | Kurast | 3 | 3 | 90/255,255,255 | act3/kurast 55%; act3/jungle 26%; act3/ground 19% | 587 | 284 / 244 / 23 / 36 | 0 | 4.39 | 173 (+64) | 99 (+64) | 542 | 225 / 157 | 30 (22) |
| F07 act3/travincal (River Of Blood) | 176 | River Of Blood | 4 | 3 | 110/255,220,255 | act3/travincal 98%; act3/kurast 2% | 185 | 132 / 53 / 0 / 0 | 0 | 1.27 | 59 (+4) | 32 (+4) | 181 | 62 / 36 | 16 (8) |
| F08 act4/lava (Lava) | 177,195 | Lava; Black Abyss Map | 4 | 4 | 100/255,220,220 ; 60/255,255,255 | act4/lava 56%; act4/diab 42%; act4/mesa 2% | 788 | 631 / 157 / 0 / 0 | 0 | 5.07 | 217 (+86) | 117 (+86) | 785 | 297 / 197 | 30 (19) |
| F09 expansion/icecave (Ice Map) | 178,199 | Ice Map; Zhar Ice | 4 | 5 | 150/230,230,255 ; 170/220,220,255 | expansion/icecave 56%; expansion/siege 31%; pd2assets 11% | 298 | 175 / 123 / 0 / 0 | 34 | 3.23 | 92 (+68) | 51 (+68) | 286 | 157 / 117 | 11 (11) |
| F10 act3/river (Jungle Map) | 180,224,225 | Jungle Map; Necropolis Jungle; Necropolis Swamp | 5 | 3 | 140/230,255,230 ; 140/255,255,255 ; 150/255,255,255 | act3/river 29%; act3/jungle 26%; act3/docktown 18% | 950 | 739 / 188 / 23 / 0 | 0 | 7.08 | 285 (+98) | 148 (+98) | 687 | 249 / 147 | 42 (32) |
| F11 expansion/town (Fortress Map) | 181,192 | Fortress Map; Westmarch Map | 5 | 5 | 150/255,255,255 | expansion/town 64%; expansion/siege 33%; expansion/wildtemple 2% | 804 | 412 / 256 / 40 / 96 | 4 | 6.67 | 199 (+212) | 111 (+212) | 657 | 344 / 273 | 78 (46) |
| F12 expansion/baallair (Throne Map) | 182 | Throne Map | 3 | 5 | 150/255,255,255 | expansion/baallair 82%; pd2assets 18% | 177 | 90 / 87 / 0 / 0 | 38 | 1.70 | 53 (+39) | 31 (+39) | 177 | 92 / 70 | 15 (12) |
| F13 act2/tomb (Tomb Map) | 183 | Tomb Map | 4 | 2 | 100/255,255,255 | act2/tomb 100% | 384 | 290 / 94 / 0 / 0 | 0 | 2.56 | 119 (+2) | 66 (+2) | 380 | 119 / 67 | 29 (20) |
| F14 act1/outdoors (Graveyard Map) | 184,208 | Graveyard Map; Skovos Stronghold Map | 5 | 1 | 125/255,255,255 ; 150/255,255,255 | act1/outdoors 58%; act1/town 20%; act1/tristram 10% | 1038 | 534 / 400 / 47 / 57 | 51 | 7.61 | 306 (+96) | 166 (+96) | 1038 | 402 / 262 | 87 (51) |
| F15 PD2 art (Caldeum Map) | 185 | Caldeum Map | 3 | 2 | 140/255,255,255 | pd2assets 48%; act2/town 34%; act2/palace 14% | 346 | 228 / 77 / 4 / 37 | 158 | 2.18 | 97 (+30) | 53 (+30) | 66 | 23 / 13 | 17 (13) |
| F16 act4/fort (Pandemonium Map) | 186 | Pandemonium Map | 3 | 4 | 140/255,255,255 | act4/fort 72%; act4/mesa 28% | 107 | 64 / 43 / 0 / 0 | 0 | 0.93 | 34 (+20) | 20 (+20) | 53 | 28 / 20 | 15 (7) |
| F17 act3/jungle (Spider Map) | 187 | Spider Map | 3 | 3 | 35/230,255,230 | act3/jungle 66%; pd2assets 34%; act2/outdoors 0% | 221 | 99 / 122 / 0 / 0 | 66 | 1.56 | 72 (+0) | 41 (+0) | 220 | 72 / 41 | 9 (8) |
| F18 expansion/siege (Frozen Forest Map) | 188 | Frozen Forest Map | 3 | 5 | 120/255,255,255 | expansion/siege 100% | 250 | 150 / 86 / 14 / 0 | 0 | 3.01 | 81 (+90) | 44 (+90) | 62 | 55 / 48 | 27 (14) |
| F19 act1/catacomb (Library Map) | 191 | Library Map | 3 | 1 | 125/255,255,255 | act1/catacomb 29%; act1/barracks 27%; act1/court 21% | 269 | 96 / 171 / 2 / 0 | 0 | 2.01 | 80 (+10) | 48 (+10) | 212 | 73 / 47 | 30 (14) |
| F20 act1/monastry (Crypts Map) | 193,231 | Crypts Map; Monastery Map | 4 | 1 | 15/255,255,255 ; 90/255,255,255 | act1/monastry 21%; act1/cathedrl 17%; act1/caves 16% | 748 | 432 / 257 / 41 / 18 | 126 | 6.47 | 230 (+128) | 129 (+128) | 508 | 256 / 186 | 53 (29) |
| F21 act4/diab (Sanctuary Of Sin Map) | 194 | Sanctuary Of Sin Map | 3 | 4 | 120/255,230,230 | act4/diab 35%; act4/lava 33%; pd2assets 20% | 236 | 98 / 138 / 0 / 0 | 41 | 2.13 | 61 (+85) | 37 (+85) | 65 | 57 / 52 | 37 (22) |
| F22 PD2 art (Ashen Plains Map) | 196 | Ashen Plains Map | 3 | 5 | 170/255,220,255 | pd2assets 100% | 329 | 114 / 155 / 41 / 19 | 329 | 2.74 | 84 (+72) | 51 (+72) | 329 | 156 / 123 | 39 (21) |
| F23 act2/palace (Zhar Library) | 197,230 | Zhar Library; Palace | 7 | 2 | 170/255,255,255 ; 50/255,255,255 | act2/palace 95%; pd2assets 5% | 136 | 64 / 72 / 0 / 0 | 6 | 0.94 | 51 (+0) | 29 (+0) | 136 | 51 / 29 | 15 (6) |
| F24 PD2 art (Zhar Rivers) | 198 | Zhar Rivers | 1 | 1 | 170/255,255,255 | pd2assets 77%; expansion/baallair 17%; expansion/town 6% | 260 | 159 / 99 / 2 / 0 | 180 | 1.93 | 77 (+26) | 43 (+26) | 232 | 94 / 64 | 11 (11) |
| F25 act3/docktown (Zhar Kurast) | 200 | Zhar Kurast | 1 | 3 | 170/220,255,220 | act3/docktown 50%; act3/kurast 31%; act3/travincal 8% | 469 | 347 / 77 / 8 / 37 | 6 | 3.04 | 149 (+10) | 79 (+10) | 138 | 58 / 37 | 11 (11) |
| F26 PD2 art (Hellcaves) | 202,203,227 | Hellcaves; Hellcave Fortress; Lucion Arena | 3 | 4 | 125/255,240,240 ; 140/255,210,210 ; 180/255,240,240 | pd2assets 83%; act4/lava 8%; act4/diab 8% | 483 | 343 / 140 / 0 / 0 | 385 | 3.45 | 131 (+54) | 73 (+54) | 390 | 157 / 112 | 12 (12) |
| F27 expansion/baallair (Fallen Gardens) | 204 | Fallen Gardens | 1 | 5 | 115/230,255,200 | expansion/baallair 60%; pd2assets 39%; act2/outdoors 1% | 152 | 95 / 38 / 19 / 0 | 64 | 1.14 | 51 (+10) | 28 (+10) | 104 | 44 / 29 | 5 (5) |
| F28 PD2 art (Diamond Gate) | 205 | Diamond Gate | 1 | 4 | 250/255,255,255 | pd2assets 76%; act4/fort 24% | 66 | 56 / 10 / 0 / 0 | 45 | 0.51 | 19 (+12) | 11 (+12) | 31 | 21 / 18 | 2 (2) |
| F29 expansion/icecave (Kanemith Dungeon) | 207 | Kanemith Dungeon | 1 | 5 | 180/230,230,255 | expansion/icecave 51%; expansion/wildtemple 45%; pd2assets 4% | 258 | 118 / 82 / 0 / 58 | 6 | 1.78 | 82 (+6) | 45 (+6) | 82 | 30 / 18 | 5 (5) |
| F30 PD2 art (Demon Road Map) | 209 | Demon Road Map | 4 | 5 | 150/255,220,255 | pd2assets 100% | 350 | 268 / 82 / 0 / 0 | 350 | 1.74 | 89 (+4) | 51 (+4) | 350 | 93 / 55 | 20 (14) |
| F31 PD2 art (Imperial Palace Map) | 210 | Imperial Palace Map | 1 | 2 | 120/255,220,255 | pd2assets 90%; act2/outdoors 10% | 132 | 39 / 46 / 11 / 36 | 118 | 0.89 | 38 (+12) | 22 (+12) | 121 | 46 / 31 | 5 (5) |
| F32 PD2 art (Halls of Torture Map) | 211 | Halls of Torture Map | 3 | 5 | 100/255,220,255 | pd2assets 100%; expansion/wildtemple 0% | 205 | 59 / 142 / 4 / 0 | 204 | 1.38 | 56 (+4) | 33 (+4) | 200 | 55 / 32 | 15 (9) |
| F33 act2/tomb (Imperial Boss Map) | 212 | Imperial Boss Map | 1 | 2 | 120/255,220,255 | act2/tomb 100% | 126 | 89 / 37 / 0 / 0 | 0 | 1.00 | 46 (+0) | 25 (+0) | 93 | 33 / 17 | 5 (5) |
| F34 act3/jungle (Ureh City Map) | 213 | Ureh City Map | 1 | 3 | 170/220,255,220 | act3/jungle 44%; pd2assets 42%; act3/kurast 14% | 237 | 125 / 95 / 17 / 0 | 87 | 2.09 | 67 (+56) | 40 (+56) | 88 | 47 / 35 | 10 (10) |
| F35 PD2 art (Nemyr Monastery Map) | 214 | Nemyr Monastery Map | 1 | 3 | 140/220,255,220 | pd2assets 97%; act3/ground 3% | 21 | 6 / 15 / 0 / 0 | 20 | 0.21 | 7 (+4) | 4 (+4) | 20 | 11 / 8 | 2 (2) |
| F36 PD2 art (Na-Krul's Abyss Map) | 218 | Na-Krul's Abyss Map | 2 | 5 | 30/255,230,230 | pd2assets 100% | 170 | 37 / 133 / 0 / 0 | 170 | 2.15 | 82 (+0) | 52 (+0) | 170 | 82 / 52 | 6 (6) |
| F37 PD2 art (Kyovoshad Map) | 219 | Kyovoshad Map | 2 | 5 | 50/255,255,255 | pd2assets 98%; expansion/siege 2% | 346 | 170 / 167 / 9 / 0 | 337 | 4.08 | 68 (+218) | 38 (+218) | 337 | 274 / 244 | 20 (13) |
| F38 act2/maggot (Tomb Event Map) | 220 | Tomb Event Map | 1 | 2 | 120/220,255,120 | act2/maggot 54%; pd2assets 18%; act2/ruin 17% | 162 | 91 / 71 / 0 / 0 | 46 | 1.15 | 44 (+18) | 25 (+18) | 150 | 58 / 38 | 8 (8) |
| F39 PD2 art (Poisoned Well Map) | 221 | Poisoned Well Map | 3 | 5 | 128/255,255,255 | pd2assets 100% | 468 | 353 / 107 / 8 / 0 | 468 | 2.47 | 130 (+18) | 72 (+18) | 468 | 148 / 90 | 27 (12) |
| F40 PD2 art (Dark Temple Map) | 222 | Dark Temple Map | 3 | 5 | 128/255,255,255 | pd2assets 100%; act2/outdoors 0% | 467 | 298 / 165 / 4 / 0 | 466 | 4.10 | 137 (+94) | 75 (+94) | 466 | 230 / 169 | 33 (17) |
| F41 PD2 art (Descent Map) | 223 | Descent Map | 4 | 5 | 135/196,196,196 | pd2assets 94%; expansion/siege 6%; expansion/icecave 0% | 864 | 423 / 385 / 37 / 19 | 842 | 8.03 | 226 (+227) | 128 (+227) | 700 | 362 / 278 | 101 (45) |
| F42 act3/travincal (Lucion Vault) | 228 | Lucion Vault | 1 | 3 | 30/255,20,20 | act3/travincal 53%; act3/kurast 37%; pd2assets 10% | 128 | 70 / 58 / 0 / 0 | 15 | 0.94 | 39 (+10) | 22 (+10) | 38 | 21 / 17 | 9 (9) |

**Kits (66)** group DT1 files instead: a stock tile folder (36 kits, 8,304 pictures), a PD2 DT1 set that is mostly a
recolour or edit of one stock folder (29 kits, 2,399 pictures), or "pd2 new art" (2,355 pictures from 54 DT1 files).
A kit is the natural unit for one style reference.

| Kit | DT1 files | Levels | Pictures | Floor / wall+prop / tree / roof | M px 1x | Sheets 1024 (+ oversize cut) | Sheets 1536 (+ oversize cut) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| act1/barracks | 4 | 2 | 70 | 0 / 70 / 0 / 0 | 0.54 | 20 (+0) | 14 (+0) |
| act1/catacomb | 3 | 2 | 70 | 31 / 39 / 0 / 0 | 0.57 | 25 (+0) | 16 (+0) |
| act1/cathedrl | 6 | 3 | 119 | 51 / 68 / 0 / 0 | 1.11 | 46 (+6) | 28 (+6) |
| act1/caves | 2 | 2 | 174 | 163 / 11 / 0 / 0 | 1.09 | 57 (+0) | 30 (+0) |
| act1/court | 4 | 5 | 105 | 73 / 32 / 0 / 0 | 0.79 | 37 (+6) | 21 (+6) |
| act1/crypt | 1 | 1 | 1 | 0 / 1 / 0 / 0 | 0.01 | 1 (+0) | 1 (+0) |
| act1/graveyard | 1 | 3 | 88 | 28 / 57 / 3 / 0 | 0.56 | 24 (+8) | 15 (+8) |
| act1/monastry | 1 | 2 | 57 | 5 / 52 / 0 / 0 | 1.35 | 4 (+94) | 2 (+94) |
| act1/outdoors | 21 | 12 | 594 | 331 / 207 / 18 / 38 | 4.93 | 159 (+116) | 86 (+116) |
| act1/town | 4 | 3 | 226 | 113 / 68 / 26 / 19 | 1.52 | 77 (+0) | 45 (+0) |
| act1/tristram | 1 | 2 | 95 | 39 / 56 / 0 / 0 | 0.79 | 36 (+6) | 22 (+6) |
| act2/arcane | 1 | 5 | 76 | 52 / 24 / 0 / 0 | 0.42 | 22 (+0) | 14 (+0) |
| act2/maggot | 3 | 1 | 85 | 56 / 29 / 0 / 0 | 0.61 | 31 (+0) | 17 (+0) |
| act2/outdoors | 9 | 16 | 224 | 173 / 34 / 17 / 0 | 1.52 | 76 (+8) | 40 (+8) |
| act2/palace | 8 | 8 | 307 | 97 / 170 / 0 / 40 | 2.34 | 100 (+48) | 55 (+48) |
| act2/ruin | 1 | 1 | 14 | 0 / 14 / 0 / 0 | 0.20 | 5 (+10) | 3 (+10) |
| act2/sewer | 4 | 1 | 44 | 22 / 22 / 0 / 0 | 0.34 | 17 (+0) | 10 (+0) |
| act2/tomb | 7 | 5 | 477 | 367 / 110 / 0 / 0 | 3.24 | 149 (+2) | 82 (+2) |
| act2/town | 9 | 3 | 395 | 226 / 125 / 0 / 44 | 3.17 | 115 (+60) | 65 (+60) |
| act3/docktown | 5 | 3 | 294 | 254 / 40 / 0 / 0 | 1.95 | 93 (+10) | 48 (+10) |
| act3/ground | 3 | 6 | 151 | 151 / 0 / 0 / 0 | 0.95 | 50 (+0) | 25 (+0) |
| act3/jungle | 6 | 7 | 355 | 141 / 191 / 23 / 0 | 2.89 | 94 (+64) | 54 (+64) |
| act3/kurast | 7 | 8 | 422 | 152 / 219 / 0 / 51 | 2.76 | 127 (+6) | 75 (+6) |
| act3/river | 2 | 3 | 323 | 323 / 0 / 0 / 0 | 2.07 | 108 (+0) | 54 (+0) |
| act3/sewer | 2 | 1 | 59 | 46 / 13 / 0 / 0 | 0.41 | 22 (+0) | 12 (+0) |
| act3/travincal | 4 | 4 | 216 | 143 / 73 / 0 / 0 | 1.60 | 71 (+10) | 39 (+10) |
| act4/diab | 3 | 5 | 312 | 268 / 44 / 0 / 0 | 2.24 | 86 (+66) | 45 (+66) |
| act4/fort | 4 | 8 | 120 | 72 / 48 / 0 / 0 | 1.01 | 42 (+18) | 24 (+18) |
| act4/lava | 7 | 6 | 496 | 375 / 121 / 0 / 0 | 2.95 | 137 (+24) | 76 (+24) |
| act4/mesa | 9 | 10 | 353 | 215 / 138 / 0 / 0 | 3.07 | 98 (+104) | 56 (+104) |
| expansion/baallair | 4 | 4 | 251 | 149 / 102 / 0 / 0 | 2.07 | 76 (+33) | 42 (+33) |
| expansion/icecave | 2 | 5 | 243 | 152 / 91 / 0 / 0 | 1.98 | 82 (+9) | 45 (+9) |
| expansion/ruins | 1 | 1 | 2 | 0 / 2 / 0 / 0 | 0.00 | 1 (+0) | 1 (+0) |
| expansion/siege | 18 | 9 | 860 | 562 / 254 / 44 / 0 | 10.18 | 236 (+319) | 128 (+319) |
| expansion/town | 11 | 3 | 479 | 225 / 150 / 8 / 96 | 4.41 | 104 (+178) | 59 (+178) |
| expansion/wildtemple | 2 | 4 | 147 | 26 / 60 / 0 / 61 | 0.91 | 44 (+2) | 25 (+2) |
| pd2 new art | 54 | 33 | 2355 | 1506 / 836 / 12 / 1 | 17.67 | 605 (+365) | 341 (+365) |
| pd2 recolour of act1/barracks | 4 | 5 | 58 | 25 / 33 / 0 / 0 | 0.29 | 16 (+0) | 10 (+0) |
| pd2 recolour of act1/catacomb | 1 | 1 | 8 | 0 / 8 / 0 / 0 | 0.05 | 3 (+0) | 2 (+0) |
| pd2 recolour of act1/cathedrl | 2 | 2 | 6 | 0 / 6 / 0 / 0 | 0.07 | 2 (+4) | 2 (+4) |
| pd2 recolour of act1/court | 7 | 4 | 93 | 34 / 59 / 0 / 0 | 0.75 | 33 (+6) | 20 (+6) |
| pd2 recolour of act1/crypt | 1 | 1 | 3 | 0 / 3 / 0 / 0 | 0.03 | 2 (+0) | 1 (+0) |
| pd2 recolour of act1/outdoors | 15 | 4 | 384 | 195 / 147 / 42 / 0 | 3.30 | 100 (+96) | 56 (+96) |
| pd2 recolour of act1/town | 10 | 4 | 345 | 207 / 86 / 32 / 20 | 2.26 | 116 (+0) | 66 (+0) |
| pd2 recolour of act1/tristram | 1 | 1 | 106 | 52 / 54 / 0 / 0 | 0.90 | 37 (+14) | 22 (+14) |
| pd2 recolour of act2/arcane | 1 | 1 | 8 | 2 / 6 / 0 / 0 | 0.05 | 4 (+0) | 3 (+0) |
| pd2 recolour of act2/bigcliff | 1 | 1 | 35 | 35 / 0 / 0 / 0 | 0.22 | 12 (+0) | 6 (+0) |
| pd2 recolour of act2/maggot | 1 | 1 | 31 | 0 / 31 / 0 / 0 | 0.26 | 11 (+0) | 7 (+0) |
| pd2 recolour of act2/outdoors | 6 | 2 | 219 | 173 / 36 / 10 / 0 | 1.42 | 72 (+2) | 38 (+2) |
| pd2 recolour of act2/palace | 4 | 1 | 118 | 36 / 46 / 0 / 36 | 0.80 | 33 (+12) | 18 (+12) |
| pd2 recolour of act2/ruin | 1 | 1 | 36 | 36 / 0 / 0 / 0 | 0.23 | 12 (+0) | 6 (+0) |
| pd2 recolour of act2/sewer | 4 | 1 | 29 | 1 / 28 / 0 / 0 | 0.26 | 12 (+0) | 8 (+0) |
| pd2 recolour of act2/tomb | 1 | 1 | 14 | 0 / 14 / 0 / 0 | 0.07 | 4 (+0) | 3 (+0) |
| pd2 recolour of act2/town | 2 | 1 | 31 | 31 / 0 / 0 / 0 | 0.20 | 11 (+0) | 6 (+0) |
| pd2 recolour of act3/docktown | 6 | 4 | 102 | 10 / 92 / 0 / 0 | 1.11 | 27 (+42) | 16 (+42) |
| pd2 recolour of act3/jungle | 1 | 2 | 42 | 18 / 3 / 21 / 0 | 0.36 | 15 (+10) | 8 (+10) |
| pd2 recolour of act3/spider | 1 | 1 | 66 | 29 / 37 / 0 / 0 | 0.53 | 24 (+0) | 14 (+0) |
| pd2 recolour of act3/travincal | 1 | 1 | 37 | 35 / 2 / 0 / 0 | 0.23 | 13 (+0) | 7 (+0) |
| pd2 recolour of act4/lava | 2 | 2 | 37 | 8 / 29 / 0 / 0 | 0.31 | 15 (+0) | 10 (+0) |
| pd2 recolour of act4/mesa | 4 | 2 | 193 | 129 / 64 / 0 / 0 | 1.65 | 58 (+42) | 33 (+42) |
| pd2 recolour of expansion/baallair | 11 | 5 | 255 | 108 / 147 / 0 / 0 | 2.82 | 64 (+107) | 37 (+107) |
| pd2 recolour of expansion/icecave | 1 | 1 | 6 | 4 / 2 / 0 / 0 | 0.08 | 2 (+4) | 1 (+4) |
| pd2 recolour of expansion/mountaintop | 1 | 1 | 15 | 6 / 9 / 0 / 0 | 0.29 | 3 (+16) | 2 (+16) |
| pd2 recolour of expansion/siege | 3 | 1 | 72 | 34 / 38 / 0 / 0 | 0.95 | 18 (+37) | 11 (+37) |
| pd2 recolour of expansion/town | 2 | 4 | 8 | 4 / 0 / 4 / 0 | 0.05 | 3 (+4) | 2 (+4) |
| pd2 recolour of guild/house1 | 1 | 1 | 42 | 0 / 42 / 0 / 0 | 0.51 | 16 (+10) | 11 (+10) |

## 8. Maps that look different on shared tiles

The same tile pixels are meant to look different in these cases; a remaster must not merge them into one picture
without keeping the difference.

- **Palette twins** (same index image, another act palette, 20 or more shared; `palette_twins.tsv`):
  Hellcaves (PD2R 202, palette 4) and Descent Map (PD2R 223, palette 5) 82 pictures; Hellcave Fortress (PD2R 203) and
  Descent Map 80; Zhar Rivers (PD2R 198, palette 1) and Kanemith Outside (PD2R 206, palette 5) 66; Skovos Stronghold
  (PD2R 208, palette 1) and Kanemith Outside 23.
- **Stock tiles under a foreign palette**: only 105 uses. expansion/baallair in act 1: 62; expansion/town in act 1: 18;
  act1/outdoors in act 3: 17; expansion/siege in act 4: 7.
- **Same pictures, different ambient light** (levels.txt intensity and colour, see the family table): Djinns Domain
  (175 / 200,165,255) against Djinns Domain Red (100 / 200,45,60); Lucion Vault (30 / 255,20,20); Necropolis Swamp
  (140 / 230,255,230) against the Jungle maps; Hole of Terror (intensity 1) and Monastery Map (intensity 15) against
  their brighter family members. Ambient is applied by the engine at draw time, so the tile pictures stay shared; only
  the review renders must use the right light.

## 9. Workload sizing

Unique drawn area: 104,299,015 opaque px at 1x (bounding boxes 194,294,658) and 1,668,784,240 opaque px at 4x
(bounding boxes 3,108,714,528).

| Granularity | Units overall | Notes |
| --- | --- | --- |
| (a) One tile picture per call | 13,058 | 12,442 with recolours merged; 10,580 with near-duplicates merged (ESTIMATE). A 4x floor is 640x320. 904 uprights are taller than 1024 at 4x, 340 are taller than 1536 |
| (b) Material sheets, 1024x1024 at 4x | 5,757 = 3,779 sheets + 1,978 cuts of the 904 oversize pictures | By family, each self-contained: 6,937. Families in order, each picture once: 5,764. By kit: 5,793. Area lower bound: 2,965 |
| (b) Material sheets, 1536x1024 at 4x | 4,080 = 2,102 sheets + 1,978 cuts | By family: 4,918. In order: 4,096. By kit: 4,119. Area lower bound: 1,977 |
| (c) Scene chunks | at least 163,027 windows of 1024x1024, or 108,702 of 1536x1024 | Ground area of all 132 layouts, 10.68 G px at 1x; no overlap, no walls. 9,725 chunks of 16x16 cells, 7,614 distinct. 437,303 blocks of 2x2 cells, 154,156 distinct |
| (d) Existing atlas sections | 1,091 band textures, 697 distinct | 13.27 G px distinct at 4x: 12,653 windows of 1024x1024 or 8,436 of 1536x1024 if cut without overlap (17.18 G px, 16,389 or 10,926 with repeats) |

How to read it:

- Sheets use a plain shelf packer with a 2 px gutter at 1x, tallest first, floors, walls with props, trees and roofs on
  separate sheets. A 1024x1024 sheet holds 3 floor diamonds, a 1536x1024 sheet holds 6. Interleaving the diamonds would
  about halve the floor sheets (ESTIMATE, not measured). The sheet counts are packer-dependent; the area lower bound is
  not.
- A portrait 1024x1536 sheet takes uprights up to 380 px tall, which leaves 340 oversize pictures (13.84 M px at 1x)
  instead of 904.
- Scene chunks cost about 28 times the sheet count and reuse almost nothing (78% of 16x16 chunks are distinct), because
  the same tiles are generated again in every place they are laid. Per-layout numbers: `scene_chunks.tsv`.
- Atlas sections repeat tiles too: the atlases hold 38,134 tile slots for 13,058 different pictures, because each
  layout gets its own atlas. Per-atlas rows: `atlases.tsv`. Atlases over one 8192 band: the floors of siege1/2,
  lava1/3/5, market2, jungle1/2/3, tristmap, poisonedwell (3 layouts), descend, necropolis_1/_2 (2 bands each), and the
  walls `expansion-siege-rockcliff-a5` (siege1/2, 2 bands), `expansion-siege-cliff-a5` (dakenshar, 3) and
  `pd2assets-s13-brick_walls-a5` (kyovoshad1/2, 3).
- Per family: the family table in section 7. Per kit: the kit table.

## 10. Exceptional asset classes

| Class | Unique pictures | M px 1x | Levels |
| --- | --- | --- | --- |
| Animated (DT1 header flag) | 224 | 0.82 | 13 |
| Tree (orientation 14) | 260 | 2.88 | 29 |
| Roof (15) | 406 | 1.61 | 16 |
| Corner right and left parts (3, 4) | 455 | 4.94 | 57 |
| Lower wall (16-19, painted flat on the ground) | 185 | 6.87 | 24 |
| Pillar or prop (12) | 503 | 3.49 | 56 |
| Special drawn as a wall (10, 11 with style under 8) | 9 | 0.22 | 5 |
| Upright taller than 252 px (over 1024 at 4x) | 904 | 25.30 | 54 |
| Upright taller than 380 px (over 1536 at 4x) | 340 | 13.84 | 30 |
| Huge (a side over 2048 px at 4x) | 145 | 7.82 | 11 |
| Floor that is not a full diamond | 1,516 | 5.56 | 50 |
| Upright with sparse alpha (under 35% of its box) | 575 | 2.30 | 55 |
| Tiny (under 64 opaque px) | 21 | 0.00 | 18 |

Level lists per class: `exceptional.tsv`.

**Animated tiles.** 689 animated keys with 7,709 frames sit in the loaded DT1s. The layouts draw 354 keys. The pipeline
draws the first frame only, so the other 4,080 frames of those keys are ignored today and the result is a still.
Animated levels (PD2R ids): 177, 181, 188, 194, 195, 202, 203, 206, 207, 209, 221, 223, 227.

| DT1 | Animated keys | Frames | Keys drawn | Frames of drawn keys |
| --- | --- | --- | --- | --- |
| act4/lava/floor.dt1 | 8 | 80 | 8 | 80 |
| expansion/siege/cliff.dt1 | 36 | 46 | 16 | 26 |
| expansion/siege/snow.dt1 | 49 | 135 | 38 | 124 |
| pd2assets/a5_cliff_parts.dt1 | 46 | 46 | 0 | 0 |
| pd2assets/borq1.dt1 | 8 | 80 | 8 | 80 |
| pd2assets/descend/new_kanemith.dt1 | 45 | 45 | 20 | 20 |
| pd2assets/kanemith.dt1 | 45 | 45 | 8 | 8 |
| pd2assets/psnwell/used/bridgefill.dt1 | 54 | 864 | 48 | 768 |
| pd2assets/psnwell/used/psndetail.dt1 | 99 | 1,584 | 66 | 1,056 |
| pd2assets/psnwell/used/rivbank.dt1 | 299 | 4,784 | 142 | 2,272 |

Real multi-frame animation is the lava floor (10 frames a key), `borq1` (10) and the Poisoned Well set (16 frames a
key, PD2-only). The cliff and Kanemith files only carry the flag on one-frame tiles. Per key: `animated_keys.tsv`.

**Not drawn or left out by the pipeline.**

| What | Count |
| --- | --- |
| Shadow cells (orientation 13) in the DS1 files | 21,233 in 43 layouts, 381 keys. Never drawn |
| Corner left parts (orientation 4) the pipeline adds for each orientation-3 corner | 7,645 |
| Wall cells in the DS1 files / drawn | 325,745 / 324,863 (the drawn count includes the added left parts) |
| Wall cells not drawn | 7,995 |
| of these, tree cells whose key has no tile in the loaded DT1s | 6,369: frozenforestv1 2,103, v2 2,431, v3 1,698; poisonedwell 42, v2 53, v3 42 |
| of these, other keys with no tile in the loaded DT1s | 1,489 |
| of these, orientation 0 on a wall layer | 129 |
| of these, specials with style 8 or more (the engine never adds them) | 8 |
| Wall cells whose tile has an empty picture | 532 |
| Floor cells without a tile | 19,796 |
| Hidden cells blanked | 22,296 |
| DS1 objects (never edited by the 2.5D build, out of scope) | 57,594 |

The 6,369 missing tree cells in the Frozen Forest layouts were not compared with classic PD2 in game; they may be
trees PD2 does not show either.

## 11. Fixtures

**Ruined Cistern** (PD2R 171, PD2 174; family F02; LvlType 13 Act 2 - Sewer; palette 2).

- 3 layouts, 150x190 cells: `ruinedcistern`, `ruinedcisternv2`, `ruinedcisternv3`.
- 227 unique pictures, 1.55 M px at 1x: 190 floor, 23 wall, 12 tree, 1 prop, 1 corner. v1 draws 225, v2 adds 2, v3 adds 0.
- By DT1: act2/outdoors/oasis 161, act2/sewer/walls 19, radament 12, prickly 11, chamb 9, pd2assets/new_chamb 7,
  palm 4, items 4. Only 7 pictures are PD2 art. 11 DT1 loaded, 9 drawn from.
- 160 pictures are also drawn by other levels (Desert Map, PD2R 179, shares 68%); 67 only here.
- Today's atlases: floor 2048x2048 at 1x (8192x8192 at 4x, 188 keys, 1 band) and 5 wall atlases per layout.
- Units: 227 tiles; 80 sheets of 1024x1024 (78 + 2 cuts of 1 oversize) or 43 of 1536x1024; scene at least 2,784 /
  2,705 / 2,603 windows of 1024x1024 per layout. Only 1,092 of 7,125 2x2 blocks are distinct in v1: very repetitive.
- Exceptions: 1 upright over 252 px, 1 partial floor, no animation, no shadows. Objects 309 / 338 / 316.

**Jungle Map** (PD2R 180, PD2 148; family F10; LvlType 21 Act 3 - Jungle; palette 3).

- 3 layouts, 251x251 cells: `jungle1`, `jungle2`, `jungle3`.
- 574 unique pictures, 4.26 M px at 1x, all stock art: 447 floor, 87 wall, 23 tree, 8 corner, 9 prop. jungle1 draws
  548, jungle2 adds 25, jungle3 adds 1.
- By DT1: act3/river/rivbank 301, jungle/trees 67, jungle/ruin 63, ground/darkgrass 42, ground/darkmud 38,
  jungle/treegrp 24, river/pool 22, jungle/pygmy 12, jungle/dungent 4, act2/outdoors/oasis 1.
- 478 pictures are also drawn by other levels (Necropolis Jungle, PD2R 224, shares 82%; Necropolis Swamp, PD2R 225,
  49%); 96 only here.
- Today's atlases: floor 2048x4096 at 1x, 8192x16384 at 4x, 2 bands, with 398 / 401 / 400 keys (444 / 442 / 438 floor
  tiles picked); 4, 5 and 4 wall atlases.
- Units: 574 tiles; 238 sheets of 1024x1024 (174 + 64 cuts of 32 oversize) or 155 of 1536x1024 (91 + 64); scene at
  least 2,479 / 2,223 / 1,915 windows. 4,754 of 6,546 2x2 blocks are distinct in jungle1: almost no repetition.
- Exceptions: 32 uprights over 252 px (tree groups), 12 sparse-alpha uprights, 2 partial floors, no animation.
  Shadow cells 1,449 / 1,122 / 1,091, not drawn. 2 objects per layout.

**Ice Map, "frozenriver"** (PD2R 178, PD2 146; family F09; LvlType 33 Act 5 - Ice Caves; palette 5).

- 3 layouts, 200x200 cells: `frozenriver1`, `frozenriver2`, `frozenriver3`.
- 236 unique pictures, 1.80 M px at 1x, all from one stock file, `expansion/icecave/interior.dt1` (288 tiles, 237
  drawn): 152 floor, 53 wall, 22 corner parts, 9 prop. frozenriver1 draws 225, frozenriver2 adds 10, frozenriver3 adds 1.
- 171 pictures are also drawn by other levels (Zhar Ice, PD2R 199, shares 59%; Kanemith Dungeon, PD2R 207, 49%); 65 only here.
- Today's atlases: floor 1024x2048 at 1x (4096x8192 at 4x, 81 / 85 / 80 keys) and one wall atlas of the same size.
- Units: 236 tiles; 81 sheets of 1024x1024 or 44 of 1536x1024, nothing oversize; scene at least 1,289 / 2,428 / 2,223
  windows.
- Exceptions: none (no animation, no tall, sparse or partial tiles, no shadows). Objects 647 / 894 / 695.

Ruined Cistern and Ice Map are the cheap fixtures (one small kit each, heavy repetition). Jungle Map is the hard one:
more than twice the pictures, two atlas bands, tall tree groups, river banks with 301 pictures and a layout that hardly
repeats.

## 12. Limits

- Near-duplicate counts and "PD2 art against stock" classes other than pixel-equal and index-swap depend on the look
  hash and the 10% threshold. Treat them as ESTIMATE.
- Sheet counts depend on the shelf packer and gutter; scene and atlas window counts are lower bounds with no overlap
  or context margin.
- Unique floor pictures count every picked rarity variant; today's atlases keep one per key (section 5).
- The script's distinct wall-atlas count is one above the installed tree (section 2).
- Six stock DT1 files of the old version-4 format (`act1/barracks/barracks.dt1`, `gargtrap.dt1`,
  `catacomb/catacombs.dt1`, `cathedrl/cathedrl.dt1`, `court/court.dt1`, `outdoors/outdoor1.dt1`) are skipped; no built
  level loads them.
- Nothing here was checked in game.

## 13. Files

In the local research folder `inventory/`:

| File | Content |
| --- | --- |
| `inventory.py`, `make_doc.py`, `doc_template.md` | The script, and the doc generator with its text |
| `summary.json` | Every headline number |
| `reconcile_pd2_levels.tsv` | PD2 levels 137-210 against the built levels |
| `levels.tsv`, `layouts.tsv`, `layout_dt1.tsv` | Per level, per DS1, per (DS1, DT1) |
| `dt1.tsv` | Per DT1: tiles by class, pixels, animated, stock or PD2, tiles drawn |
| `tiles_used.tsv` | Every drawn tile with hashes, size, class and use |
| `level_sharing.tsv`, `families.tsv`, `kits.tsv`, `palette_twins.tsv` | Sharing and grouping |
| `atlases.tsv`, `scene_chunks.tsv` | Granularities (d) and (c) |
| `exceptional.tsv`, `animated_keys.tsv` | Exceptional classes |
| `scan.pkl` (64 MB), `scan.log`, `report.log` | Scan cache and logs; safe to delete |

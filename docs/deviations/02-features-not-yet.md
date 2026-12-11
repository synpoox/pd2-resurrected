# Deviation list: Features and data, not yet

Part of the [deviation list](README.md) index.
<!-- split by docs/deviations/_split.py (#2870) -->

## Features and data

### Not yet

| Deviation | Status | Why | Work item |
|---|---|---|---|
| PD2 skill column general | not yet | D2R's skills table has no such column. PD2's D2Common loads it as vanilla 1.13c does (flag bit 35, record byte 8 bit 3), set on the six vanilla general skills, PD2's six attack templates and Force Move. A Ghidra scan of direct skill-table accesses (`+0xb98`, stride `0x23c`) and `TEST` instructions at record offset `0x8` in `ProjectDiablo.dll` found no verified reader of bit 3. Indirect reads and the classic client paths remain unresolved | [#3170](https://github.com/synpoox/pd2-resurrected/issues/3170) |
| PD2 missile LevRange and non-potion Qty | not yet | D2R supports level scaling in the `Range` expression. The port uses constant `Range` values on the 15 PD2-only missiles with nonzero `LevRange`. `Shattering Arrow` is the player skill that directly names a PD2-only `Qty` missile. Its ported `decquant` cell is blank, so that field alone does not establish equivalent ammo handling | [#3170](https://github.com/synpoox/pd2-resurrected/issues/3170) |
| Throwing potions | not yet | The 12 PD2 `tpot_*` missiles set `Qty` and `SpecialSetup` to 1. Their weapon rows set `spelldesc` to text-only mode 1 and supply `spelldescstr` to the tooltip formatter (`ProjectDiablo.dll` RVA `0x2af3e0`). D2R omits these columns. The separate hit callbacks from [IR5](https://github.com/synpoox/pd2-resurrected/issues/240) are implemented as server hit 68 and client hit 72 | [#3170](https://github.com/synpoox/pd2-resurrected/issues/3170) |
| Guild, arena and ladder labels keep D2R's text (20 keys, `CapsJoinMenu4` to `Guild Portal`) | not yet | the guild labels come with guilds ([#339](https://github.com/synpoox/pd2-resurrected/issues/339)) and the ladder labels with online play, both in the beta; the arena labels stay D2R's, as PvP is cut | [#339](https://github.com/synpoox/pd2-resurrected/issues/339), beta |
| Season trophies and "of Clout" uniques (`Dclone Trophy`, `Rathma Trophy`, `DcloneClout`, `RathmaClout`) | not yet | they reward a league, so they wait for multiplayer ([#153](https://github.com/synpoox/pd2-resurrected/issues/153)) | [#2127](https://github.com/synpoox/pd2-resurrected/issues/2127), beta |
| Guild halls (Guild 1 to 5) | not yet | the beta's last feature, low priority ([#151](https://github.com/synpoox/pd2-resurrected/issues/151)); PD2's guild level types 46 and 50 come with them | [#339](https://github.com/synpoox/pd2-resurrected/issues/339), beta |
| Online play and ladder | not yet | multiplayer comes in the beta and after it (roadmap) | [#2127](https://github.com/synpoox/pd2-resurrected/issues/2127), beta |
| Guilds | not yet | cut in spec [#41](https://github.com/synpoox/pd2-resurrected/issues/41) with the online layer; the cut is reversed and guilds come with multiplayer ([#339](https://github.com/synpoox/pd2-resurrected/issues/339)) | [#339](https://github.com/synpoox/pd2-resurrected/issues/339), beta |
| Dclone's arena: the player arrives at a moved spot, not PD2's DS1 spawn | not yet | core-events moves the arriving player on level 170 to the `arrival` tile (`plugin/placements/dclone.cpp`, [#1260](https://github.com/synpoox/pd2-resurrected/issues/1260)); the owner wants PD2's DS1 spawn (2026-12-09). Lucion and Rathma already land at the default spawn, as PD2 does | [#3179](https://github.com/synpoox/pd2-resurrected/issues/3179) |

The Season 14 `skills.txt` missile references and `missiles.txt` child references identify these owners for the nonzero `LevRange` cells. D2R expresses the classic `Range + LevRange * lvl` calculation in `Range`. The table comparison establishes the missing level term in the port and leaves the live effect on each skill to verify.

- Sorceress Blaze and Uber Talic Blaze use `blaze2dotfiremedium` and `blaze2dotfiresmall` (1 per level).
- Sorceress and Act 3 mercenary Meteor use `firesmallmeteor` and `firemediummeteor` (25 per level), through `meteorcenter`, `meteorcenter2`, and `A3 Merc meteorcenter`.
- The Megademon map boss uses `megademonblazeMapBoss` (25 per level). Kanemith Blaze uses `kanemithblaze2dotfiremedium` and `kanemithblaze2dotfiresmall` (1 per level). `kanemithfirestormmaker` sets `LevRange` to zero, which is equivalent to the constant range.
- Rathma uses `rathmafiremedium`, `rathmafiresmall`, and `rathmafiredot` through his fire explosion, Bone Spear trail, and Teeth nova (1 per level). The map Nihlathak mob-spawn skill uses `rathmafiremedium_short` (1 per level).
- Uber Madawc uses `ubermadawccurseapply` and `ubermadawcowapply` (25 per level). `BruteMoltenBoulder` uses `brutemoltenboulder` (-1 per level). Iskatu Blizzard uses `iskatublizcenter` (15 per level).

The missile quantity and setup fields occupy offsets `0x18e` and `0x190` in the [classic missile record](https://github.com/ThePhrozenKeep/D2MOO/blob/master/source/D2Common/include/DataTbls/MissilesTbls.h). The matching direct byte loads at `D2Game.dll` RVAs `0xa3e80` and `0xb6da0` are in AI functions and read skill records (`+0xb98`, stride `0x23c`). They do not establish a missile quantity reader. The inspected potion hit routine at `ProjectDiablo.dll` RVA `0x3a8360` uses the missile table (`+0xb64`, stride `0x1a4`) and reads the hit sub-missiles and spawn parameters. Ammo decrement and projectile setup are separate paths that still need a positive trace.

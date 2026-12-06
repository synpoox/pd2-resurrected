# PD2's patch table against our ports: Patch records by feature, part 3 of 3

Part of the [PD2's patch table against our ports](README.md) index.
<!-- split by docs/features/core-rules/_split.py (#2867) -->

## Patch records by feature

### Undecoded D2Common patches

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 1: D2Common call `+0x182ec` (to `0x26f0`) -> PD2 `0x102fae10` | `+0x18280` | D2Common #10454 (+0x18280) builds a chat message; PD2 (installed `0x102fae10`, PD2.gpr `0x102fae00`) first sends a 5-byte client packet {0x2b, length} through D2Client +0x143e0 (pointer `0x105e083c`), then runs the copy | not needed | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848): PD2 client/server protocol for its chat; D2R's chat is its own | - |
| 2: D2Common `+0x1efe3`: `7f` -> `7d`<br>D2Common `+0x1eff5`: `7f` -> `7d` | `+0x1ef90` | +0x1ef90 (#10801): a tile/room grid lookup refuses an index equal to the size (two `jg` become `jge`) | not needed | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848): off-by-one crash guard, no rule change; D2R has its own bounds | - |
| 3: D2Common call `+0x2155d`, `+0x213fc` (to `0x251c0`) -> PD2 `0x102fb080`<br>D2Common `+0x252cd`: `03` -> `04` | `+0x21300`, `+0x21420`, `+0x251c0` | item colour (#10893) through installed `0x102fb080` (PD2.gpr `0x102fb070`): `transform_dye` (stat 477) tints the item; a unique with `item_shiny_appearance` (270) takes PD2's colour, Ormus' Robes (unique row 358) by its single skill's element; else 1.13c. +0x252cd: the quality switch takes a 5th case, crafted (with +0x25804) | missing | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848); dye: plugin/core-rules/item_rules.cpp (#1529); shiny: no table row sets stat 270 and the code only reads it; crafted: [#1998](https://github.com/synpoox/pd2-resurrected/issues/1998) | `0x3710d0` |
| 1: D2Common `+0x25804`..`+0x25807`: ptr PD2 `0x1030e290` | - | +0x25804: the 5th jump-table slot of the item colour switch (crafted) points at installed `0x1030e290`, a lazy stub to D2Common +0x252db, the magic and rare affix colour code | missing | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848); [#1998](https://github.com/synpoox/pd2-resurrected/issues/1998); D2R gives crafted its base or automagic colour; PD2 adds the prefix/suffix colours | `0x3710d0` |
| 1: D2Common `+0x26473`..`+0x26474`: `03ee` -> `9090` | `+0x26190` | +0x26190 item level requirement: the crafted bonus (10 + 3 per affix) is no longer added, so a crafted item needs the highest of its base and affix requirements | ported | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848); [#1866](https://github.com/synpoox/pd2-resurrected/issues/1866): plugin/core-rules/item/crafted_level_req.cpp | `0x376de0` |
| 5: D2Common `+0x2d2c9`: `8d` -> `e8`<br>D2Common call `+0x2d2c9(8d)` (to `0x2f772`) -> PD2 `0x102fb040`<br>D2Common `+0x2d2ce`..`+0x2d2d0`: `00003b` -> `c20400` | `+0x2d2c0` | +0x2d2c0 (#10459, act of a level) through PD2.gpr `0x102fb030`: reads the levels.txt act byte instead of 1.13c's fixed bounds (1, 40, 75, 103, 109) | not needed | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848): D2R and D2RLoader take a new level's act from levels.txt (levels 138-144 load in their act) | - |
| 3: D2Common `+0x334ac`..`+0x334cc`: `6a006a4456e8ba5600006a00..` -> `909090909090909090909090..`<br>D2Common `+0x334ac`: `6a` -> `e8`<br>D2Common call `+0x334ac(6a)` (to `0x56479eb1`) -> PD2 `0x103a37a0` | `+0x33110` | Units.cpp +0x334ac: the dual wield average of the two weapons' attackrate (68) is NOPed for 0x102fc0f0 (PD2.gpr 0x102fc0e0): a player takes the rate of the weapon with the higher 68 + item_fasterattackrate (93), the left on a tie; a monster keeps the average | ported | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848); D2R `0x35129c` and `0x3513ff` in `0x350b40` (core-rules byte patches); [#1867](https://github.com/synpoox/pd2-resurrected/issues/1867) | - |
| 8: D2Common call `+0x378eb`, `+0x379e6`, `+0x379fb`, `+0x37abb`, `+0x37b5f`, `+0x37c80`, `+0x37d00`, `+0x37d15` (to `0x376f0`) -> PD2 `0x102fbe10` | `+0x37840`, `+0x37920`, `+0x37a20`, `+0x37af0`, `+0x37c20`, `+0x37ca0` | +0x376f0 (8 sites, the act's environment light) through installed `0x102fbe10` (PD2.gpr `0x102fbe00`): for level 137 and up the light eases (PD2.gpr `0x1037f1a0`, installed `0x1037f210`) toward its levels.txt `Intensity`, or 1.13c's value when that is 0; when the act light's `+0x30` is set the target is 0 | not needed | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848); by analogy with [#1846](https://github.com/synpoox/pd2-resurrected/issues/1846) (closed: no visible difference on levels 109-136), not checked on levels 137+ | - |
| 3: D2Common `+0x3a74f`..`+0x3a750`: `4e5c` -> `ce90`<br>D2Common call `+0x3a75a` (to `0x3a280`) -> PD2 `0x102fae50` | `+0x3a740` | +0x3a740 (#10887, add a stat to a unit): PD2 (installed `0x102fae50`) takes the unit and reads +0x5c itself, returning on a null unit | not needed | [#1848](https://github.com/synpoox/pd2-resurrected/issues/1848): null-unit crash guard, no rule change | - |
| 19: D2Common call `+0x6ac1f`, `+0x6ac6a`, `+0x6acb5`, `+0x6ad00`, `+0x6ad4b`, `+0x6ad96`, `+0x6ade1`, `+0x6ae2c`, `+0x6ae77`, `+0x6aebc`, `+0x6af01`, `+0x6af3b`, `+0x6af77`, `+0x6afbf`, `+0x6afff`, `+0x6b044`, `+0x6b08c`, `+0x6b0d4`, `+0x6b122` (to `0x38a80`) -> PD2 `0x102fa820` | `+0x6abe0` | +0x6abe0 (19 sites): elemental min/max damage stats get their skill mastery (stats 329, 330, 357, 331, 332) added (0x102fa820) | not needed | D2R's missile fill `0x3c08a0` already adds the owner's mastery ([#1868](https://github.com/synpoox/pd2-resurrected/issues/1868)) | - |

### Charm "only one unique" rule

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 12: D2Common call `+0x27028` (to `0x24280`) -> PD2 `0x102fc590`<br>D2Common `+0x2703b`..`+0x27044`: `83fe01751b83fb047516` -> `90909090909090909090`<br>D2Common `+0x2704d`..`+0x27050`: `3d300200` -> `505355e8`<br>D2Common call `+0x27050(00)` (to `0x3d09ec55`) -> PD2 `0x1036e890`<br>D2Common `+0x27055`..`+0x27063`: `310200007e0985f675143b5d..` -> `85c0741a9090909090909090..` | `+0x26db0` | D2Common +0x26db0 (inventory placement): a charm (types 13, 221) in the inventory is checked by 0x10381970, and PD2's body-location exceptions for four item classes (0x1036e890) | deviation | Charm "only one unique" rule | - |

### Combat item stats

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 6: D2Common call `+0x38bc4`, `+0x391e3`, `+0x393ca`, `+0x3947d` (to `0x38a80`) -> PD2 `0x102fa650`<br>D2Common call `+0x39d99`, `+0x39f15` (to `0x39ce0`) -> PD2 `0x102fa940` | `+0x38b70`, `+0x391a0`, `+0x39380`, `+0x39430`, `+0x39ce0` | PD2's stat evaluator (0x102fa650) and item stat refresh (0x102fa940): equipped_eth, item_dmgpercent_pereth, inc_splash_radius_permissinghp (IR3) | ported | plugin/core-rules/item_rules.cpp (IR3) | - |
| 2: D2Common `+0x39da0`..`+0x39dac`: `8b44243050565557e893ebff..` -> `909090909090909090909090..`<br>D2Common `+0x39f1a`..`+0x39f26`: `8b54243052565057e819eaff..` -> `909090909090909090909090..` | `+0x39ce0` | +0x39da0, +0x39f1a: the 1.13c calls PD2's refresh replaces are NOPed | ported | plugin/core-rules/item_rules.cpp (IR3) | - |

### Table end

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 1: D2Common `+0x9e4e4`: `00` -> `68` | - | not the table's end: the array runs on, and this record's value is built at run time (`0x10115820`): one byte, `0x68`, the low byte of object 616 in act 1's object preset slot 135 ([Undecoded D2Common patches (extra records)](records-outside-range-3.md#undecoded-d2common-patches-extra-records)) | not needed | decoded with that block ([#1848](https://github.com/synpoox/pd2-resurrected/issues/1848)) | - |

### Client text

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 3: D2Lang `+0x92b2`..`+0x92b4`: `0fb608` -> `31c990` | - | D2Lang +0x92b2: movzx ecx,[eax] becomes xor ecx,ecx | not needed | client-only; D2R's own string code | - |

### Client UI

| Records | 1.13c function | Change | Status | Ours / evidence | D2R |
|---|---|---|---|---|---|
| 1: D2Win `+0xf2e2`: `05` -> `05` | - | D2Win +0xf2e2: writes the 5 that is already there | not needed | no change in this build | - |


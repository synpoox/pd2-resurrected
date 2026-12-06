# core-rules hook list: Work items

Part of the [core-rules hook list](README.md) index.
<!-- split by docs/features/core-rules/_split.py (#2867) -->

## Work items

Ordered by "Order and slice core-rules into work items" ([#25](https://github.com/synpoox/pd2-resurrected/issues/25)); placed into milestones, next to the P items, by [roadmap.md](../../roadmap.md). A work item is about one agent session. A `verify` check is
the first step of the item that builds its row; when D2R already matches, the item shrinks to data. Each build PR merges
when its game check, the table-diff gate and a code-review agent pass; the owner reviews P1, W1, [W2](https://github.com/synpoox/pd2-resurrected/issues/45) and the alpha 0.1.0 release.
Target: D2RLoader 1.4 (plugin ABI 5), whose own engine image (`0x69a774a9`, build 93847's code, the same code as loader 1.3.1's `0x6ab3782c`) runs with D2R 3.4 (95032) or 3.3 (93847) data; addresses are the image's, so one build serves both ([#1509](https://github.com/synpoox/pd2-resurrected/issues/1509)).

### M2: Amazon and Barbarian complete, the other classes on stand-ins

| # | Work item | Blocked by |
|---|---|---|
| W1 | Plumbing: installer, per-build RVA header, Split Throw server half (srvdo 189) moved into `core-rules` with its game check | none |
| [W2](https://github.com/synpoox/pd2-resurrected/issues/45) | Client-half example: Split Throw client half (cltdo 118), return missiles (sdo 38 -> 46, cdo 70 -> 78, shit 65), shared start srvst 79 | W1 |
| [W3](https://github.com/synpoox/pd2-resurrected/issues/46) | Stand-ins and data rows: `merge/` rules pointing each unbuilt rule's skill at the closest D2R function, "not yet" rows on the deviation list, all `data` rows | P1 |
| [W4](https://github.com/synpoox/pd2-resurrected/issues/42) | Investigation: what PD2's `PlrModes.cpp` changes (PD2 baseline or ProjectDiablo.dll) | none |
| [W5](https://github.com/synpoox/pd2-resurrected/issues/52) | Amazon: Lightning Bolt, Lightning Fury (srvdo 188, cltdo 117); starts with the 188 check | [W2](https://github.com/synpoox/pd2-resurrected/issues/45), P2 |
| [W6](https://github.com/synpoox/pd2-resurrected/issues/53) | Amazon group: Fire/Exploding Arrow hit (shit 63), Multiple Shot dmg 17 -> 20, Power Strike client half (cltdo 22, a 1-byte patch), Immolation client hit (chit 12, data) | [W2](https://github.com/synpoox/pd2-resurrected/issues/45), P2 |
| [W7](https://github.com/synpoox/pd2-resurrected/issues/50) | Nova and orb hits (shit 5, chit 4) | W1, P2 |
| [W8](https://github.com/synpoox/pd2-resurrected/issues/54) | Barbarian: Leap, Leap Attack (srvdo 153 -> 172, cltdo 97 -> 115) | [W2](https://github.com/synpoox/pd2-resurrected/issues/45), P2 |
| [W9](https://github.com/synpoox/pd2-resurrected/issues/55) | Barbarian: Double Throw (srvdo 154 -> 183, cltdo 98 -> 116, shit 30 -> 66, dmg 16 -> 21) | [W2](https://github.com/synpoox/pd2-resurrected/issues/45), P2 |
| [W10](https://github.com/synpoox/pd2-resurrected/issues/51) | Barbarian group: Bash (srvdo router 190), Find Potion/Find Item (srvst 70 -> 82, cltst 55 -> 62), Frenzy start (srvst 78) | W1, P2 |

### Alpha 0.1.0: every PD2 class complete

Spec [#85](https://github.com/synpoox/pd2-resurrected/issues/85). Owners come from PD2's `skills.txt` `charclass` and `missiles.txt` `Skill`; a rule shared by two classes belongs to
the earliest in the order Necromancer, Paladin, Druid, Sorceress, Assassin, and the later class checks it.

| # | Work item | Blocked by |
|---|---|---|
| [W11](https://github.com/synpoox/pd2-resurrected/issues/86) | Necromancer: Poison Dagger (srvdo 164 -> router 190, cltdo 102 -> 122, srvst 68 -> 32 as data, shit 61) | none |
| [W12](https://github.com/synpoox/pd2-resurrected/issues/87) | Necromancer: Blood Warp (srvdo 157 -> router 190, srvst 66 -> 80, cltst 56 -> 63) | none |
| [W13](https://github.com/synpoox/pd2-resurrected/issues/88) | Necromancer: Desecrate (srvdo 161 -> router 190, cltdo 101 -> 121) | [W10](https://github.com/synpoox/pd2-resurrected/issues/51) |
| [W14](https://github.com/synpoox/pd2-resurrected/issues/89) | Necromancer: Golem start (srvst 74), Revive event 32; the get-hit/block window went to [W34](https://github.com/synpoox/pd2-resurrected/issues/120) | none |
| [W15](https://github.com/synpoox/pd2-resurrected/issues/90) | Paladin: aura client start and do: no port, the Left Click Auras companion covers them (owner 2026-11-04) | none |
| [W16](https://github.com/synpoox/pd2-resurrected/issues/91) | Paladin: Charge (srvst 72, srvdo 180; cltdo 112 -> 37, cltst 57 -> 25, D2R's own) and the Charge/Whirlwind rule | none |
| [W17](https://github.com/synpoox/pd2-resurrected/issues/92) | Paladin: Holy Light (srvdo 176, chit 66), Fist of the Heavens client hit (chit 26 -> 71) | none |
| [W18](https://github.com/synpoox/pd2-resurrected/issues/93) | Paladin: Vengeance (srvdo 174), Joust (srvdo 162 -> 190) | none |
| [W19](https://github.com/synpoox/pd2-resurrected/issues/94) | Paladin: Holy Sword start (srvst 73), Smite start (srvst 75) and event 16, Run/Concentration window (D2R's own, logged) | none |
| [W20](https://github.com/synpoox/pd2-resurrected/issues/95) | Paladin: Blessed Hammer (sdo 40 -> 47, cdo 72 -> 80) | none |
| [W21](https://github.com/synpoox/pd2-resurrected/issues/96) | Druid: Arctic Blast and Inferno (srvdo 182, cltdo 111), channel take-over | none |
| [W22](https://github.com/synpoox/pd2-resurrected/issues/97) | Druid: Firestorm and the wall makers (srvdo 166 -> router 190, cltdo 119) | none |
| [W23](https://github.com/synpoox/pd2-resurrected/issues/98) | Druid: Gust (router 190), Hunger (srvdo 165 -> router 190) | none |
| [W24](https://github.com/synpoox/pd2-resurrected/issues/99) | Druid: Fire Claws (srvdo 175, cltdo 110), Spirit Wolf/Fenris start (srvst 77) | none |
| [W25](https://github.com/synpoox/pd2-resurrected/issues/100) | Investigation: Assassin finisher hook points (prg slots, cdo 69, chit 67, charge build and release) | none |
| [W26](https://github.com/synpoox/pd2-resurrected/issues/101) | Sorceress: Teleport (srvdo 155 -> router 190), Teleport blocked areas | none |
| [W27](https://github.com/synpoox/pd2-resurrected/issues/102) | Sorceress: Static Field (srvdo 160 -> router 190), Combustion and boss novas (srvdo 159 -> router 190, cltdo 100 -> 120), Inferno check | [W21](https://github.com/synpoox/pd2-resurrected/issues/96) |
| [W28](https://github.com/synpoox/pd2-resurrected/issues/103) | Sorceress: Fire Bolt, Ice Bolt, Blizzard, Chilling Armor bolt hit (shit 62), Chilling Armor event 3 (data) | none |
| [W29](https://github.com/synpoox/pd2-resurrected/issues/104) | Assassin: finisher server half (srvdo 170 -> router 190, srvprg 171 -> 184, 172 -> 185, 39 -> 186, 139 -> 181) | [W25](https://github.com/synpoox/pd2-resurrected/issues/100) |
| [W30](https://github.com/synpoox/pd2-resurrected/issues/105) | Assassin: finisher client half (cltprg 106 -> 127, 107 -> 128, chit 67, cdo 69 -> 79) | [W29](https://github.com/synpoox/pd2-resurrected/issues/104) |
| [W31](https://github.com/synpoox/pd2-resurrected/issues/106) | Assassin: Dragon Flight (srvdo 178), Psychic Hammer damage (dmg 15 -> 22) | none |
| [W32](https://github.com/synpoox/pd2-resurrected/issues/107) | Assassin: Blade Fury fragment (shit 34 -> 69, chit 6 -> 68, dmg 19), channel check | [W21](https://github.com/synpoox/pd2-resurrected/issues/96) |
| [W33](https://github.com/synpoox/pd2-resurrected/issues/119) | **Rush.** Melee splash (srvdo 163: proc_SplashDamage, Golem Splash, Skeleton Splash): item_splashonhit, Frenzy and Tiger Strike's splash radius ([W10](https://github.com/synpoox/pd2-resurrected/issues/51)) and Revive's event ([W14](https://github.com/synpoox/pd2-resurrected/issues/89)) cast it | none |
| [W34](https://github.com/synpoox/pd2-resurrected/issues/120) | Get-hit/block end window and cast/sequence delay (every class, PD2 gate B): find the writer of the cast stamp at PlayerData + 0x16c first ([necromancer-w14.md](../../research/skills/necromancer-w14.md)) | none |
| [W35](https://github.com/synpoox/pd2-resurrected/issues/125) | Melee splash: the current skill's damage (kicks, Concentrate; Smite's shield damage left), the radius's mastery term and weapon -1 ([#125](https://github.com/synpoox/pd2-resurrected/issues/125), [w35](../../research/skills/w35-melee-splash-extras.md)) | [W33](https://github.com/synpoox/pd2-resurrected/issues/119) |

### After the cut, by rows unlocked per session

1. Router slot: built in [W10](https://github.com/synpoox/pd2-resurrected/issues/51) as srvdofunc 190 (dispatching by skill id; Bash first). Further rules join it.
2. The 4 dead item events and the remaining shared hit-function groups.
3. Class-themed item rules (Ormus' Robes): built in [P12](https://github.com/synpoox/pd2-resurrected/issues/108), with skill on cast for every cast-skill item. The remaining item rules are bundled into [IR1](https://github.com/synpoox/pd2-resurrected/issues/189)-[IR8](https://github.com/synpoox/pd2-resurrected/issues/243) ([item-rules.md](../item-rules.md), [#158](https://github.com/synpoox/pd2-resurrected/issues/158)); skill on cast moved to the Cast Triggers companion in [IR2](https://github.com/synpoox/pd2-resurrected/issues/237).
4. Monster and boss kits, then cube ops: the kits a fight uses join its UB item, the rest are [W36](https://github.com/synpoox/pd2-resurrected/issues/244) ([#210](https://github.com/synpoox/pd2-resurrected/issues/210)).
5. Investigations: phasing, a3q5, SkilPal/SUNITNPC, PerfectShrine, charm rule, cube op 30/31. a3q5, SkilPal/SUNITNPC,
   PerfectShrine and the death handler are [W37](https://github.com/synpoox/pd2-resurrected/issues/245); decoded in [w37-server-rules](../../research/pd2/w37-server-rules.md); PerfectShrine is built ([#1143](https://github.com/synpoox/pd2-resurrected/issues/1143)); the other builds, `.set-home` and `skilldelay` are [W38](https://github.com/synpoox/pd2-resurrected/issues/246) ([#210](https://github.com/synpoox/pd2-resurrected/issues/210)).

A rule that doesn't fit a slot uses a router on that table, keyed by the id its function receives; with no key it is cut
and listed. Slot sizes and free ranges per table: [skill-function-tables](../../research/skills/skill-function-tables.md).


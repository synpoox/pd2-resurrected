# Deviation list: semantic audit handoff (2026-12-09)

Audit of every row in [deviations/](../deviations/README.md) on `docs/deviation-reconciliation` at 12064f10 (origin/next
34a69cf2 + Haiku's mechanical row move). Read-only: no row, issue or code was changed. This file is the remediation brief
for the next lane.

Terms used below: **implemented** = code or data merged at 34a69cf2 (cited by file:line or commit); **runtime-verified** =
a game-check result posted on an issue or PR (cited). A closed issue alone was never taken as proof. "Gate row" = a row
in [10-gate-patterns.md](../deviations/10-gate-patterns.md) that names the deviation word for word.

## Baseline

- `py -3 tools/pd2_diff.py --scope alpha` on 12064f10 with the pinned toolkit (fc2a4465) and D2R data 93847: **pass**,
  0 open, 15263 cells; 48 cut, 27 not yet, 252 approximated (327 rows, 136 Gate rows).
- Parser check (same rules as the toolkit's `deviations()`): every Gate name matches one row; no bad status; no duplicate
  names; every row sits in the file its status names.
- 12064f10 is purely mechanical: 44 row lines moved byte-identical, 4 trailing blank lines dropped, nothing lost.
  `test_deviation_tables.py` and `test_layout.py` pass.


## Dead gate patterns (technical-gate findings)

Patterns in 10-gate-patterns.md were matched against the 15263 cells the gate sees on 12064f10 (script:
monkeypatched `D.triage`, D2R 93847). A Gate row that matches **no cell** exempts nothing; its deviation may still be
real (engine behaviour the excel gate cannot see), so the fix is to drop the Gate row, not the deviation row, unless the
row itself is retired below.

Gate rows matching zero cells (drop the Gate row; keep or retire the deviation row per its own finding):

- Act 1 mercenary wields bows, crossbows and quivers (03 auditor: behaviour equals PD2's; row exists only for the gate,
  which now sees nothing: **retire row and Gate row**)
- Inferno, Arctic Blast: the caster's frame events
- Inferno, Arctic Blast: the client's flames
- Firestorm and wall makers: the makers' seed
- Desecrate: the corpse timer
- Desecrate: the fallback levels
- LucionNova, LucionDash, LucionPunish
- Melee splash: Smite's shield damage and the off-hand radius rules

Gate rows with some dead patterns (prune the listed patterns only; the rest still match):

| Gate row (exact start) | Dead patterns |
|---|---|
| Act 3 and Act 5 mercenaries take PD2's weapon types | `monstats.act3hire.*armitemtype`, `monstats.act5hire1.*armitemtype`, `monstats.act5hire2.rightarmitemtype`, `itemtypes.mwa3.*` |
| Greiz no longer offers the Holy Freeze Act 2 mercenary | `hireling.100/34/*.seller`, `hireling.100/34/*.act` |
| PD2's level types, their DT1 files and the PD2-only presets' Dt1Mask | `lvltypes.36.*`, `lvltypes.38.*`, `lvltypes.39.*`, `lvlprest.uberdiablolvl.dt1mask`, `lvlprest.frozen forest map.dt1mask` |
| Belts and body locations keep D2R's values | `bodylocs.*` |
| PD2 inventory table: the player grid is PD2's 10x8 | `inventory.<class>*.*` for amazon, sorceress, necromancer, paladin, barbarian, druid |
| The Scroll of Inifuss and the Key to the Cairn Stones keep D2R's read flags | `misc.bks.pspell` |
| PvP maps and the Monastery map never drop | `misc.t61.spawnable`, `misc.t62.spawnable` (rows gone since #2376) |
| PvP maps and the Monastery map: no item spell | `misc.t61.pspell`, `misc.t62.pspell` |
| PD2's map system: the map items (t1me-t3me, unique, dungeon and PvP maps) | `magicprefix.champion's.*`, `magicprefix.{flaming,ember,smoldering,hibernal,snowflake}#5.*` |
| A corruption that makes a new item ("destroyed" -> rare, map -> unique) | `cubemain.random rare*.mod [12]*`, `cubemain.t[123] > *.mod [12]*` |
| PD2's map and uber levels that stay cut | `misc.t41.len` |
| Dt1Mask of lvlprest `Realm Of Torment`, ... | all four `lvlprest.*.dt1mask` listed |
| levels `DrawEdges` is 0 in every PD2-only area of Act 5 | `levels.pd2 pandemonium finale.drawedges` |
| Uber keys: item spell 19 and the arena level they open | `misc.ubtm.len`, `misc.luca.len`, `misc.rtma.len` |
| Tooltip order: Corrupted, Area Level, density, ... | `itemstatcost.cartographer_map_{level,density}.descpriority` |

Gate implication: removing dead patterns cannot fail the gate (they cover nothing). Re-run the gate on the D2R build CI
uses before merging, since a pattern can be live on one build and dead on another.

Gate rows that map to **not yet** rows (valid, but they exempt cells for unbuilt work; keep until the work item lands):
PD2 skill column general; PD2 missile columns LevRange, Qty and SpecialSetup; PD2 weapon spell columns stat1-3...;
Guild halls (Guild 1 to 5); Force Move; PD2 object operate functions; Sharptooth's Armageddon; PvP maps and the Monastery
map: no item spell; State remove function 12 (`skilldelay`).

Rows that reach functional parity but must stay because the gate still sees live cells: Act 2 mercenary wields spears
and polearms; Embersworn is unspawnable...; Armageddon Blade's code and nine properties... (03 auditor: result equals
PD2's). Optional: say "same result as PD2" in Why. Do not delete them.

## Row findings: 03-features-approximated-1.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| Diablo Clone's uber arena (level 145) | Redundant, stale name | Implemented: `plugin/core-events/uber_entry.cpp:368-375` (key opens 170, refused without the DS1); 08 "Uber keys: item spell 19 and the arena level they open" already says it | Delete; fold any extra wording into 08 "Uber keys..." | No Gate row | - |
| Arena arrivals (Diablo Clone, Lucion, Rathma 1) | Stale (Cartographer arena, (4,7)) | Implemented: `uber_entry.cpp:210-233`; `plugin/placements/dclone.cpp:22` arrival (15137, 6522) on level 170 (PD2's own DS1) | Rewrite: Dclone lands at the `arrival` tile on 170; drop Cartographer text | No Gate row | **Owner:** keep the arrival move on PD2's own 170 DS1, or land at the DS1 spawn as PD2 does (unverified where that spawn is) |
| Stat display: itemstatcost rows that show a D2R string | Work item bare "P2" | P2 = id remaps (PR #40); real item #67 (cited in Why) | Work item -> #67 | Gate matches name only: none | - |
| Stat display: the oskill and class-skill lines keep D2R's strings | Work item bare "P2" | #116 | Work item -> #116 | none | - |
| Lucion is hovered by a fixed hit box | Stale since #3163 | 7379dbd1 ships Lucion's own HD model and Legacy art; `monstats2.txt:728` still `noGfxHitTest`=1 | Rewrite tail: new art ships; whether sprite hover now works is unproven | Gated (`monstats2.Lucion.*`): keep name | Optional issue: test hover without `noGfxHitTest` |
| Lucion's new HD and Legacy art draws one | Wrong ref | "#570" here is an unrelated PR; the art item is toolkit #570 | "(#570)" -> "(toolkit #570)" | Gated: name unchanged | - |
| PvP maps and the Monastery map never drop | Stale | misc `t61`/`t62` rows gone (#2376); only `uba` remains; "drop again since MS2" is Cartographer-era | Rewrite around what is left (`uba`) or retire | Two Gate rows carry dead `misc.t61/t62` patterns (above); a rename updates both | - |
| HD pictures of PD2's 219 own item DC6 | Count likely stale | PR #1594 (#1584) replaced most custom pictures; #1545 (open) replaces PD2-team art | Recount and update | No Gate row | - |
| Base inventory artwork for equipment | Stale wording | PR #1594 shipped new quiver designs; Why reads as a task | Rewrite as state | Gated: edit Why only | - |
| PD2's corrupted zones: D2R's Terror Zones stand | Stale + missing | PR #2310 (#2302, owner request) removes Heralds via `files/data/hd/global/excel/desecratedzones.json`; no row says so; "rotation and bonuses not yet compared" has no work item | Add the Heralds change; give the comparison clause an issue or drop it | No Gate row (JSON) | **Owner:** is the rotation/bonus comparison wanted? |
| PD2 table hiredesc is not shipped | Redundant with "Hireling descriptions: D2R's hirelings keep D2R's HireDesc" | same mechanism (`hiredesc_<code>` strings) | Merge into one row | Both gated: move patterns to the kept name | - |
| The uber levels' waypoints are never spawned | Ids are PD2's only | Port ids 170, 224-226, 136, 145: `placements/dclone.cpp:17-18`, `rathma.cpp:15-17`, `miniubers.cpp:15`, `uber_entry.cpp:518-527` | Add port ids or say "PD2's" | No Gate row | - |
| Map boss swap: Uber Tristram's area test | Stale + partly redundant | `map_open.cpp:100-140` keeps only Lucion (227) and Tristram (136); Imperial spawns moved to `maps/native_area.cpp:260-283`, covered by "Native map boss swap: Kamyr's spawn"; #527 closed not planned | Trim to Tristram + Lucion; 181->136, 194-196->227; drop Imperial text; rename; Work item #614/#2369 | No Gate row | - |
| Unique map boss deaths: portals and drops | Stale, redundant, contradictory | Cartographer MS7b/c code deleted (01 row, #527); live code `maps/native_unique.cpp` (#2364) covered by "Native unique maps: boss drops'..." and "...: portals"; row's 99/90 drop level contradicts `native_unique.cpp:150-170`; Kamyr's level is 212 (`native_area.h:122`), not 190 | Delete; move the one live fact (random-unique draw vs PD2's 20/40-miss stop, `native_unique.cpp:172`) into "Native unique maps: boss drops'..." | No Gate row | - |
| The Outer Void: in-level portals, step drops | Stale refs, moot caveat | Code `native_unique.cpp:14-20,83-105,286-316` (#2364, #2477, #2479); second map per game refused (`maps/native_open.cpp:61-63`) | Work item -> #2364; drop the second-map sentence | No Gate row | - |
| Zhar's seals: portals, tomes, progress | Stale ids/refs | `maps/native_zhar.cpp:1-16`: hub 197, wings 198-200; counter `NMZP` (`native_unique.h:97`), not `MZHR` | Fix ids, counter, Work item -> #2364 | No Gate row | - |
| Map event Horazon: what PD2 does besides | Dangling pointer | points at 02 "Map stats: the HUD's map stat panel" which is now built (see 02) | Repoint after the 02 fix | No Gate row | - |
| Holy Sword parry | Unknown may be resolvable | 1.4.0 dump + D2RCore Ghidra project now exist | none now | - | Optional RE issue |

## Row findings: 07-engine-approximated-1.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| Skill on cast (`item_skilloncast`, 62 live item rows | Redundant with 08 "Skill on cast and skill on block: D2R's item event 20"; stale "still need live verification" | **Runtime-verified:** #2540 comment 2026-12-05 (Cast Triggers 1.2.0, 1.4.0-beta, Slot4: cast and real-block procs, save/re-enter, controller, hosted join); #1522 owner pass on 1.3.1. Unverified: directional aim, block attacker descriptor, hosted-observer view | Merge into the 08 row; delete this one | This row has no Gate row; the 08 row does (keep its name) | Optional narrow issue for the unverified parts |
| Dye tint: the 35 cube rows that set `transform_dye` | Stale; work item #190 dropped | Implemented `plugin/core-rules/item/dye_tint.cpp` (PR #1566, #1529); runtime-verified PR #1566 game check (Slot4, HD, Hell, PASS) | Rewrite as HD-only approximation (HD multiplies RGB, PD2 shifts palette); link #1529 | No Gate row | **Owner:** is the HD tint parity (delete) or an approximation (keep)? |
| Lucion's Overseer AI: the target distance | Stale sentence | No 20-frame timer left in `plugin/core-events/lucion_ai.cpp` (PR #513); runtime-verified #512 last comment (Slot10) | Drop the "20-frame AI timer (#502)" sentence | No Gate row | Watch open #3164 (A2 5 vs 15 frames; unverified vs PD2, no row yet) |
| The final pair's shared life: the boss slots | Stale mechanism + missing gap | `plugin/core-events/rathma_life.cpp:10-12,49-50` (7d1b212c, #2689): Combat damage listener + timed-state listener, not the old D2RCore/poison wraps; listener sees 6 damage types, PD2 also halves 3 leech types | Rewrite; add the leech-type gap | No Gate row | - |
| Charm "only one unique" rule | Name stale; body says parity | #1288/PR #1291 removed the rule; rows 5-8 gap already in 04 "PD2 inventory table..." | Delete, or rename to the residual "twins D2RCore would refuse" clause (unverified vs PD2) | No Gate row | - |
| Berserk's aurastats per swing (srvdo 9) | Redundant | Same fix is `docs/pd2/origin-bugs.md:25` (#1900/#1904); PD2 bug fixes live there, not here | Delete | No Gate row | - |
| Demonic cube reroll of unique and set items | Missing open issue | Host-only: `plugin/core-rules/cube_rules.cpp:403-405`; open #2134 | Add #2134 | Gated: keep name | - |
| Blade Fury's fragment (shit 34 -> 69): split fragments on other clients | Missing open issue | open #2139 | Link #2139 | No Gate row | - |
| Teleport, Blink, LucionBlink, Mon Bloodwarp; Blood Warp: the regen list | Missing open issue | packet 0x83 gap tracked by open #2138 | Link #2138 | No Gate row | - |
| Hunger; Static Field: the debuff's monster refusals; Frozen Armor and Enchant on allies | Same 0x83 gap, untracked | #2138 names only Teleport and Blood Warp | Link #2138, or widen #2138 | No Gate row | Widen #2138 text |
| Kicks; Dragon Flight: the target; Holy Light: two players | Work item "later release" | no other approximated row uses it | "core-rules" or a real issue | No Gate row | - |
| ZharCloak can cast in Cloak of Shadows restricted | "pending owner approval" with no tracker | `uber_cloak_restriction.cpp:60,65`; #2298 closed by PR #2774 | Reword as deliberate keep, or open a decision issue | No Gate row | **Owner:** should ZharCloak follow PD2's veto? |
| Missile Next Hit Delay; Monster Whirlwind keeps D2R's hit roll; Dclone's soul pillars | Status policy | Owner-chosen keeps (#2011 doc, #2015, pillar request) sit under "approximated"; README says cut = left out on purpose | Optional: README note that deliberate keeps stay approximated, or move to 05 | Pillars row gated; moving files is gate-neutral (gate reads the whole folder by name) | **Owner (policy):** are owner-chosen keeps "cut" or "approximated"? |

Side note (not a row): `plugin/core-rules/skill/whirlwind.cpp:8` cites the retired `docs/deviations.md` path.

## Row findings: 08-engine-approximated-2.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| Skill on cast and skill on block: D2R's item event 20 | Stale ("Live cast and block proc checks are pending") | Runtime-verified #2540 (above) | Replace with the #2540 result + the narrower unverified list; absorb the 07 and 06 rows | Gated: keep name | - |
| Inventory hotkeys | Stale in 5 points; contradicts 06 | Implemented `plugin/core-ui/hotkeys.cpp:1-16` (#1698 owner rules, #2187, #2651, #2950); `docs/features/inventory-hotkeys.md:9-12`: Ctrl+right drops with any panel; Cube move with Cube closed; identify by Almanac, tome (not its last charge) or scroll; sounds; gems/runes/maps to their tabs/pages; Cube moves cap at 50 (#2899). No runtime proof found after #2950 | Rewrite from inventory-hotkeys.md; cite open #2130 (TCP client) | No Gate row | Link #2130 |
| `.set-home` start town | Stale storage | #2793: preference in pd2r-player.sqlite3 per character UUID (`plugin/core-rules/set_home.cpp:9,22`, `docs/player-persistence.md`); guests need authenticated TCP/IP. Runtime-verified only in the file era (#1144 table) | Rewrite storage + guest admission | No Gate row | Optional re-check after #2793 |
| Lock Inventory | Partly stale | #2181, `docs/features/inventory-lock.md:29-33`: only charms are locked; other items in rows 5-8 move; runtime-verified #2710 closing comment (host + guest, 1.4.0-beta, PR #2775) | "locks charms in rows 5-8; other items there stay movable" | No Gate row | - |
| Stackable items / item quantity | Missing open issue | TCP client gets no split (`stack_split.cpp:10-11`); open #363; controller split `controller_split.cpp` (#1442) unmentioned | Cite #363; mention controller split | No Gate row | - |
| Monsters Remaining | Missing open issue | `monsters_remaining.cpp:18,33`; open #2132 | Cite #2132 | No Gate row | - |
| Tooltip order: Corrupted, Area Level, density | Body omits gated stats; stale "Cartographer's" | Gate row also exempts `dclone_clout`, `maxlevel_clout`, `dev_clout`, `rathma_clout` descpriority; Cartographer retired (#2367); 2 dead patterns (above) | Name the clout stats (or drop them from the Gate row if equal to PD2, unverified); reword | Gated: keep name | - |
| Catalyst marker stat map_force_event: 6 param bits | Stale cause "(Cartographer's native map base)" | data still 6/6 bits | Reword to native maps (core-events) | Gated: keep name | - |
| Missile skills on D2R's Teeth path: calc3 | Inaccurate list | TraitorBossStunSpear is srvdofunc 190, not 8; ArcherBossBoomerShot (8, calc3 2) unlisted (unverified intent) | Fix the list/wording | Gated (covers `TraitorBossStunSpear.calc3`): keep name | - |
| Cursed boss mod (umod 7) proc chance; Fists of Fire meteor: center row hits as SrvHit | Work item not a link (#1918, #3142) | - | Make links | Gated: keep names | - |

Possible missing rows (unverified): `/noexp` (and any `/played`, `/age`) built as `/` commands with SQLite storage, like
`.set-home`; PD2 string `.noexp` confirmed in `docs/features/core-rules-inventory.md:25`.

## Row findings: 01-features-cut.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| Tooltip ranges beside the item's actual ... and the six other #2687 roll-range rows | Redundant (7 rows, one Why); status unproven on 1.4 | #2687 closed; keys in the mod's d2rloader.toml (#2677); no 1.4 game check of `item_stat_ranges` found | Merge the 7 rows into one after a check; status follows the check | No Gate rows: merge/rename free | **Owner:** re-port roll ranges or accept the loss; game-check issue for `item_stat_ranges` on 1.4 |
| Uber Ancients kill credit | Redundant | #2796 restored the counters; "encounter remains cut" repeats `Uber Ancients (uba, ...)` | Delete | none | - |
| PvP modifiers and battle-royale checks | Redundant | same scope as "PvP: PD2's PvP Map, Pvp Map 2 and BR Arena, and every PvP rule" | Fold into that row | none | - |
| PD2's panel art (26 panel DC6) | Stale | "comes back with #340"; #340 closed | Drop the clause | none | - |
| PD2's map system: the map items (t1me-t3me, unique, dungeon and PvP maps) | Name contradicts body | affixes, stats, tiers, recipes, drops, area rules are native now (#2370, #2373, #2374; 03/04 native-map rows); only the `t`-code items and Cartographer-only affixes are cut | Rename to the `t`-code items + Cartographer-only affixes | **Gated:** rename the Gate row word for word; also prune its dead `magicprefix` patterns | - |
| PD2's AutoMap.txt rows: D2R's table is kept | Stale | calls 170 "the hidden 2.5D test level"; levels Id 170 is Dclone's live fortress | Reword the 170 clause | none (text) | - |
| PD2's level types, their DT1 files and the PD2-only presets' Dt1Mask | Stale; contradicts 02 | "five Barricade files appended to Act 5 - Siege" gone from lvltypes.txt since Cartographer retired (added 68794cf1); guild types 46/50 "stay cut" vs 02 "Guild halls" not yet | Drop Siege clause; align guild wording | **Gated:** prune dead `lvltypes.36/38/39` etc.; check `lvltypes.act 5 - siege.file *` still needed | **Owner:** guild level types cut or not yet (see Guild halls) |

## Row findings: 02-features-not-yet.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| PD2 skill column general | Work item closed | UR4 #202 closed; only checkfunc/nocostinstate settled (PR #404) | New research issue as work item | Gated, unchanged | Open issue |
| PD2 missile columns LevRange, Qty and SpecialSetup | No issue | Work item "core-rules" | Link an issue | Gated, unchanged | Open issue |
| PD2 weapon spell columns stat1-3, calc1-3 | Work item closed | IR5 #240 closed | New work item (or reclassify on evidence) | Gated, unchanged | Open issue |
| Map items and the PD2 map system (area ...) | Stale, redundant | MS4/MS5 done; MS7 #221, MS11 #225 not planned; native maps covered by 01 cut row and 03/04 native rows | Delete | none | - |
| Map stats: the HUD's map stat panel | Built (not yet is wrong) | Implemented `plugin/core-events/maps/native_map_panel.cpp:1` (#2724, PR #2728); runtime-verified by the owner's Slot 5 comment on #2724; shows in the Terror Zone HUD field, not PD2's packet 0x55 panel | Move to 03/04 as approximated (HUD field, not PD2 panel); repoint 03 "Map event Horazon" | none | - |
| Season trophies and "of Clout" uniques | Vague work item "beta run 2" | rows spawnable 0 (uniqueitems.txt:453, :462); `Maxlevel Trophy` unnamed | Work item -> #2127 | none | - |
| Guild halls (Guild 1 to 5) | Vague work item "beta" | #339 open | Work item -> #339 | Gated, unchanged | see 01 lvltypes |
| The Warlock redesign: alpha 0.1.0 ships | Stale | WL1-WL4 (#233-#236) closed; open epic #2983 (#2993-#2996) | Reword; Work item -> #2983 | none | Warlock lanes belong to the other orchestrator: route the edit through it |
| The rest of the core-rules order after | Work items all closed | W36-W38 (#244-#246), UB2-UB7 (#227-#232) closed | Delete, or list only items still open | none | - |
| Online play and ladder | Vague work item | #2127 open | Work item -> #2127 | none | - |
| Controller: PD2's own screens and binds | Misclassified; missing cut rows | #340 closed; `docs/controller.md:63-82` most binds covered; owner cut dead zone and button style (#340 comment 2026-11-18); resync cut (`controller.md:75`); multi-buy not built (`controller.md:79`, #1514 closed) | Split: cut rows for dead zone, button style, resync; approximated for the rest; multi-buy stays not yet with an open issue | none | Open multi-buy issue. **Owner:** confirm what remains not yet |
| The key drop rule's odds doubling on a monster with stat 493 | **Live gap**, stale Why | Fortify now sets the stat (port id 546: `maps/native_area.h:212`, `native_stats.cpp:263-266`); `plugin/core-events/key_drops.cpp:117-118` never doubles; #1600 closed | Fix Why (546, "set on fortified native-map monsters"); new work item | none | Open a parity bug (pre-approved class) |
| Unique map and dungeon readers left out | Partly built; work items closed | Unique maps and Outer Void: `maps/native_unique.cpp:1-22` (#2364); dungeon boss swap `native_area.h:85-115`; boss blockers not ported (`objects.txt` bossblocker_*_warp OperateFn empty); #527, #533 closed not planned before native maps | Narrow to boss blockers (OperateFn 9) | none | **Owner:** boss blockers cut or not yet; open issue if not yet |

## Row findings: 05-engine-cut.md

No findings (5 rows).

## Row findings: 06-engine-not-yet.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| Force Move | No issue | skills.txt blank; "third-party plugin" | Link an issue or name the plugin | Gated, unchanged | optional |
| PD2 object operate functions | Mixed status | MS2/MS8 closed; `Sacrifice Altar` OperateFn 35 built; Uber Ancients statues and PvP tomes serve cut content (#153, #151); boss blockers remain | Split: Sacrifice Altar approximated; statues/tomes cut; boss blockers per owner | **Gated** (`objects.Sacrifice Altar.OperateFn`): each new name needs its own Gate row; cell counts move between statuses | Same boss-blocker decision as 02 |
| Sharptooth's Armageddon | Work item closed | IR5 closed; missiles 56/55/67 present; no game check | New check issue | Gated, unchanged | Open issue |
| Skill on block (`item_skillonblock`, 5 live rows) | Built, redundant | Same event 20 as 08 "Skill on cast and skill on block..."; companion `companions/manifest.json:90-99`; runtime-verified #2540 | Delete (08 row absorbs it) | none | - |
| PvP maps and the Monastery map: no item spell | Misdescribed, misclassified | t61/t62 gone (#2376); only `uba` (misc.txt:244, Uber Ancients Map) left, its encounter cut (#153); UB3 closed | Rename and set cut, or fold into "Retired PD2 Uber Tristram and Uber Ancients items" | **Gated:** rename Gate row; drop dead `t61/t62` patterns; `uba.pSpell` cell moves not yet -> cut | - |
| Map events and invaders (AiThink4, `MapEventNotify*`) | Stale, redundant | built: 03 native map events, 04 Invaders rows (MS10); MS11 not planned | Delete | none | See Invader AI below |
| Loot allocation | Vague work item | multiplayer only (`docs/features/core-rules/server-rules-1.md:18`) | Work item -> #2127 | none | - |
| Act 3 quest 5 patch | Not a deviation | `docs/research/pd2/w37-server-rules.md:30-38`: already native | Delete | none | - |
| Skill palette, NPC patches | Built | same doc :44-64: SkilPal = Charge (W16), SUNITNPC = IR5 | Delete, or narrow to "NPC skill-bar use: verify" | none | Check issue if kept |
| Player death handler and two more PlrModes | Not a deviation | same doc :94-116 | Delete (PvP parts already cut) | none | - |
| State remove function 12 (`skilldelay`) | Work item closed | W38 closed; W37 says "still verify"; no plugin code | New verify issue | Gated, unchanged | Open issue |
| Shift-click identify with a Tome of Identify | Built, contradicts 08 | Implemented `plugin/core-ui/hotkeys.cpp:5,16,279` (8361ceac, #1698/#1702): Almanac, tome (not last charge) or scroll; no game-check comment found | Delete; keep the last-charge limit in 08 "Inventory hotkeys" | none | - |

Unverified (flag for the remediation lane): "Sunder charm drops" (cut) changes the `Sunder Charms` TC
(treasureclassex.txt:1149) and uniques' `spawnable` with no Gate row of its own; check which pattern covers those cells.
`merge/standins.tsv` labels lines "Map items", no longer a row name (check whether any tool reads it).

## Row findings: 04-features-approximated-2.md

| Row (exact start) | Finding | Evidence | Required change | Gate | Issue / owner |
|---|---|---|---|---|---|
| levels `Teleport` 3 (Realm of Terror, Sanctuary Of | Stale ("no level opens yet"); gap now live | Native levels open (`maps/native_open.h:116-122`, `native_area.h:147-153`); mod `Teleport` 1 on 189/194/212/231 vs PD2 3; blocker objects back (`objects.txt:634-636`); `teleport.cpp:48` has no blocker check | Reclassify: not yet for 189/194/212 with a work item; Monastery Map (231) stays cut | The gate sees **no** `levels.*.teleport` cell on 12064f10 (checked), so no Gate change | Open parity issue (pre-approved class; #1230, #1232 closed) |
| Palace's `Dt1Mask` is 19, not PD2's 67 | Stale value | `lvlprest.txt` Palace Dt1Mask is 531 since f5e5c062 (#3088, +512 blank-tile DT1) | Say 531 (19 + blank-tile bit) | **Gated:** the name contains "19": a rename edits the Gate row word for word | - |
| Dt1Mask of lvlprest `Realm Of Torment`, `Pit Of Despair` | Parity reached for 4 of 6 | Realm Of Torment, Pit Of Despair, Void Event Map, DiamondGates equal PD2; Ureh City Map and Nemyr Monastery still differ; the 4 patterns are dead (above) | Narrow to Ureh City Map and Nemyr Monastery | **Gated:** drop the 4 dead patterns and rename both rows in one PR | - |
| PD2's map DS1 files: each restored map's lvlprest | Contradictory | 132 PD2 DS1s ship under `files/data/global/tiles/pd2r25d/` (66f9e13a, #2517); row says none ship | Restate: DS1s ship; HD draws prebuilt 2.5D models; only `File1`-`File6` paths differ | **Gated** (`lvlprest.*.file*`): keep name | - |
| Map tiers: each of the 40 original maps | Stale (Cartographer, `maps.txt`) | No `maps.txt`; magic refusal in `core-rules/item/map_items.cpp:1-6`; `t1m` under `cmap` still differs | Rewrite to native levels; keep the `t1m`->`cmap` residue | **Gated** (`itemtypes.t1m.Equiv1`): keep name | `docs/features/map-system.md:17` repeats the stale `maps.txt` text |
| Map drops: `Map Tier 1-3`, `T1-T3 Map Drop` and | Caveats reached parity | native-map monsters carry PD2's map TCs; Anya's Hell reward in `maps/anya_maps.cpp` (part 240); d2r-tools#538 closed | Delete the Cartographer caveats; delete the row if the 8/8/9 vs 10/10/9 tier counts (`map-system.md:81`) are not a deviation | No Gate row | **Owner:** do the residual tier counts count as a deviation? |
| Uber ingredient drops: dcso and dcbl come from | Stale; likely regression | `treasureclassex.txt` has no `dcbl` (checked); `Map Boss T<n> Blood` wrappers removed in 66f9e13a; dcbl only from Outer Void step drops (`maps/native_unique.cpp:85-88`); PD2's `map_glob_boss_dropubermats` has no StatDrops entry (`native_area.h:197-211`) | Remove the wrapper/1-in-9 text; state dcbl's real source | Gated patterns cover only dcso cells: text edit safe; a rename edits the Gate row | Open bug "dcbl lost its map-boss source". **Owner:** restore the 1-in-9 dcbl wrapper on native map bosses? |
| Invader AI: invaders run their table AIs | Work item dead | MS11 #225 closed not planned ("deferred to the beta", owner 2026-11-08, consolidated into #224, also closed); `maps/invaders.cpp:7-8` registers no think; `docs/features/map-system.md:127,209` and the roadmap still point at MS11 | Drop "PD2's brain replaces them in MS11"; state the deferral | No Gate row | **Owner:** open a beta issue for PD2's invader brain, or keep table AI permanently (no work item)? |
| Invaders map event: spawn and drops | Host-biased, untracked | missile/pet/cheat kills drop for the first player (`invaders.cpp:524`); no issue under #2127 | Cite a new issue | **Gated:** keep name | Open multiplayer bug under #2127 |
| Desecration: made at the Sacrifice Altar's plugin panel | Missing open issue | `altar_panel.cpp:14` host only; open #2135 | Add #2135 | No Gate row | - |
| Maps stash tab | Wrong attribution; difference unstated | tabs are core-ui's (`docs/features/stash-affinity.md`, #1553, #2383) on the loader's `add_shared_tabs`, existed before 1.4 (#1808) | Fix attribution; state the PD2 difference | No Gate row | **Owner:** deviation row or D2R-only content? |
| PD2-only monsters draw D2R stand-in models | Stale list | `merge/monsters-hd.tsv`: own models for Lucion (#3163), leoricMapBoss (#3117), Invaders + portal (#1215), Iskatu (#3096), act4hire, uberdiablonew; LucionSpawner draws the black `invaderportal` (#3166) | Update list and counts; add the Veiled Portal mapping | No Gate row | - |
| PD2-only missiles draw D2R stand-in models | Bare "P10" | #921 is unrelated; roadmap P10 is PR #74 | Link #198 or #74 | No Gate row | - |
| Map event Void/Tomb: the portal | PD2 id | Bitter Depths is mod level 220 (`placements/bitterdepths.cpp:8-11`) | "(PD2 207, here 220)" | No Gate row | - |
| Map stats: aligned monsters | Stale refs | code `maps/native_stats.cpp:286`; Work item "core-events" | Point at native_stats; Work item #2361 | No Gate row | - |
| levels `DrawEdges` is 0 in every PD2-only | Count | Pandemonium Finale cut, not shipped | "18 shipped" | **Gated:** dead pattern `levels.pd2 pandemonium finale.drawedges`; the name contains no count, so keep it | - |
| Map cube recipes (orbs, tier upgrade, 3-to-1, heroic | Reads as open | m01-m40 already carry `t1me`-`t5me` | Reword | No Gate row | - |

09-data-rows.md: stale cross-refs after the #2870 split ("the last row above" is now in 07; "the stat display row" is in 03);
baseline is `pd2-baseline.json` at the repo root, not `pd2-data/baseline.json`; Herb `hrb` pSpell 9 vs D2R 10 "not
checked yet" has no issue (open one). No Gate rows.

## Focus areas (cross-cutting)

**Native map system.** Four rows describe one feature with three statuses: 01 "PD2's map system: the map items..." (cut;
also claims the stats/area/boss/Zhar/unique code "is deleted", but it is back in `plugin/core-events/maps/`, PRs #2412,
#2428), 02 "Map items and the PD2 map system" (not yet; all work items closed), 06 "Map events and invaders" (not yet,
"D2R's own behaviour"), and the 03/04 native rows (approximated). Target state: one cut row for the truly cut parts
(t-code items, Cartographer-only affixes, PvP maps), the 03/04 approximated rows for the rest, 02 and 06 rows deleted.
Every remaining "Cartographer" reference (03 Arena arrivals, Unique map boss deaths, Map boss swap; 04 Map tiers, Map
drops, Uber ingredient drops; 08 Tooltip order, Catalyst marker) is stale since #2367. 03 "Native unique maps: portals"
still says "as the 2.5D levels ship one by one" (maps released 2026-12-01). Verification: native map events (03 "Map
events on the native maps (levels 171-223)", #950 closed in the Cartographer era; PR #2410) and native unique maps
(#2364, #2428) are **implemented, not runtime-verified** on native levels or loader 1.4: open a verification issue or
note it in the rows.

**Invader AI.** See 04 rows above; the brain has no tracker since MS11 closed. Gear-roll fix #2708 (#2696) has no PASS;
the 1.4 HD portal has one (#2833, Slot4).

**Dungeon readers.** 02 "Unique map and dungeon readers left out", 06 "PD2 object operate functions" and the 03 row that
draws boss blockers as D2R's gate all hang on one question: with native T4 dungeons back (e.g. 207 Kanemith Dungeon),
are the dungeon boss swap and boss blockers (event value 9, #533 closed not planned) cut, or reopened?

**Loader 1.4 migration.** No row needs a 1.4 caveat for WidgetService (#2689 fallbacks done, #2694 passed). Missing row:
**stash gold cap** (`docs/features/core-rules/server-rules-2.md:25` calls it a deviation: PD2 one 25,000,000 pool;
loader caps each shared tab, personal stash 2,500,000; `companions/manifest.json:32`, #2693). Unverified: the Buff HUD
companion (04 row) is pinned at 1.3.1+rev.3; check it loads on 1.4.

**Inventory hotkeys.** See 08 "Inventory hotkeys" and 06 "Shift-click identify". The 50 cap (#2899) matches
`docs/controller.md:42-43`. Guest stash routing (#2191: guests take 250 from a Maps-tab stack, breaking the cap) has no
row.

**Item roll ranges.** 01's seven cut rows (#2687) contradict 04 "PD2's tooltip stat ranges" (approximated, "covered by
the loader's `item_stat_ranges`"). `item_stat_ranges` is on (`companions/manifest.json:35`): implemented; the owner
waived the 1.4 runtime check (#2687). Per `docs/pd2/engine-dll-triage.md:63,92` PD2 has ShowStatRange, ShowItemLevel and
always_show_stat_ranges; roll sources, affix tiers and the RB/R1 remap may be companion features PD2 never had
(unverified against `C:\Games\PD2`).

**Lucion.** 03 hit-box row and art-row ref, 04 stand-in list, 07 Overseer AI sentence (above). Open #3164 ($7 A2
animdata 5 vs 15) is unconfirmed against live PD2: no row until it is. 06 rows call level 228 "the Temple"; levels.txt
names it "Lucion Vault" (cosmetic, unverified which PD2 uses).

**Warlock.** D2R-only content is not a deviation (README; `docs/features/warlock.md:3`). 02 "The Warlock redesign" is
stale (alpha 0.1.0; WL1-WL4 closed; epic #2983 open). PD2-facing rows stay: 08 "Hellfire Torch and Spirit Ward roll the
Warlock's class too" (gated) and the 04 inventory grid. Warlock lanes belong to the other orchestrator: hand it the 02
row edit.

**Multiplayer.** Host-only rows whose links are closed while an open issue tracks the gap (all under #2127):

| Row | Linked now | Link instead |
|---|---|---|
| 08 Inventory hotkeys | #1567 | #2130 |
| 08 Monsters Remaining | #1534, #1656, #1634 | #2132 |
| 08 Stackable items / item quantity | #316 | #363 |
| 04 Desecration: made at the Sacrifice Altar's plugin panel | UB7 #232 | #2135 |
| 07 Demonic cube reroll of unique and set items | IR6 #241 | #2134 (keep gated name) |
| 07 Blade Fury's fragment ... split fragments on other clients | "core-rules" | #2139 |
| 07 Teleport, Blink, LucionBlink, Mon Bloodwarp; Blood Warp: the regen list | - | #2138 |

Open multiplayer gaps with **no row**: #2137 (level 99 aura waits for a remote join), #2140 (Ormus ring corruption not
shown on a client), #2131 (controller top-up does nothing for a TCP/IP client), #2191 (guest stash routing), #2141
(per-game globals; e.g. `native_map_panel`'s single `g_map`, so the map panel is likely host-only: read from code,
unverified). #2136 (map stack for a remote player) needs a row only if map stacking is PD2's. 02 "Online play and
ladder" -> #2127 (and #2800).

## Missing deviations (add rows)

| Proposed row | Status | Evidence | Owner? |
|---|---|---|---|
| No Heralds in Terror Zones (or fold into 03 corrupted zones) | approximated | PR #2310, #2302 (owner request), `desecratedzones.json` | no |
| Map stats shown in the Terror Zone HUD field, not PD2's 0x55 panel | approximated (replaces the 02 row) | #2724/PR #2728; runtime-verified by the owner's Slot 5 comment on #2724 (2026-12-03) | no |
| Key-drop odds not doubled on fortified native-map monsters | not yet (update the 02 row) | `native_area.h:212`, `key_drops.cpp:117-118` | no (parity fix) |
| Shared stash gold cap per tab | approximated | `server-rules-2.md:25`, #2693 | no |
| Rathma shared life: leech types not halved | approximated (fold into the 07 shared-life row) | `rathma_life.cpp` comment | no |
| Controller: dead zone, button style, resync cut | cut | #340 owner comment 2026-11-18; `docs/controller.md:75` | no (decided) |
| Multiplayer gaps #2137, #2140, #2131, #2191 | approximated (host-only) | open issues | no |
| `/noexp` (and any `/played`, `/age`) as `/` commands with SQLite storage | approximated | `docs/features/core-rules-inventory.md:25` | unverified vs PD2 |
| HD look of PD2-only levels (2.5D renders, #2842 remaster, #2944 light) | approximated | precedent: 03 upscaled item and skill art rows | **yes** |
| Map bosses drop no dcbl (`map_glob_boss_dropubermats` unported) | not yet | see 04 Uber ingredient drops | **yes** (restore?) |

## Issue actions (for the remediation lane; none taken here)

- Open: Teleport 3 blocker check on native levels (parity); key-drop odds on fortified monsters (parity); dcbl map-boss
  source (bug, owner rule); invader multiplayer drop credit (under #2127); hrb pSpell 9 check; skill column `general`
  research; missile columns LevRange/Qty/SpecialSetup; weapon spell columns; Sharptooth's Armageddon check;
  `skilldelay` verify; `item_stat_ranges` 1.4 check; native map events + unique maps runtime check; multi-buy (if
  wanted); optional: Lucion hover without `noGfxHitTest`, Holy Sword parry RE, Skill-on-cast directional/hosted checks,
  `.set-home` re-check after #2793.
- Widen: #2138 to cover Hunger, Static Field and Frozen Armor/Enchant on allies.
- Link only: #2130, #2132, #363, #2134, #2135, #2139, #2138, #2127, #339, #2983, #67, #116, #2364, #1529.
- Docs outside the list: `docs/features/map-system.md:17,127,209` (stale `maps.txt`, MS11), roadmap MS11 pointer,
  `plugin/core-rules/skill/whirlwind.cpp:8` (old `docs/deviations.md` path).

## Owner decisions (unresolved; the lane must not decide these)

1. Boss blockers and the dungeon boss swap (#533): cut, or reopen? Decides 02 dungeon readers, 06 operate functions, 03
   blocker art.
2. Invader brain (AiThink4): beta issue, or table AI permanently?
3. Item roll ranges: merge the seven 01 cut rows into 04 "PD2's tooltip stat ranges", and drop the rows for features PD2
   never had?
4. dcbl from map bosses: restore the owner's 1-in-9 rule on native map bosses?
5. Dclone arrival on PD2's own 170 DS1: keep the moved arrival tile, or use the DS1 spawn?
6. Guild level types 46/50: cut (01) or not yet with Guild halls (02)?
7. Controller: is multi-buy (#1514, closed) still a gap?
8. HD dye tint: parity (delete 07 row) or approximation?
9. ZharCloak in restricted Cloak of Shadows: keep, or follow PD2's veto (#2298 says "pending owner approval")?
10. Status policy: do owner-chosen keeps (Next Hit Delay, Monster Whirlwind, soul pillars) stay "approximated" or move
    to "cut"?
11. Terror Zone rotation/bonus comparison: wanted?
12. Maps stash tab: deviation row or D2R-only content?
13. Map tier counts 8/8/9 vs 10/10/9: deviation?
14. HD level art (2.5D/remaster): its own approximated row?
15. Warlock redesign row: delete as D2R-only (route through the Warlock orchestrator)?

## Suggested remediation order

1. Gate-safe text and link fixes (no Gate row, no status change): most rows above.
2. Deletions and merges of rows without Gate rows (02 map items, 06 map events, 06 shift-click identify, 06 skill on
   block, 06 Act 3 quest 5, 06 death handler, 06 skill palette, 03 Dclone arena 145, 03 unique map boss deaths, 01 Uber
   Ancients kill credit, 01 PvP modifiers, 07 Berserk, 07 skill on cast into 08).
3. Gate-row edits in one PR with a local gate run on the CI D2R build: dead-pattern pruning, Act 1 mercenary retirement,
   renames (01 map system, 04 Palace Dt1Mask, 04 Dt1Mask six presets, 06 and 03 PvP-map rows), hiredesc merge, 06
   operate-functions split, Teleport 3 status change.
4. Rows that wait on an owner decision: after the owner answers.

Not covered: line-by-line PD2 RE of every quoted address; `skill_functions.cpp` ranges for 07 rows 24-35, 39-46,
48-49, 52-54, 57-58, 61-67, 77-82 (issue state and spot greps only); live PD2 comparisons for the "unverified" items.

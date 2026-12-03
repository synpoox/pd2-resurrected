# D2RLoader 1.4.0-beta compatibility matrix

Lane K consolidated this matrix from every lane file in this folder. Revision K2 adds lane R phase R2 and the upstream
reconciliation.

When sources disagree, this order wins:
1. Runtime evidence ([lanes/r-runtime.md](lanes/r-runtime.md)).
2. Reviewer corrections that cite sources ([v-review-1](lanes/v-review-1.md), [v-review-2](lanes/v-review-2.md)).
3. Lane claims.

Related files:
- Findings: [findings.md](findings.md).
- Root causes (RC-xx): [remediation-classes.md](remediation-classes.md).
- Upstream issues: [upstream-requests.md](upstream-requests.md).
- Change IDs (CI-xx): [change-index.md](change-index.md) and [lanes/a2-binary.md](lanes/a2-binary.md).

## Rules used

| Class | Needs |
|---|---|
| verified compatible | A runtime observation on 1.4.0, recorded in r-runtime.md, of the feature working. A load, a compile, the absence of a failure or a static reading never qualifies |
| confirmed broken | Runtime or log evidence on 1.4.0. The evidence column says which kind, and on which build |
| partially functional | Runtime or log evidence that part of the component works on 1.4.0 and part does not |
| at risk | A failure predicted from code, binaries or docs. The blocker column names the run that settles it |
| superseded | 1.4.0 ships the feature natively. The row says what still differs |
| untested-blocked | No evidence either way, and the run that would give it is blocked. The blocker is named |

Evidence types:

| Type | Meaning |
|---|---|
| **runtime R2** | Lane R phase R2: Slot5 on 1.4.0 with the audited PD2R build and its 17 plugins; control Slot4 on 1.3.1 |
| **runtime R1** | Lane R phase 1: runs without plugins, the trust dialog, the harness stop, and a d2r-tools WIP build in Slot11 |
| **log-other** | Logs from the target main install, which runs an unidentified PD2R build that is not the audited one |
| **static** | Reading of code or binaries |
| **compile** | Builds and unit tests |
| **offline** | Tools run on files or memory dumps, not in a game |

What phase R2 covered:
- Keys only: Slot5 has no clicks, console or cheats on 1.4.0 (R-BLOCK-2).
- The menu, a Hell Act 5 town, panels opened by keys, Save and Exit, and save round trips on copies.
- Not covered: stash tab count, cube, custom pages, tooltips, settings rows, status commands, fights, leaving town and TCP/IP.

R-BLOCK-1 (the trust decision) is lifted for Slot5. Slot5's config has `trusted_mods = ["PD2Resurrected"]`, set on the owner's
approval.

Blocker IDs used below:

| ID | Experiment |
|---|---|
| H | A harness that works on 1.4.0 (R-BLOCK-2, RC-40) |
| DIAG | A diagnostic build whose guard accepts the 1.4.0 image. It is needed for RC-07, RC-08, RC-12, the 165 sites hooked only on 1.3.1, and the full comparison of the 361 addresses |
| OWNER | Owner play out of town: fights, drops, bosses, TCP/IP |
| BISECT | Bisect of R2-EXIT-1 to a plugin (running) |

The ordered list of runs still owed is in [report.md section 6](report.md#6-coverage-limits-and-runtime-experiments-owed).

## Loader and environment

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| D2RLoader / D2RCore 1.4.0 | start with PD2R mod data and no plugins | R | verified compatible | runtime R1 | R-SMOKE-T3: 8.37 s to "Startup complete" | CI-BIN-05, CI-LOG-13 | high | none |
| D2RLoader / D2RCore 1.4.0 | start with the 17 PD2R plugins in a slot | R | verified compatible | runtime R2 | R2-1: "Startup complete in 7.32 s", menu with every test character; idle at the menu for 5 min 20 s with no fault and no watcher stop | CI-BIN-13 | high | none |
| D2RLoader / D2RCore 1.4.0 | start with plugins on the target main install (crash or hang) | A2, B2, V1 | unresolved: at risk | log-other | CI-BIN-13: AppHangB1 at 10:25:57 and 10:26:20, no FAULT line. Not reproduced in the slot with the same plugins and loader (R2-1) | CI-BIN-13, B2-07 | low | main copy with the audited build, 5 min wait; the winhttp shim route (V2-X6) |
| D2RLoader / D2RCore 1.4.0 | close a game with plugins | R | confirmed broken | runtime R2 | R2-EXIT-1: exit code 0xC0000409 two seconds after "D2R main loop ended.", plus a monitor report; saves complete; clean without plugins. Bisected (#2669): Bind And Summon, which exits the same way on 1.3.1 | new (no RC yet) | high | BISECT |
| D2RLoader / D2RCore 1.4.0 | `trusted_mods` line for test installs | R | verified compatible | runtime R2 | R2-1: "The active mod is in trusted_mods ... load without a check", no dialog | CI-SDK-08/10, RC-22 | high | none |
| D2RLoader / D2RCore 1.4.0 | unattended start without `trusted_mods` | R, A2 | confirmed broken | runtime R1 | R-SMOKE-T1: the dialog's default is Cancel; cancelled after 225 s | CI-BIN-03, RC-22 | high | none (fix: trusted_mods) |
| D2RLoader / D2RCore 1.4.0 | trust prompt for players (first start and every DLL change) | B3, C, E | at risk | runtime R1 (prompt seen) + static | R-SMOKE-T1, B3-05, C-09 | CI-SDK-08/10, RC-22, upstream #19 | high | none; player note |
| D2RLoader / D2RCore 1.4.0 | integrity watcher against a plugin that patches D2RCore | R, A2 | confirmed broken (for the harness, by design) | runtime R1 | R-SMOKE-T2: stop 0.2 s after load, exit 0xE0D2C001 | CI-BIN-02, RC-40 | high | none |
| D2RLoader / D2RCore 1.4.0 | integrity watcher with the PD2R plugin set | R | verified compatible | runtime R2 | R2-1: no watcher stop in any plugin session | CI-BIN-02 | high | none |
| D2RLoader / D2RCore 1.4.0 | watcher scope over plugin thunk-slot swaps | V1 | at risk | static | V1 gap (charms.cpp 149/155, stash_stacks.cpp 240-262). These parts are off on 1.4.0, so they never ran | CI-BIN-02, RC-30, #16 | medium | DIAG |
| D2RLoader / D2RCore 1.4.0 | separate crash monitor process | A2, E, R | partially functional | runtime R1/R2 | R2-2: a session file of about 600 bytes while a game runs and reports on faults; a file was left after the T1 cancel; the R2-EXIT-1 report is wrong, because the saves were complete | CI-BIN-08, E-07 | medium | BISECT |
| D2RLoader / D2RCore 1.4.0 | PE stamp at exeBase used as an image identity key | A2, R | confirmed broken (as an identity key) | runtime R2 | R2-3: stamp 0x69a774a9 with a real PE header; the same RSDS GUID at the same RVA in both images, so both loaders run the same game build | CI-BIN-04, RC-01, #16 | high | none |
| D2RLoader / D2RCore 1.4.0 | loader-owned game code against plugin hooks | A2, R | at risk | runtime R2 (dump with plugins) | R2-3: 63 detours on 1.4.0 against 226 on 1.3.1; none of the 63 is in or next to changed bytes; 165 sites are hooked only on 1.3.1 and never ran | CI-BIN-05, RC-03, #16 | high | DIAG |
| D2RLoader / D2RCore 1.4.0 | ABI 4 plugins load | A1, A2, R | verified compatible | runtime R2 | R2-6 ABI 4 probe and the 14 plugins that load | CI-BIN-01 | high | none |
| D2RLoader / D2RCore 1.4.0 | ABI 5 build on 1.3.1 | R | confirmed broken (intentional) | runtime R2 | R2-6: "Plugin ABI 5; this D2RLoader supports up to ABI 4" | CI-BIN-01, RC-13/14 | high | none |
| D2RLoader / D2RCore 1.4.0 | new services from an ABI 4 plugin (ChatCommand 22, Combat 23, Stat 24, larger Lifecycle, Network and Widget tables) | A1, R | verified compatible (query and size) | runtime R2 | R2-6: query 0 with sizes 32/72/48 and 72/128/216; on 1.3.1 ids 22-24 answer "unknown service". Field calls were not run | CI-SDK-19..24, RC-13 | high | field use: DIAG |
| D2RLoader / D2RCore 1.4.0 | TownChanged for ABI 4 listeners | A1, V1 | at risk | static | V1 answer to A1 Q3: ABI 4 listeners do not get it. R2-6 did not probe it | CI-SDK-21 | medium | listener probe in the slot |
| D2RLoader / D2RCore 1.4.0 | ABI 5 `decideAura` and the prime-evil mark | A1 | untested-blocked | runtime R2 (an ABI 5 probe loads) + static | R2-6; CI-SDK-24 (720d237) | RC-06, UR-4 | high | OWNER boss run with an ABI 5 build |
| D2RLoader / D2RCore 1.4.0 | game folder path through a junction | R | at risk | runtime R1 | R-PATH-1 | none (environment) | medium | none; tools that compare paths need a check |
| D2RLoader / D2RCore 1.4.0 | setup checksum for map-resource-set | R | at risk | runtime R1 (log line) | R-SMOKE-T3 "Setup checksum unavailable=2:map-resource-set" | CI-LOG-13 | low | none; meaning unknown |
| Loader MPQ (`d2rloader.mpq`) | 20 added, 1 removed, 2 changed against PD2R files | B3 | at risk | static | b3-data; no new collision | CI-LOG-07, CI-LOG-09 | medium | H visual pass |
| Loader layouts | pause menu under PD2R | B3, R | verified compatible | runtime R2 | R2-7: the same six rows as on 1.3.1 | CI-LOG-09 | high | none |
| Loader layouts | vendor, character create and monster HUD layouts under PD2R | B3 | untested-blocked | static | B3-06 | CI-LOG-04/09, RC-12 | medium | H (clicks) |
| Loader native rule fixes and options | defaults that change PD2 behaviour | B3, B2 | at risk | static | B3-02, B3-03, B2-06 | CI-LOG-04/05, RC-11 | medium | H feature sweep |
| winhttp shim | on the baseline, absent on the target | A2, V2 | untested-blocked | static | a2 folder diff | CI-BIN-13 | low | V2-X6 on the main copy |

## PD2R data, config, strings, assets, install, release

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| PD2R tables | compile and load | B3, R | verified compatible | runtime R1/R2 | R-SMOKE-T3; R2-1: "Compiled 188 tables: 22 game, 166 mod" (control 189/167; the core-ui automap custom table is missing because its part is off) | CI-LOG-06 | high | none |
| PD2R strings | string tables load | B3, R | verified compatible | runtime R1/R2 | R-SMOKE-T3 (36/36, 19/19); R2-1: no pool or schema warning | CI-LOG-06 | high | none |
| PD2R string-ID numbering | plugin strings shown in game | B3, V2 | untested-blocked | static | V2 gap 12 | SDK c9e7fc2 | low | H (tooltips, settings rows) |
| PD2R character load | menu, level-99 character into the Hell Act 5 town | R | verified compatible | runtime R1/R2 | R-SMOKE-T3; R2-JOIN-B with plugins (off-list): 70 s in town, reload | CI-LOG-02 | high | none |
| PD2R Save and Exit | saves written, clean close | R | verified compatible (without plugins) / confirmed broken (close with plugins) | runtime R1/R2 | R-SMOKE-T3 clean; R2-JOIN-B saves complete, then R2-EXIT-1 on close | CI-LOG-02 | high | BISECT |
| PD2R config-only stopgap | `core-maps-off.txt` = `nativestats nativearea ormusring` in the mod's `d2rloader\config` | R | verified compatible | runtime R2 | R2-JOIN-B: stable in town, panels by keys, Save and Exit, reload, no fault line | RC-02 | high | none (town only; out of town is OWNER) |
| PD2R panels by keys | character sheet, skill tree, quest log, inventory layout, automap, pause menu | R | verified compatible | runtime R2 | R2-7: equal to 1.3.1 (the sheet values are equal; the quest log was not compared in detail) | none | high | none |
| PD2R other panels | stash, cube, vendor, custom pages, tooltips, Options Gameplay rows | R | untested-blocked | runtime R2 (not reached) | R2-7 list | RC-12 | n/a | H |
| PD2R mod config (`d2rloader.toml` in the mod) | stash keys after the first start | B3, V2, R | verified compatible | runtime R2 | R2-4: `add_shared_tabs = 19` and `set_materials_limit = 255` stayed live; no repair line; the file is unchanged by plugin sessions. B3-01 not reproduced | CI-LOG-04, RC-20 | high | visible tab count: H |
| PD2R mod config | `item_percent_stat_fix` default true | B3 | at risk | static | B3-02. The sheet values are equal on the test character, which does not test the rule | CI-LOG-05, RC-11, RC-20 | medium | H tooltip and damage check |
| PD2R mod config | native defaults: relocated drops, merc gear on hire, shared gold pays | B3 | at risk | static | B3-03 | CI-LOG-04, RC-11 | high (they apply), low (impact) | H, OWNER |
| PD2R mod config | `use_shared_gold_for_payments` against the gold pool and the 5M cap | V2 | at risk | static | V2 gap 6 | CI-LOG-04, RC-11 | low | H |
| PD2R release (`release.toml`) | loader pin `["1.3.1-beta"]` | B3, E | at risk | static | B3-04, E-01, E-06 | RC-21 | high | first 1.4.0 staging run |
| PD2R install (`tools/install.ps1`) | install into a running game; files locked | E | at risk | static | E-12, B3-05 | CI-SDK-08, RC-41 | medium | install with the game open (owner) |
| PD2R companions manifest | 11 pinned third-party companions | B1, C2, R | partially functional | runtime R2 | R2-1: 14 of 17 plugins load; 3 companions refuse | RC-23 | high | see the companion rows |
| PD2R stray DLLs | two loot filter copies in `<mod>\d2rloader\` | C2 | at risk | static | C2-09 | CI-SDK-08 | low | none (not loaded) |

## PD2R plugins: core-events (34 parts)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-events | plugin load and image check | B1, R | confirmed broken (guard) | runtime R2 | R2-1: "image 0x69a774a9 (expects 0x6ab3782c, MISMATCH: engine parts off)" | CI-BIN-04, RC-01 | high | none |
| core-events | parts off, image reason: nativemaps, nativeopen, cube, open, mapevents, placements, arena, keys, maxlevel, trist, lucion, primes, temple, events, lucionai, rathmaai, dcloneai, uberkey, dclonefort, guardianai, treasurefallen, invaders, invaderart, megademonai (and pool, altar, rathmalife, gheedstore below); wanderer is off for "RecordOffsets has no signature" | B1, R | confirmed broken | runtime R2 | R2-1 table (29 names listed; the line says "30 parts") | RC-01, RC-03 | high | none |
| core-events | wired, not parts: horazon, map_open, lucion_chests, native_zhar | B1 | at risk | static | b1 inventory | RC-01 | medium | DIAG then OWNER |
| core-events `nativestats` | PlayerTick hook with fixed RVAs and image base 0 | B1, R | confirmed broken | runtime R2 | R2-JOIN-A: access violation at 0x34b440 two seconds after the join key, core-events on the stack, no save written; the bytes at 0x34b440 are equal in both images | RC-02, CI-BIN-04 | high | none |
| core-events `nativearea` | AreaMonsterLevel and DropItemAt hooks | B1, V1 | at risk | runtime R2 (ON, off-listed in JOIN-B) + static | B1-01 (area): the trigger is a treasure-class drop; not separated from the JOIN-A fault | RC-02 | high | OWNER (kill or chest) with only nativestats off-listed |
| core-events `nativeunique` | fixed offsets unverified | B1 | at risk | runtime R2 (ON, stable in town) + static | B1-03; R2-JOIN-B | RC-02 | medium | OWNER |
| core-events `anyamaps` | AnyaGiftExecute, unchecked offsets | B1, V1 | at risk | runtime R2 (ON, 1/1 installed) + static | B1-03 | RC-02 | medium | OWNER |
| core-events `ormusring` | CorruptItem, SendItem, ItemStorePage by fixed RVA | B1 | at risk | runtime R2 (ON, off-listed in JOIN-B) + static | B1-03 | RC-02 | high | OWNER (Ormus reward) |
| core-events `pool` | six pool growths; 1.4.0 covers entity and renderer | B1, V1 | superseded (2 of 6) / at risk | runtime R2 (part off) + static | B1-06 corrected | CI-LOG-14, RC-10, #14 | medium | V1-X7 after DIAG |
| core-events `altar` | altar page registration behind the gate | D, V2 | at risk | runtime R2 (part off) + static | D-02 corrected: gate at `ubers/parts.cpp:65-84`; outcome is "items removed OR load stopped" | CI-SDK-15, RC-09 | medium | H (V2-X3 on a copy) |
| core-events `rathmalife` | poison shared life | B1, R | confirmed broken | runtime R2 | off by the guard; PoisonApply and PoisonApplyHook not found; DamageTypeStepSlot has no signature | RC-01, RC-03, RC-05 | high | none |
| core-events `gheedstore` | hook at 0x10CE6A next to changed bytes | U, R | confirmed broken (guard) | runtime R2 | R2-1 part off; R2-3 | RC-01, RC-03 | high | DIAG for the site |
| core-events map events | map stack use through the `0x4f40c0` dispatch | D | at risk | runtime R2 (mapevents off) + static | D-05 (`map_events.cpp:496-499`) | CI-SDK-11/12, RC-08, #12/#13 | medium | DIAG |
| core-events custom pages | page ownership on 1.4.0 | D | at risk | static | D-03 | CI-SDK-15, CI-LOG-08 | medium | H |

## PD2R plugins: core-rules (14 parts, 63 rules)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-rules | plugin load and image check | B2, R | confirmed broken (guard) | runtime R2 | R2-1 | CI-BIN-04, RC-01 | high | none |
| core-rules part `skills` | all 63 rules: TempBuff, Router, StrikeForAll, ReviveAuraEvent, Smite, ReviveDo, AllyBuff, FendSplash, SummonThink, Frenzy, Sacrifice, Redemption, DragonTalonKick, Unsummon, MindBlast, MonsterCurse, ToHit, Leech, BaalWaveDelay, GoldCap, MonsterLifePerPlayer, SacrificeHitFlag, PortalStateTime, Whirlwind, SkeletonKey, WhirlwindStart, GrimWardCorpse, PortalRoomClasses, InfernoStart, AuraChargeRate, MeleeReach, SkillSequences, PetLeash, QuestDropGame, RunningDefense, SacrificeMissile, ChillingArmor, PortalTravel, Decoy, HungerCorpse, KickBase, MonsterManaSteal, SheetToHit, UnlimitedBooks, WeaponDurability, StashGoldCap, BusyModeGate, SpinOnHit, HolySwordParry, HitWindow, BladeSentinelRules, Raven, BloodGolem, HolyBoltHeal, GustCooldown, PowerStrike, Taunt, SlowMissiles, Thorns, HydraFireball, VoidKnightMissile, UberCloakRestriction, DodgeNoMode | B2, R | confirmed broken | runtime R2 | R2-1: skills off; control 140/140 | RC-01 | high | DIAG, then OWNER fights (B2 R1-R9) |
| core-rules parts `arena`, `items`, `mercs`, `cube`, `stacks`, `prices`, `almanac`, `shrines`, `loot`, `sockets`, `summons` | all hooks | B2, R | confirmed broken | runtime R2 | R2-1: off, image reason | RC-01 | high | DIAG |
| core-rules part `bosses` (boss_aura) | aura pick | B2, R | confirmed broken (fails closed) | runtime R2 | R2-1: "boss aura pick FAILED (umod 30 table entry is not a loader thunk)", 0/1 installed | CI-BIN-05, RC-06, UR-4 | high | OWNER boss run |
| core-rules part `mercai` | RecordOffsets has no signature | B2, R | confirmed broken | runtime R2 | R2-1 | RC-03 | high | none |
| core-rules relay reserve | relay blocks | B2, R | at risk | runtime R2 (log) | R2-1: 16 blocks, later "released for Cast Triggers". Every user of the reserve is off | CI-SDK-01 | low | DIAG |
| core-rules merc gear (`merc_rules` PatchMercGear) | MercEquipServer 0x472c2d, MercEquipClient 0x159f0d, installed; the TerminateProcess path is unchecked | B2, V1, R | at risk | runtime R2 (installed, same addresses as 1.3.1) + static | R2-1, R2-3, V1 gap | RC-02 | medium | H (merc hire) |
| core-rules PathSetTargetXY call site | the call-site signature is not found | B2, V1, R | at risk | runtime R2 (log + dump) | R2-1 not found; R2-3: the bytes at 0x342A50 are equal in both images, so the callee is intact | RC-03 | high | DIAG (new call-site pattern) |
| core-rules poison (PoisonApply, PoisonApplyHook 0x4518c9) | signatures | B2, R | confirmed broken | runtime R2 | R2-1: not found | RC-03, RC-05 | high | none |
| core-rules item event node hiding | depends on D2RCore internals | B2 | at risk | static | B2-05 | RC-07 | medium | DIAG |
| core-rules gold rules (GoldCap, StashGoldCap) | native gold options overlap; personal stash clamp | B2, D, V2 | at risk | runtime R2 (skills off) + static | B2-06, D-04 corrected | CI-LOG-04, RC-11 | medium | H (V2-X2) |
| core-rules shared gold pool | pool through command dispatch | D, V2 | at risk | static | D-05 corrected | CI-SDK-11/12, RC-08, UR-3 | medium | DIAG |
| core-rules UnlimitedBooks and almanac | partly native in 1.4.0 | B2 | superseded (partly) | static | B2-09 | CI-LOG-05 | medium | H |
| core-rules thunk hooks (charms, stash_stacks) | ThunkSlotRva / SwapThunkSlot | V1 | at risk | static | B2-08 overturned; the exposure is the thunk swap | CI-BIN-05, RC-30, #16 | medium | DIAG (V1-X8) |
| core-rules `stash_stacks.cpp:173-175` | `.rva` member instead of the live entry | B1 | at risk | static | b1 note | RC-02 | high | DIAG |
| core-rules address constants | 62 of 68 equal; 6 are loader jumps on both | R | at risk | runtime R2 (log) + offline | R2-3: every printed "found X at" equals 1.3.1; the full list is not exposed | RC-03 | medium | DIAG (full comparison) |

## PD2R plugins: core-ui (15 parts), settings-host, placements, common, tests

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-ui | plugin load and image check | B1, R | confirmed broken (guard) | runtime R2 | R2-1 | CI-BIN-04, RC-01 | high | none |
| core-ui parts off: pictures, quantity, palette, corrupt, menunames, automap (image); descdam (RecordOffsets) | the parts | B1, R | confirmed broken | runtime R2 | R2-1; R2-7: the inventory shows no stack quantity numbers | RC-01, RC-03 | high | none |
| core-ui `lock` (padlock) | server message dispatch | B1, D, R | confirmed broken | runtime R2 | R2-1: "lock FAILED ... PlrMsgDispatch: 0 matches"; R2-3: 0x4F2FA0 is `CC` padding on 1.4.0; R2-7: the padlock icon is closed | CI-BIN-05, CI-SDK-11/12, RC-04, RC-08 | high | none |
| core-ui `tabtips` | `item_quantity.cpp:182-183` `.rva` | B1 | at risk | runtime R2 (ON, stable in town) + static | B1-02 | RC-02 | high | H (tooltip) |
| core-ui `split` | `stack_split.cpp:226-242` fixed RVAs | B1 | at risk | runtime R2 (ON) + static | B1-02 | RC-02 | high | H (stack split) |
| core-ui `affinity` | `cells.cpp:120`, `stacking.cpp:11` | B1 | at risk | runtime R2 (ON) + static | B1-02 | RC-02 | high | H |
| core-ui `padbinds`, `hotkeys`, `monsters` | hooks near loader-owned code | B1, R | at risk | runtime R2 (ON; monsters "zone info builder at 0x14751e0"; the automap lines are equal) + static | B1-10, R2-7 | RC-03, RC-12 | medium | H, pad |
| core-ui `tabs` | shared stash tabs from the mod toml | B1, B3, R | at risk | runtime R2 (log) | R2-1 "add_shared_tabs = 19 from the mod's d2rloader.toml"; 26 pages kept (R2-4). The visible tab count was not checked | RC-20 | medium | H |
| core-ui render pass | new loader render pass | B1, V1 | at risk | static | B1-09, V1 gap | CI-LOG-10, RC-12, upstream #3 | medium | H visual pass |
| core-ui widget setters | WidgetService (64 bytes on 1.3.1, 216 on 1.4.0) | B1, V1, R | at risk | runtime R2 (size) + static | B1-05; R2-6 sizes | CI-SDK-02, RC-12 | medium | H |
| settings-host (`host`) | settings pages, loot filter route | B1, R | confirmed broken | runtime R2 | R2-1: "host off: game image differs" | RC-01 | high | none |
| placements | data read by the core-events `placements` part | B1 | confirmed broken (through the off part) | runtime R2 | R2-1: placements part off | RC-01 | high | none |
| common | header-only | B1 | at risk | compile | D-08 | RC-01 | low | covered by the plugins that include it |
| PD2R plugin tests | 34/34 at the pin and at head | B1 | at risk (offline only) | compile | b1 compile section | RC-13 | high | none; not a runtime proof |
| PD2R plugins at upstream head | the head build declares ABI 5 | B1, C, E, R | confirmed broken on 1.3.1 (intentional) | runtime R2 | R2-6: an ABI 5 probe and the template are refused by 1.3.1 and load on 1.4.0 | CI-BIN-01, RC-13, RC-14, #17 | high | none |

## Saves and multiplayer

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| Character saves | one-way v5 to v6 | D, R | confirmed broken (for rollback) | runtime R2 | R2-5: the `.d2s` version word is `06 00 52 44`; 1.3.1 does not list the v6 character and leaves the files unchanged | CI-LOG-02, CI-SDK-15, RC-24, Q8 | high | none |
| Shared stash (.d2i, 26 pages) | migration to v6 and 1.3.1 rollback | D, R | confirmed broken (for rollback) | runtime R2 | R2-4: 26 pages kept, page word 5 to 6. R2-5: with a 1.4.0-saved stash, 1.3.1 refuses every character ("bad header", reason 13) until the v5 stash is restored and the game restarted | CI-LOG-02, RC-24 | high | none |
| Loader save backups | way back to 1.3.1 | D, R | at risk (low) | runtime R2 (hashes) | R2-5: the first 1.4.0 save leaves the v5 originals in the loader backup folder (equal hashes) | RC-24 | medium | restore run on copies (V2-X5 remainder) |
| Backups | rotation over ten sessions | D, V2 | at risk | static | D-01 corrected (P1) | CI-LOG-02, RC-24 | medium | multi-session run |
| Shared stash | baseline against target tab counts in one file | D | at risk | static | D-08 | RC-20 | low | H |
| Personal stash gold | clamp to 2.5M with PD2R's cap off | D, V2 | at risk | static | D-04 corrected | CI-LOG-04, RC-11 | medium | H (V2-X2) |
| Custom pages (altar) | items removed or load stopped when the provider is off | D, V2 | at risk | static | D-02 corrected | CI-SDK-15, RC-09 | medium | H (V2-X3) |
| Custom pages | two active page plugins block a v5 load | D | at risk | static | D-03 | CI-LOG-08, RC-09 | medium | H (R-D2) |
| Custom pages on a TCP/IP guest | "requires a local or TCP/IP host session" | V2 | untested-blocked | static | V2 gap 3 | CI-SDK-15 | low | R2-8 (clicks, two games) |
| TCP/IP | cross-version 1.3.1 against 1.4.0 refused | D | at risk (intentional upstream change) | static | D-06 | CI-LOG-03, RC-25 | high | R2-8 blocked |
| TCP/IP | same-version play with the PD2R set | D | untested-blocked | none | R2-8 | RC-25 | n/a | H or a human |
| Shared plugin set | a companion that refuses on one side changes the Shared set | D, C2, R | at risk | runtime R2 + static | R2-1: three companions refuse on 1.4.0 and load on 1.3.1; D-06, C2-10 | CI-LOG-03, RC-25 | high | R2-8 |
| Client command handlers | host command rework (N6, N7) | D | at risk | static | D-05 | CI-SDK-11/12, RC-08, #12/#13 | medium | DIAG |
| Save tools (toolkit `saves.py`, `save_edit.py`) | no v6 gate | D | at risk | static | D-09 | CI-SDK-15, RC-41 | medium | tool run on the R2-5 v6 copies |
| multispec side file | Recovery copy may omit it | D | at risk | static | D-10 | none | medium | none owned |
| Character creation | no PD2R creation hook to migrate | D | at risk (none expected) | static | D-11 | CI-SDK-20 | high | none |
| Payload size | 4096 on 1.4.0; Cartographer caps itself at 224 | D | at risk (none expected) | static | D-07 | CI-SDK-09 | medium | none |

## d2r-tools plugins (global, no trust prompt)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| cartographer (0.1.0 WIP) | loads, 104 of 105 parts, menu only | R | partially functional | runtime R1 | Slot11 run | CI-BIN-01 | high | in-game map run |
| cartographer | LutUpload entry bytes changed: map Hue and Saturation off | R | confirmed broken | runtime R1 | R-TOOLS-1 | CI-BIN-05, RC-30 | high | none |
| cartographer 0.1.3 (released; PD2R retired it) | released build | C | untested-blocked | static | C-04 | RC-32 | medium | released-set run in Slot10/11 |
| dps-counter 1.0.1 (shipped by PD2R) | hook at 0x44a9b0 | C, R | at risk | runtime R2 (loaded, "counter on" at the 1.3.1 RVA) | R2-1, C-05 | RC-32 | medium | OWNER (damage) |
| potion-counter 1.0.1 (shipped by PD2R) | hooks at 0x846170 and 0x856220 | C, R | at risk | runtime R2 (loaded, "counter on") | R2-1 | RC-32 | medium | H (potion use) |
| better-xp-bar | the guard includes the thunk displacement | C, V2 | at risk | static | C-02 | RC-30 | medium | released-set run |
| multispec | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04, D-10 | RC-01, RC-32 | medium | released-set run |
| player-bars | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | released-set run |
| quick-npc | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | released-set run |
| scrollable-waypoints | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | released-set run |
| better-auras (unreleased) | unguarded 0x3e2b64c; 0x437460 refused | C, V2 | at risk | static | C-01 downgraded (likely fails open) | CI-BIN-06, RC-30 | medium | V2-X8 (deferred, unreleased) |
| better-automap (unreleased) | Tab slot against fixed thunk 0x3e2b16c | C, V2 | at risk | static | C-03 | CI-LOG-01, RC-31, RC-13 | medium | deferred, unreleased |
| monster-count (WIP) | not built | C | untested-blocked | none | c-companions | RC-32 | n/a | build first |
| d2r-tools suite metadata | `suite.json` says loader 1.3.1 | C | at risk | static | C-08 | RC-32 | high | next release |
| d2r-tools SDK pin 717f727 | behind the toolkit; no key listeners | C, V2 | at risk | static | C-06 (mandatory for C-03) | RC-13, #17 | high | none |
| d2r-tools at upstream head | 11 of 11 build; head declares ABI 5 | C, R | confirmed broken on 1.3.1 (intentional) | runtime R2 (ABI 5 refusal) + compile | C-07, R2-6 | CI-BIN-01, RC-13 | high | none |
| d2r-tools native services | widget, key and combat services cover home-made code | C | at risk (optional) | static | C-10 | CI-SDK-02, CI-SDK-23 | high | none |

## Third-party companions shipped by PD2R (mod plugins, pinned by sha256)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| Pyre Loot Filter | filtering ground items | C2, R | at risk | runtime R2 (loaded, 82 rules, "native /filter registration result=0") | R2-1 | RC-23 | medium | OWNER (drops) |
| Pyre Stash Search | stash search | C2, R | confirmed broken | runtime R2 | R2-1: not loaded, "signature or D2RCore verification failed" | CI-BIN-02/05, RC-23 | high | author |
| Item Roll Ranges | ranges with values and tiers | C2, R | confirmed broken (partly superseded by native ranges) | runtime R2 | R2-1: "unsupported D2RCore PE fingerprint" | CI-BIN-02/05, CI-LOG-04/05, RC-23, upstream #6 | high | author |
| Controller QOL Updates | pad features | C2, R | partially functional | runtime R2 | R2-1: loads; refusals at 0x4ACE80 and 0x4BA0EF; IdentifyNative "core-hash-mismatch"; client transfer, custom-page shortcut and stash feedback off | CI-BIN-05/06, RC-23 | high | pad run for the parts still on |
| Buff HUD (`d2rl-buffhud.mpq`) | HUD; MPQ precedence | C2, V2, R | at risk | runtime R2 (loaded, resolver ready) | R2-1; the Blood Golem opt-out warning (3.4, pre-existing, C2-11); V2 gap 7 | CI-LOG-07, RC-23 | medium | OWNER (buffs in fights) |
| Left Click Auras | left-button auras | C2, R | confirmed broken (only move-only clicks on); replaced by the d2r-tools clean-room plugin (#2714), all parts on | runtime R2 | R2-1: safety checks fail at 0x12BB40, 0x437460, 0x433D20; R2-7: a yellow ground effect is missing (probably this plugin, unproven) | CI-BIN-06, RC-23 | high | author |
| Cast Triggers (ABI 3) | skill on cast and on block | C2, R | confirmed broken (pre-existing on 3.4) | runtime R2 + control log | R2-1: loaded and inert, "no admitted canonical/Core contract"; C2-01 | game update, CI-BIN-05, RC-23 | high | author |
| Bind And Summon (ABI 2) | legacy ABI on 1.4.0 | C2, R | at risk | runtime R2 (loaded, empty log as on 1.3.1) | R2-1 | CI-BIN-01, RC-23 | low | OWNER (summons) |
| Ethereal Item Rules (ABI 3) | rules | C2, R | at risk | runtime R2 (loaded, active, no problem line) | R2-1 | RC-23 | low | OWNER (drops) |
| Progressive Affixes (ABI 3) | affixes | C2, R | at risk | runtime R2 (loaded, active, no problem line) | R2-1 | RC-23 | low | OWNER (drops) |
| Mercenary Drop On Hire | merc gear drop | C2, R | confirmed broken / superseded | runtime R2 | R2-1: "Required mercenary hooks could not be committed"; the native option replaces it | CI-BIN-05, CI-LOG-04, RC-23 | high | RR-C2-04 (native option, H) |
| All companions | no author claims 1.4.0 support | C2 | at risk | static | C2-08 | RC-23 | high | none |

## Toolkit, test harness, launcher, installer, CI

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| plugin-common `build_guard` | stamp compare against 0x6ab3782c | E, R | confirmed broken | runtime R2 | R2-1, E-02, D-12 | CI-BIN-04, RC-01, #16 | high | none |
| plugin-common signature scanner | 361 of 367 resolve | E, R | partially functional | runtime R2 | R2-1: PoisonApply, PoisonApplyHook, SpawnCheatKey, PathSetTargetXY not found; DamageTypeStepSlot and RecordOffsets have no signature; 0 from the build cache | RC-03 | high | none |
| plugin-common SDK pin 03a5af9 | ABI 4 headers without the new structs | E, A1, R | at risk | runtime R2 + static | R2-6: an ABI 4 manifest with newer headers works on both loaders | RC-13, #17 | high | none; build at 27491ca with ABI 4 held |
| plugin template | ABI 5 build | E, R | partially functional | runtime R2 | R2-6: loads as a mod plugin on 1.4.0; refused on 1.3.1; refused as a game-wide plugin ("mod-only" flag) | RC-41 | high | none |
| toolkit slot sync (`game_slots.py`) | copies the 1.4.0 loader into 1.3.1 control slots | E, V2 | at risk | static | E-03 corrected (4 of 5 configs) | RC-41 | high | none (process guard) |
| toolkit `game_ctl start` | waits for "D2R startup complete." | E, R | confirmed broken | runtime R1/R2 | R-HARNESS-2; Slot5 warning: a time-out although the game is up | CI-LOG-13, RC-41, #20 | high | none |
| toolkit `game_ctl stop` | reports success while the processes survive | R, E | confirmed broken | runtime R1 (seen once, during the dialog) | R-PROC-1 | CI-BIN-08, RC-40, #20 | medium | rerun outside a dialog |
| toolkit unattended start with mod plugins | the start check | E, R | confirmed broken | runtime R1/R2 | E-04; with `trusted_mods` the trust step passes (R2-1), but `start` still times out | RC-40, RC-41 | high | H |
| toolkit log readers | new log format | E | partially functional | runtime R1/R2 | R-HARNESS-2; other lines are read | CI-LOG-13, RC-41 | medium | none |
| toolkit crash-file checks | live monitor session file per game | E, R | at risk | runtime R2 | R2-2: the session file is present while a game runs; R2-EXIT-1 adds a report on every close with plugins | CI-BIN-08, RC-41 | high | BISECT |
| toolkit `unit_probe`, `image_bytes` | stamp-keyed | E | at risk | static | E-10 | RC-41 | high | first probe run on 1.4.0 |
| toolkit `dump_image` | stamp-keyed; lane R used its own dump | E | at risk | static | E-10 | RC-41 | medium | first dump_image run on 1.4.0 |
| toolkit `make_signatures` | new image | E | at risk | static | E-10 | RC-03, RC-41 | medium | regeneration run |
| toolkit `release/stage.py` | `check_game_image` expects the exe's own stamp | E | at risk | static | E-01 downgraded | RC-21, RC-41 | high | staging run from a 1.4.0 game |
| toolkit catalog | loader version lists | E | at risk | static | e-tooling | RC-21 | medium | none |
| toolkit downloader | version warning on 1.4.0 | E | at risk | static | E-11 | RC-21 | high | none (PD2R does not ship it) |
| toolkit downloader `imageTimestamp` | unused | E | at risk | static | e-tooling | none | medium | none |
| toolkit `modkit install` | refuses to install into a running game | E | at risk | static | E-12 | CI-SDK-08, RC-41 | medium | install with the game open |
| toolkit save tools | no v6 gate | D | at risk | static | D-09 | RC-41 | medium | tool run on the R2-5 v6 copies |
| toolkit knowledge docs | stamp and image claims | E, V2, R | at risk | runtime R2 + static | E-09 (only the stamp key in `d2r-93847-addresses.md:3` is false); R2-3: same RSDS GUID, so the "same game build" claim holds | RC-41 | high | none |
| toolkit `examples/showcase` | not inventoried for 1.4.0 | V2 | untested-blocked | none | V2 gap 10 | none | n/a | no owner |
| toolkit `.claude/skills` | not inventoried for 1.4.0 | V2 | untested-blocked | none | V2 gap 10 | none | n/a | no owner |
| toolkit modkit table and strings paths | tool output on 1.4.0 | V2, R | at risk | runtime (indirect) | R-SMOKE-T3, R2-1: the output loads; the tools were not run against 1.4.0 | CI-LOG-06 | low | no owner |
| toolkit unit tests | 1151 pass | E | at risk (offline only) | compile | e-tooling | none | high | none; not a runtime proof |
| d2r-test-harness (`test-harness.dll`) | runs inside 1.4.0 | R, E | confirmed broken | runtime R1/R2 | R-HARNESS-1, R-SMOKE-T2; R2: "the plugin harness of slot 5 is not reachable" | CI-BIN-02, RC-40, #20 | high | needs a harness that does not patch D2RCore |
| d2r-test-harness repo CI | not inventoried | E | untested-blocked | none | none | RC-40 | n/a | no owner |
| resurrected-launcher | `readiness.rs:123-128` reports LoaderUnsupported | E | at risk | static | E-06 | RC-21 | high | launcher run against a 1.4.0 install |
| PD2R `release.toml` and launcher manifest | only 1.3.1-beta listed | B3, E | at risk | static | B3-04, E-06 | RC-21 | high | first 1.4.0 release |
| PD2R CI and build | builds at both SDKs | E | at risk | compile | e-tooling | RC-13 | medium | none |
| d2r-tools scripts | stamp defaults (`--stamp`) | E | at risk | static | E-10 | RC-41 | medium | none |
| pd2r-lootfilter | filter tooling | E | at risk | static | e-tooling | RC-23 | low | no owner |
| resurrected-web | site and docs | E | at risk | static | e-tooling | RC-21 | low | no owner |
| d2r-tools no-pet-collision and the sibling worktrees | not classified | C, V2 | untested-blocked | none | V2 gap 9 | none | n/a | no owner |

## Unowned / no evidence

These rows have no runtime, log or static evidence, or no lane owns the check:

1. Toolkit `examples/showcase` and `.claude/skills` (V2 gap 10).
2. The toolkit's modkit table and strings tools. Their output loads, but the tools were not run against 1.4.0.
3. d2r-tools no-pet-collision and the sibling worktrees (V2 gap 9).
4. The CI of the d2r-test-harness repository.
5. monster-count (unbuilt WIP).
6. Chat-command clashes between plugins (V1 gap). ChatCommand 22 is now reachable (R2-6), but nobody tested a clash.
7. Custom pages on a TCP/IP guest, and same-version TCP/IP with the PD2R set (R2-8 is blocked).
8. `d2rl-buffhud.mpq` resource precedence (V2 gap 7).
9. `use_shared_gold_for_payments` against the gold pool and the 5M cap (V2 gap 6).
10. core-ui under the CI-LOG-10 render pass (V1 gap).
11. Installs into a running game through `install.ps1` (E-12).
12. The two stray loot filter DLLs: which install route wrote them (C2-09).
13. pd2r-lootfilter and resurrected-web: static evidence only, and nobody owns a run.
14. common and the PD2R tests: compile evidence only.
15. R2-EXIT-1: there is no root-cause row yet in remediation-classes.md (the bisect is pending).
16. The PD2R build on the target main install is still not identified. Every log-other row comes from an unknown build.

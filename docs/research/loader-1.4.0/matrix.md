# D2RLoader 1.4.0-beta compatibility matrix

Consolidated by lane K from every lane file in this folder. Precedence: runtime evidence ([lanes/r-runtime.md](lanes/r-runtime.md))
over reviewer corrections that cite sources ([v-review-1](lanes/v-review-1.md), [v-review-2](lanes/v-review-2.md)) over lane claims.
Findings index: [findings.md](findings.md). Root causes (RC-xx): [remediation-classes.md](remediation-classes.md). Change IDs (CI-xx):
[change-index.md](change-index.md), [lanes/a2-binary.md](lanes/a2-binary.md).

## Rules used

| Class | Needs |
|---|---|
| verified compatible | a runtime observation on 1.4.0, recorded in r-runtime.md, of the feature working. Load, compile, absence of failure or a static reading never qualify |
| confirmed broken | runtime or log evidence on 1.4.0; the evidence column says which, and whether it came from the audited build |
| partially functional | runtime or log evidence that part of the component works on 1.4.0 and part does not |
| at risk | failure predicted from code, binaries or docs; the blocker column names the run that settles it |
| superseded | 1.4.0 ships the feature natively; the row says what still differs |
| untested-blocked | no evidence either way, and the run that would give it is blocked (blocker named) |

Evidence types: **runtime** (lane R on 1.4.0), **log-other** (loader and plugin logs from the target install, which runs a PD2R
build that is not the audited one: [v-review-1 section 0](lanes/v-review-1.md)), **static** (code or binary reading),
**compile** (builds and unit tests), **offline** (tool run on files or on a memory dump, not in a game).

Runtime coverage on 1.4.0 is thin: one plugin-free PD2R run (R-SMOKE-T3), one d2r-tools WIP Cartographer menu run, and two
blocked runs. No PD2R plugin and no third-party companion has run on 1.4.0 under lane R (R-BLOCK-1 trust decision, R-BLOCK-2
harness). Every plugin row below is therefore log-other, static or blocked.

Experiment IDs in the blocker column: R-x (lane R next steps), X1-X8 (V1) and X1-X8 (V2, written V2-Xn), R-D1..R-D6 (lane D),
RR-xx (lane C), RR-C2-xx (lane C2), R1-R9 (lane B2), R-1..R-6 (lane B1). The ordered, deduplicated list is
[report.md section 6](report.md#6-coverage-limits-and-runtime-experiments-owed).

## Loader and environment

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| D2RLoader / D2RCore 1.4.0 | start-up with PD2R mod data, no plugins | R | verified compatible | runtime | r-runtime R-SMOKE-T3 (8.37 s to "Startup complete") | CI-BIN-05, CI-LOG-13 | high | none |
| D2RLoader / D2RCore 1.4.0 | loader config migration keeps existing values | R | verified compatible | runtime | r-runtime R-CFG-1 (9,241 to 14,616 bytes, values kept) | CI-LOG-04/05 | high | none |
| D2RLoader / D2RCore 1.4.0 | mod plugin trust prompt on unattended start | R, A2 | confirmed broken (for unattended start) | runtime | R-SMOKE-T1: prompt "Allow the plugins of PD2Resurrected? 17 plugin files", default Cancel, cancelled after 225 s | CI-BIN-03, CI-SDK-08/10, RC-22 | high | owner trust decision (R-BLOCK-1) |
| D2RLoader / D2RCore 1.4.0 | trust prompt for players (first start, every DLL change) | B3, C, E | at risk | runtime (prompt seen) + static | R-SMOKE-T1; B3-05, C-09 | CI-SDK-08/10, RC-22 | high | owner run that clicks Allow (R-BLOCK-1) |
| D2RLoader / D2RCore 1.4.0 | integrity watcher against plugins that patch D2RCore | R, A2 | confirmed broken (for the harness; by design) | runtime | R-SMOKE-T2: stop 0.2 s after load, `.rdata` RVA 0x7D0000-0x7D0FFF, exit 0xE0D2C001 | CI-BIN-02, RC-40 | high | none |
| D2RLoader / D2RCore 1.4.0 | integrity watcher scope over plugin thunk-slot swaps | V1 | at risk | static | v-review-1 gaps (charms.cpp 149/155, stash_stacks.cpp 240-262) | CI-BIN-02, RC-30 | medium | V1-X8 with plugins trusted |
| D2RLoader / D2RCore 1.4.0 | start-up with the full PD2R plugin set (hang or crash on first start) | A2, B2, V1 | unresolved: at risk | log-other | CI-BIN-13 AppHangB1 10:25:57 and 10:26:20, no FAULT line; not reproduced without plugins (R-SMOKE-T3) | CI-BIN-13, B2-07 | low | V1-X2 / V2-X6: audited build, trusted, wait 5 minutes |
| D2RLoader / D2RCore 1.4.0 | separate crash monitor process | A2, E, R | partially functional | runtime | R-SMOKE-T1 left one crash-report file; R-SMOKE-T3 clean close left none | CI-BIN-08, E-07 | medium | rerun of R-SMOKE-T1 path to see if the file is a leftover or a report |
| D2RLoader / D2RCore 1.4.0 | PE stamp at exeBase (image identity) | A2, R, V1 | confirmed broken (for stamp-keyed guards) | runtime (memory dump) | r-runtime memory differential: 0x69a774a9 on 1.4.0 vs 0x6ab3782c (1.3.1 loader file stamp) | CI-BIN-04, RC-01 | high | none |
| D2RLoader / D2RCore 1.4.0 | loader-owned game code (8,511 ranges, 578,518 bytes rewritten) | A2, R | at risk | offline (dumps 131-noplug, 131-pd2r, 140-noplug) | r-runtime memory differential: 3,839 owned rows, 274 new call sites, 11 new entry jumps; 12 plugin detour sites touched | CI-BIN-05, RC-03, UR-2 | high | dump with plugins (R-2) |
| D2RLoader / D2RCore 1.4.0 | ABI range 2-5 (ABI 4 plugins load) | A1, A2 | at risk | static | change-index static verdict; Cartographer WIP load (runtime, d2r-tools) shows an ABI 4 global plugin loads | CI-BIN-01 | high | R-1 smoke with plugins |
| D2RLoader / D2RCore 1.4.0 | new services reachable from ABI 4 (Stat, Combat, Chat, commands, TownChanged, CharacterCreated) | A1, V1 | at risk | static | change-index Q5; V1 X4; V2 X7 (serviceSize unverified); A1 Q3 answered: ABI 4 gets no TownChanged | CI-SDK-19..24, RC-13 | medium | V1-X4 / V2-X7 with a pin bump |
| D2RLoader / D2RCore 1.4.0 | ABI 5 aura callback `decideAura`, prime-evil mark | A1 | untested-blocked | static | change-index CI-SDK-24 (720d237) | CI-SDK-24, RC-06, UR-4 | high | V1-X5; needs ABI 5 build, refused by 1.3.1 |
| D2RLoader / D2RCore 1.4.0 | game folder path resolution through a junction | R | at risk | runtime | R-PATH-1: resolves to the junction target (other drive letter) | none (environment) | medium | none; tools that compare paths need a check |
| D2RLoader / D2RCore 1.4.0 | setup checksum for map-resource-set | R | at risk | runtime (log line) | R-SMOKE-T3 "Setup checksum unavailable=2:map-resource-set" | CI-LOG-13 | low | none; harmless in T3, meaning unknown |
| Loader MPQ (`d2rloader.mpq`) | 20 files added, 1 removed, 2 changed; collisions with PD2R | B3 | at risk | static | b3-data D-section; no new collision | CI-LOG-07, CI-LOG-09 | medium | visual check with plugins (R-3) |
| Loader layouts | new native pause, vendor, character create, monster HUD layouts under PD2R | B3 | at risk | static | B3-06 | CI-LOG-04, CI-LOG-09, RC-12 | medium | visual pass with core-ui on (R-3) |
| Loader native rule fixes and options | defaults that change PD2 behaviour | B3, B2 | at risk | static | B3-02, B3-03, B2-06 | CI-LOG-04/05, RC-11 | medium | feature sweep (R-3) |
| winhttp shim | present on the baseline folder, absent on the target | A2, V2 | untested-blocked | static | a2-binary folder diff; V2-X6 | CI-BIN-13 | low | V2-X6 shim vs target route |

## PD2R data, config, strings, assets, install, release

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| PD2R tables | compile and load (168 tables; 167 on 1.3.1) | B3, R | verified compatible | runtime | R-SMOKE-T3; answers B3-07 for load | CI-LOG-06 | high | none for load; rule behaviour in game not swept |
| PD2R strings | load (36/36 and 19/19 string files) | B3, R | verified compatible | runtime | R-SMOKE-T3 | CI-LOG-06 | high | none |
| PD2R string-ID numbering | new loader numbering for plugin strings | B3, V2 | at risk | static | V2 gap 12 | SDK c9e7fc2 | low | R-3 with plugins |
| PD2R character load | menu with 8 characters, level-99 character into Hell Act 5 town, 60 s idle | R | verified compatible | runtime | R-SMOKE-T3 | CI-LOG-02 | high | none |
| PD2R Save and Exit | writes saves, clean close | R | verified compatible | runtime | R-SMOKE-T3 | CI-LOG-02 | high | none (version word not read, see saves) |
| PD2R assets / HD layouts | own layouts and art next to new loader layouts | B3 | at risk | static | B3-06, b3 asset section | CI-LOG-09, RC-12 | medium | R-3 visual pass |
| PD2R mod config (`d2rloader.toml` in mod) | stash keys after first start (0 tabs / 99 stacks in session 1) | B3, V2 | at risk | log-other + static | B3-01 corrected by V2 (one-time migration at 10:24:55, P12/P13) | CI-LOG-04, RC-20 | high | V2-X1: config plus 26-page stash on first start |
| PD2R mod config | `item_percent_stat_fix` default true | B3 | at risk | static | B3-02; V2 stripping risk | CI-LOG-05, RC-11, RC-20 | medium | R-3 tooltip and damage check |
| PD2R mod config | native defaults: relocated drops, merc gear on hire, shared gold pays | B3 | at risk | static | B3-03 | CI-LOG-04, RC-11 | high (apply), low (impact) | R-3 |
| PD2R mod config | `use_shared_gold_for_payments` vs gold pool and 5M cap | V2 | at risk | static | V2 gap 6 | CI-LOG-04, RC-11 | low | R-D3 / V2-X2 |
| PD2R release (`release.toml`) | loader pin `loader_versions = ["1.3.1-beta"]` | B3, E | at risk | static | B3-04, E-01, E-06 | RC-21 | high | first 1.4.0 release staging run |
| PD2R install (`tools/install.ps1`) | install into a running game; files locked by D2RCore | E | at risk | static | E-12, B3-05 | CI-SDK-08, CI-LOG-13, RC-41 | medium | R-5 install with game open (owner) |
| PD2R companions manifest | 11 pinned third-party companions | B1, C2 | partially functional | log-other | c2 section classes (below) | RC-23 | medium | RR-C2-01..09 |
| PD2R stray DLLs | two stray loot filter DLLs in `<mod>\d2rloader\` | C2 | at risk | static | C2-09 | CI-SDK-08 | low | none (not loaded) |

## PD2R plugins: core-events (34 parts)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-events | plugin load, image check | B1 | confirmed broken (guard) | log-other | B1-04, D-12: "image 0x69a774a9 (expects 0x6ab3782c, MISMATCH)" | CI-BIN-04, RC-01 | high | R-1 audited build (R-BLOCK-1) |
| core-events | 29 parts off by the guard: nativemaps, nativeopen, cube, open, mapevents, placements, arena, keys, maxlevel, trist, lucion, primes, temple, events, lucionai, rathmaai, dcloneai, uberkey, dclonefort, guardianai, wanderer, treasurefallen, invaders, invaderart, megademonai (and pool, altar, rathmalife, gheedstore below) | B1 | confirmed broken | log-other | B1-04 (V1: counts match logs) | RC-01 | high | R-1 |
| core-events | wired, not parts: horazon, map_open, lucion_chests, native_zhar | B1 | at risk | static | b1 inventory | RC-01 | medium | R-3 feature sweep |
| core-events `nativestats` | PlayerTick hook, fixed-RVA calls with imageBase 0 | B1, V1 | at risk | log-other (part ON) + static | B1-01; V1: AV expected at 0x34b440 on the first server player tick in town; crash_guard only logs | RC-02, CI-BIN-04 | high | V1-X3 nativestats in town, on and off |
| core-events `nativearea` | AreaMonsterLevel, DropItemAt hooks | B1, V1 | at risk | log-other (part ON) + static | B1-01 (area) corrected: trigger is a treasure-class drop (kill or chest), not an inventory drop | RC-02 | high | R-2 corrected: kill a monster or open a chest (out of town, owner) |
| core-events `nativeunique` | fixed offsets unverified | B1 | at risk | log-other (part ON) + static | B1-03 | RC-02 | medium | R-3 |
| core-events `anyamaps` | AnyaGiftExecute, unchecked offsets | B1, V1 | at risk | log-other (part ON) + static | B1-03; V1 gap | RC-02 | medium | R-3 |
| core-events `ormusring` | CorruptItem, SendItem, ItemStorePage by fixed RVA | B1, V1 | at risk | log-other (part ON) + static | B1-03 (maps/ormus_ring.cpp 42-55) | RC-02 | high | R-3 |
| core-events `pool` | six pool growths; 1.4.0 covers entity and renderer | B1, V1 | superseded (2 of 6) / at risk (double growth) | static | B1-06 corrected by V1 | CI-LOG-14, RC-10 | medium | V1-X7 entity pool on and off |
| core-events `altar` | altar page registration behind the gate | D, V2 | at risk | log-other (part off) + static | D-02 corrected: gate at `ubers/parts.cpp:65-84`; outcome "items removed OR load stopped" (P4/P5) | CI-SDK-15, RC-09 | medium | V2-X3 altar |
| core-events `rathmalife` | poison shared life | B1, V1 | confirmed broken | log-other | off by the guard; DamageTypeStepSlot cache-only; PoisonApply/PoisonApplyHook signatures not found on 1.4.0 | RC-01, RC-03, RC-05 | high | R-1 then R-3 |
| core-events `gheedstore` | hook at 0x10CE6A next to changed bytes | U, R | confirmed broken (guard) / at risk (site) | log-other + offline | r-runtime 12 changed sites; remediation attribution | RC-01, RC-03 | medium | dump with plugins |
| core-events map events | map stack use through `0x4f40c0` dispatch | D | at risk | static | D-05 (`map_events.cpp:496-499`) | CI-SDK-11/12, RC-08 | medium | R-D4 |
| core-events custom pages | page ownership on 1.4.0 (247 pages limit) | D | at risk | static | D-03 | CI-SDK-15, CI-LOG-08 | medium | R-D2 |

## PD2R plugins: core-rules (14 parts, 63 rules)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-rules | plugin load, image check | B2 | confirmed broken (guard) | log-other | B2-01 | CI-BIN-04, RC-01 | high | R-1 |
| core-rules part `skills` | all 63 rules: TempBuff, Router, StrikeForAll, ReviveAuraEvent, Smite, ReviveDo, AllyBuff, FendSplash, SummonThink, Frenzy, Sacrifice, Redemption, DragonTalonKick, Unsummon, MindBlast, MonsterCurse, ToHit, Leech, BaalWaveDelay, GoldCap, MonsterLifePerPlayer, SacrificeHitFlag, PortalStateTime, Whirlwind, SkeletonKey, WhirlwindStart, GrimWardCorpse, PortalRoomClasses, InfernoStart, AuraChargeRate, MeleeReach, SkillSequences, PetLeash, QuestDropGame, RunningDefense, SacrificeMissile, ChillingArmor, PortalTravel, Decoy, HungerCorpse, KickBase, MonsterManaSteal, SheetToHit, UnlimitedBooks, WeaponDurability, StashGoldCap, BusyModeGate, SpinOnHit, HolySwordParry, HitWindow, BladeSentinelRules, Raven, BloodGolem, HolyBoltHeal, GustCooldown, PowerStrike, Taunt, SlowMissiles, Thorns, HydraFireball, VoidKnightMissile, UberCloakRestriction, DodgeNoMode | B2 | confirmed broken | log-other | B2-01; control 1.3.1 skills 140/140 | RC-01 | high | R-1 then R-3 sweep |
| core-rules parts `arena`, `items`, `mercs`, `cube`, `stacks`, `prices`, `almanac`, `shrines`, `loot`, `sockets`, `summons` | all hooks off by the guard | B2 | confirmed broken | log-other | B2-01; control items 27/27 | RC-01 | high | R-1 |
| core-rules part `bosses` (boss_aura) | aura pick: "umod 30 table entry is not a loader thunk" | B2 | confirmed broken | log-other | B2-02 (mandatory label downgraded to optional/ABI 5 while 1.3.1 is supported, V1) | CI-BIN-05, RC-06, UR-4 | high | V1-X5 ABI 5 `auras[1]` |
| core-rules part `mercai` | RecordOffsets cache-only, part off | B2 | confirmed broken | log-other | B2-04 | RC-03 | high | R-1 |
| core-rules relay reserve | relay pages held | B2 | at risk | log-other (held) | b2 target log | CI-SDK-01 | low | R-1 |
| core-rules merc gear (`merc_rules` PatchMercGear) | installed at 0x472c2d and 0x159f0d; TerminateProcess path unchecked | B2, V1 | at risk | log-other (installed) + static | V1 gap | RC-02 | medium | R-3 merc hire |
| core-rules PathSetTargetXY call site | signature not found (Rip-kind call site) | B2, V1 | at risk | offline (361/367 scan) | B2-03 corrected: callee may be intact | RC-03 | medium | V1-X6 bytes at the old call site |
| core-rules poison (PoisonApply, PoisonApplyHook 0x4518c9) | signatures not found; site changed | B2, R | at risk | offline | r-runtime signatures; 12 changed sites | RC-03, RC-05 | high | dump with plugins |
| core-rules item event node hiding | depends on D2RCore internals | B2 | at risk | static | B2-05 (high once B2-01 is fixed) | RC-07 | medium | R-3 |
| core-rules gold rules (GoldCap, StashGoldCap) | native gold options overlap; personal stash clamp | B2, D, V2 | at risk | static | B2-06, D-04 corrected (shared tabs not clamped on load; personal stash at risk of 2.5M clamp) | CI-LOG-04, RC-11 | medium | V2-X2 personal stash gold |
| core-rules shared gold pool | pool through command dispatch | D, V2 | at risk | static | D-05 corrected: wrappers cannot change bytes, pool becomes refuse-only, pin bump needed | CI-SDK-11/12, RC-08 | medium | R-D4 |
| core-rules UnlimitedBooks / almanac | partly superseded by 1.4.0 | B2 | superseded (partly) | static | B2-09 | CI-LOG-05 | medium | R-3 |
| core-rules thunk hooks (charms, stash_stacks) | ThunkSlotRva / SwapThunkSlot | V1 | at risk | static | B2-08 overturned (RedirectCall not affected by CI-SDK-01); exposure is the thunk swap | CI-BIN-05, RC-30 | medium | V1-X8 |
| core-rules `stash_stacks.cpp:173-175` | `.rva` member used instead of the live entry | B1 | at risk | static | b1 note (same bug as B1-02) | RC-02 | high | R-3 stash stacking |
| core-rules address constants | 62 of 68 same; 6 are loader jumps on both loaders | R | at risk | offline | r-runtime memory differential | RC-03 | medium | dump with plugins |
| core-rules start-up involvement | crash vs hang at render init | B2, V1 | unresolved: at risk | log-other | B2-07 (unsupported both ways, V1) | CI-BIN-13 | low | V1-X2 |

## PD2R plugins: core-ui (15 parts), settings-host, placements, common, tests

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| core-ui | plugin load, image check | B1 | confirmed broken (guard) | log-other | B1-04 | CI-BIN-04, RC-01 | high | R-1 |
| core-ui parts off: pictures, quantity, palette, corrupt, menunames, descdam, automap | guarded parts | B1 | confirmed broken | log-other | B1-04 | RC-01 | high | R-1 |
| core-ui `lock` (padlock) | 0x4F2FA0 starts a 402-byte rewritten block; PlrMsgDispatch 0 matches | B1, D, R | confirmed broken | log-other + offline | B1-07 (ABI 5 wording corrected), D-05, CI-BIN-12 | CI-BIN-05, CI-SDK-11/12, RC-04, RC-08 | high | R-1 |
| core-ui `tabtips` | `item_quantity.cpp:182-183` `.rva` | B1, V1 | at risk | log-other (part ON) + static | B1-02 | RC-02 | high | R-3 tooltip |
| core-ui `split` | `stack_split.cpp:226-242` fixed RVAs | B1, V1 | at risk | log-other (part ON) + static | B1-02 (plugin.cpp "SDK only" comment false) | RC-02 | high | R-3 stack split |
| core-ui `affinity` | `cells.cpp:120`, `stacking.cpp:11` | B1 | at risk | log-other (part ON) + static | B1-02 | RC-02 | high | R-3 |
| core-ui `padbinds`, `hotkeys`, `monsters` | hooks near loader-owned code; monsters copies live entry bytes | B1 | at risk | log-other (parts ON) + static | B1-10 | RC-03, RC-12 | medium | R-3 |
| core-ui `tabs` | stash tabs repair (`add_shared_tabs = 19`, `set_materials_limit = 255`) | B1, B3, D | partially functional | log-other | B3-01: only core-ui's repair restored the keys | RC-20 | medium | V2-X1 |
| core-ui render pass | new loader render pass | B1, V1 | at risk | static | B1-09, V1 gap CI-LOG-10 | CI-LOG-10, RC-12 | medium | R-3 visual pass |
| core-ui widget setters | WidgetService works only on 1.4.0 (64 bytes on 1.3.1) | B1, V1 | at risk | static | B1-05 understated (V1) | CI-SDK-02, RC-12 | medium | R-3 |
| settings-host (`host`) | settings pages, loot filter route | B1 | confirmed broken | log-other | B1-05: part off | RC-01 | high | R-1 |
| placements | data only, read by core-events `placements` | B1 | untested-blocked | static | b1 inventory | RC-01 | medium | R-1 then R-3 |
| common | header-only (stash_home.h and others) | B1 | at risk | compile | D-08 | RC-01 | low | covered by the plugins that include it |
| PD2R plugin tests | 34/34 pass at the pin and at upstream head | B1 | at risk (offline only) | compile | b1 compile section | RC-13 | high | not a runtime proof; none |
| PD2R plugins at upstream SDK head | head build declares ABI 5, refused by 1.3.1 | B1, C, E | at risk | compile + static | B1-08, C-07, E-08 | CI-BIN-01, RC-13, RC-14 | high | V1-X5 |

## Saves and multiplayer

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| Character saves | one-way v5 0x44520005 to v6 0x44520006 | D, V2 | at risk | runtime (saves written) + static | D-01 corrected (backup claim overstated, ten-session rotation); R-SMOKE-T3 wrote saves, version word not read | CI-LOG-02, CI-SDK-15, RC-24 | high | R-D1 read the version word on the Slot5 saves |
| Character saves | 1.3.1 opens a v6 copy; restore UI | D, V2 | at risk | static | E-06 downgrade trap, D-01 | CI-LOG-02, RC-24 | high | V2-X5 |
| Shared stash (.d2i, 26 pages) | migration to v6 on 1.4.0 | D, V2 | unresolved: at risk | static | D-01 shared-stash part unsupported but plausible (V2) | CI-LOG-02, RC-24 | low | R-D1 |
| Shared stash | baseline vs target tab counts in one shared file | D | at risk | static | D-08 | RC-20 | low | R-D1 |
| Personal stash gold | clamp to 2.5M with PD2R's cap off | D, V2 | at risk | static | D-04 corrected | CI-LOG-04, RC-11 | medium | V2-X2 |
| Custom pages (altar) | items removed or load stopped when the page provider is off | D, V2 | at risk | static | D-02 corrected | CI-SDK-15, RC-09 | medium | V2-X3 |
| Custom pages | two active page plugins block a v5 load | D | at risk | static | D-03 | CI-LOG-08, RC-09 | medium | R-D2 |
| Custom pages on a TCP/IP guest | "requires a local or TCP/IP host session" | V2 | untested-blocked | static | V2 gap 3 | CI-SDK-15 | low | R-D5 two-game run (owner) |
| Backups | rotation of loader backups over ten sessions | D, V2 | at risk | static | D-01 corrected (P1) | CI-LOG-02, RC-24 | medium | R-D1 |
| TCP/IP | cross-version 1.3.1 vs 1.4.0 refused | D | at risk (intentional upstream change) | static | D-06 | CI-LOG-03, RC-25 | high | R-D5 |
| TCP/IP | same-version play with the PD2R set | D | untested-blocked | none | d-saves-mp N1-N10 | RC-25 | n/a | R-D5 (owner, R-BLOCK-1) |
| Shared plugin set | a companion that refuses on one side changes the Shared set | D, C2 | at risk | log-other + static | D-06 (limited to mixed PD2R builds, V2), C2-10 | CI-LOG-03, RC-25 | medium | R-D5 |
| Client command handlers | host command rework (N6, N7) | D | at risk | static | D-05 | CI-SDK-11/12, RC-08, UR-3 | medium | R-D4 |
| Save tools (toolkit `saves.py`, `save_edit.py`) | no version gate on v6 | D | at risk | static | D-09 | CI-SDK-15, RC-41 | medium | R-D1 on copies |
| multispec side file | Recovery copy may omit it | D | at risk | static | D-10 | none | medium | none |
| Character creation | no PD2R creation hook to migrate | D | at risk (none expected) | static | D-11 | CI-SDK-20 | high | none |
| Payload size | 4096 on 1.4.0; Cartographer caps at 224 | D | at risk (none expected) | static | D-07 | CI-SDK-09 | medium | none |

## d2r-tools plugins (global, no trust prompt)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| cartographer (0.1.0 WIP build) | load on 1.4.0, 104 of 105 parts, menu only | R | partially functional | runtime | r-runtime d2r-tools run (Slot11) | CI-BIN-01 | high | in-game map run (R-5) |
| cartographer | LutUpload entry bytes changed: map Hue/Saturation off | R | confirmed broken | runtime | R-TOOLS-1 | CI-BIN-05, RC-30 | high | none |
| cartographer 0.1.3 (released) | released build on 1.4.0; retired by PD2R | C | untested-blocked | static | c-companions, C-04 | RC-32 | medium | R-5 released set |
| dps-counter 1.0.1 | hook 0x44a9b0; shipped by PD2R | C | at risk | log-other (loaded) | c-companions; C-05 | RC-32 | low | RR-05 |
| potion-counter 1.0.1 | hooks 0x846170, 0x856220; shipped by PD2R | C | at risk | log-other (loaded) | c-companions | RC-32 | low | R-5 |
| better-xp-bar | guard includes thunk displacement | C, V2 | at risk | static | C-02 (readUnitStat optional, V2) | RC-30 | medium | R-5 |
| multispec | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04, D-10 | RC-01, RC-32 | medium | RR-01 |
| player-bars | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | RR-01 |
| quick-npc | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | RR-01 |
| scrollable-waypoints | fixed RVAs for image 0x6ab3782c | C | at risk | static | C-04 | RC-01, RC-32 | medium | RR-08 |
| better-auras (unreleased) | unguarded fixed address 0x3e2b64c; 0x437460 refused | C, V2 | at risk | static | C-01 downgraded: likely fails open (all-or-none hooks) | CI-BIN-06, RC-30 | medium | V2-X8 |
| better-automap (unreleased) | Tab slot vs fixed thunk 0x3e2b16c | C, V2 | at risk | static | C-03 (fix ID CI-SDK-02, pin bump mandatory) | CI-LOG-01, RC-31, RC-13 | medium | R-5 |
| monster-count (WIP) | not built | C | untested-blocked | none | c-companions | RC-32 | n/a | build first |
| d2r-tools suite metadata | `suite.json` says loader 1.3.1 | C | at risk | static | C-08 | RC-32 | high | next release |
| d2r-tools SDK pin 717f727 | behind toolkit; lacks key listeners | C, V2 | at risk | static | C-06 (mandatory for C-03) | RC-13 | high | none |
| d2r-tools at upstream head | 11 of 11 build; head declares ABI 5 | C | at risk | compile | C-07 | CI-BIN-01, RC-13 | high | none |
| d2r-tools native services | widget, key, combat services cover home-made code | C | at risk (optional) | static | C-10 | CI-SDK-02, CI-SDK-23 | high | none |

## Third-party companions shipped by PD2R (all mod plugins, pinned by sha256)

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| Pyre Loot Filter | filter on 1.4.0 | C2 | at risk | log-other (loaded) | C2-07 | RC-23 | medium | RR-C2-01 |
| Pyre Stash Search | refuses D2RCore verification | C2 | confirmed broken | log-other (same pinned binary, other PD2R build, one run) | C2-02 | CI-BIN-02/05, RC-23 | high | author fix |
| Item Roll Ranges | D2RCore PE fingerprint refusal; native ranges cover part | C2 | confirmed broken (partly superseded) | log-other | C2-05 | CI-BIN-02/05, CI-LOG-04/05, RC-23 | high | author fix |
| Controller QOL Updates | patch refusals, some parts on | C2 | partially functional | log-other | C2-04 | CI-BIN-05/06, RC-23 | medium | RR-C2 run with a pad |
| Buff HUD (`d2rl-buffhud.mpq`) | HUD on 1.4.0; MPQ precedence | C2, V2 | at risk | log-other (loaded) | C2-07, V2 gap 7; C2-11 Blood Golem opt-out gone on 3.4 (both loaders, pre-existing) | CI-LOG-07, RC-23 | medium | RR-C2 |
| Left Click Auras | byte checks at 0x12BB40, 0x437460, 0x433D20; only move-only clicks on | C2 | confirmed broken | log-other | C2-03 | CI-BIN-06, RC-23 | high | author fix |
| Cast Triggers (ABI 3) | dispatcher signature fails on game 95032 under 1.3.1 too | C2 | untested-blocked on 1.4.0 (pre-existing broken on 3.4, control log) | log-other (control) | C2-01 | game update, CI-BIN-05, RC-23 | high | author fix; R-1 |
| Bind and Summon (ABI 2) | legacy ABI on 1.4.0 | C2 | untested-blocked | none | C2-07 | CI-BIN-01, RC-23 | n/a | RR-C2 (R-BLOCK-1) |
| Ethereal Item Rules (ABI 3) | rules on 1.4.0 | C2 | at risk | log-other (loaded) | C2-07 | RC-23 | low | RR-C2 |
| Progressive Affixes (ABI 3) | affixes on 1.4.0 | C2 | at risk | log-other (loaded) | C2-07 | RC-23 | low | RR-C2 |
| Mercenary Drop On Hire | hooks not committed; native option replaces it | C2 | confirmed broken / superseded | log-other | C2-06 | CI-BIN-05, CI-LOG-04, RC-23 | high | RR-C2-04 |
| All companions | no author claims 1.4.0 support | C2 | at risk | static | C2-08 | RC-23 | high | none |

## Toolkit, test harness, launcher, installer, CI

| Component | Feature | Owner | Classification | Evidence type | Evidence | RC / CI | Conf. | Verification blocker |
|---|---|---|---|---|---|---|---|---|
| plugin-common `build_guard` | stamp compare vs 0x6ab3782c | E, V1 | confirmed broken | log-other | E-02, B1-04, B2-01, D-12 | CI-BIN-04, RC-01 | high | none |
| plugin-common signature scanner | 361 of 367 resolve on 1.4.0 | E, R | partially functional | offline (runtime dump) | r-runtime signatures: PoisonApply, PoisonApplyHook, SpawnCheatKey, PathSetTargetXY missing; 2 cache-only | RC-03 | high | none |
| plugin-common SDK pin 03a5af9 | ABI 4; new headers absent | E, A1 | at risk | static | E-08 | RC-13 | high | V1-X4 |
| plugin template | builds at both SDKs | E | at risk | compile | e-tooling | RC-41 | medium | none |
| toolkit slot sync (`game_slots.py`) | copies 1.4.0 loader into 1.3.1 control slots | E, V2 | at risk | static | E-03 corrected (4 of 5 slot configs) | RC-41 | high | none (guarded by process) |
| toolkit `game_ctl start` | waits for "D2R startup complete." | E, R | confirmed broken | runtime | R-HARNESS-2, E-05 upgraded | CI-LOG-13, RC-40 | high | none |
| toolkit `game_ctl stop` | reports success while processes survive | R, E | confirmed broken | runtime (seen once, during the dialog) | R-PROC-1, E-04 | CI-BIN-08, RC-40 | medium | rerun stop outside a dialog |
| toolkit unattended start with mod plugins | trust gate, zero-plugin false pass | E, R | confirmed broken | runtime | E-04 confirmed, R-SMOKE-T1 | CI-SDK-08/10, RC-22, RC-40 | high | none |
| toolkit log readers | new log format | E | partially functional | runtime | R-HARNESS-2 (startup line); other lines read in R-SMOKE-T3 | CI-LOG-13, RC-41 | medium | none |
| toolkit crash-file checks | live monitor report per session | E | at risk | runtime (file seen in T1) + static | E-07 | CI-BIN-08, RC-41 | medium | rerun T1 path |
| toolkit `unit_probe`, `image_bytes` | stamp-keyed | E | at risk | static | E-10 (strict downgrade from confirmed broken) | RC-41 | high | first probe run on 1.4.0 |
| toolkit `dump_image` | stamp-keyed; lane R used its own dump | E | at risk | static | E-10 | RC-41 | medium | first dump_image run on 1.4.0 |
| toolkit `make_signatures` | new image | E | at risk | static | E-10 | RC-03, RC-41 | medium | signature regeneration run |
| toolkit `release/stage.py` | `check_game_image` expects the exe's own stamp | E | at risk | static | E-01 downgraded (High to Medium; empty key skips) | RC-21, RC-41 | high | staging run from a 1.4.0 game |
| toolkit catalog | loader version lists | E | at risk | static | e-tooling (strict downgrade from verified compatible) | RC-21 | medium | none |
| toolkit downloader | version string warning on 1.4.0 | E | at risk | static | E-11 | RC-21 | high | none (PD2R does not ship it) |
| toolkit downloader `imageTimestamp` | unused | E | at risk | static | e-tooling (strict downgrade) | none | medium | none |
| toolkit `modkit install` | refuses install into a running game | E | at risk | static | E-12 | CI-SDK-08, RC-41 | medium | R-5 |
| toolkit save tools | no v6 gate | D | at risk | static | D-09 | RC-41 | medium | R-D1 |
| toolkit knowledge docs | stamp and image claims | E, V2 | at risk | static | E-09 partly corrected (only the stamp key in `d2r-93847-addresses.md:3` is false, P24) | RC-41 | high | none |
| toolkit `examples/showcase` | not inventoried for 1.4.0 | V2 | untested-blocked | none | V2 gap 10 | none | n/a | none owned |
| toolkit `.claude/skills` | not inventoried for 1.4.0 | V2 | untested-blocked | none | V2 gap 10 | none | n/a | none owned |
| toolkit modkit table / strings paths | no rows in lane E | V2 | at risk | runtime (indirect) | R-SMOKE-T3 shows the output loads; tool path not exercised on 1.4.0 | CI-LOG-06 | low | none owned |
| toolkit unit tests | 1151 pass | E | at risk (offline only) | compile | e-tooling | none | high | not a runtime proof |
| d2r-test-harness (`test-harness.dll`) | runs inside 1.4.0 | R, E | confirmed broken | runtime | R-HARNESS-1, R-SMOKE-T2 (patches D2RCore's IAT, watcher stops the game) | CI-BIN-02, RC-40, UR-5 | high | needs a harness that does not patch D2RCore |
| d2r-test-harness repo CI | not inventoried | E | untested-blocked | none | none | RC-40 | n/a | none owned |
| resurrected-launcher | `readiness.rs:123-128` reports LoaderUnsupported on 1.4.0 | E | at risk | static | E-06 (understated: downgrade trap) | RC-21 | high | launcher run against a 1.4.0 install |
| PD2R `release.toml` / launcher manifest | lists only 1.3.1-beta | B3, E | at risk | static | B3-04, E-06 | RC-21 | high | first 1.4.0 release |
| PD2R CI / build | builds at both SDKs | E | at risk | compile | e-tooling (strict downgrade from verified compatible) | RC-13 | medium | none |
| d2r-tools scripts | stamp defaults (`--stamp`) | E | at risk | static | E-10 | RC-41 | medium | none |
| pd2r-lootfilter | filter tooling | E | at risk | static | e-tooling | RC-23 | low | none owned |
| resurrected-web | site and docs | E | at risk | static | e-tooling | RC-21 | low | none owned |
| d2r-tools no-pet-collision and sibling worktrees | not classified | C, V2 | untested-blocked | none | V2 gap 9 | none | n/a | none owned |

## Unowned / no evidence

Rows with no runtime, log or static evidence, or no lane that owns the check:

1. Toolkit `examples/showcase` and `.claude/skills` (V2 gap 10).
2. Toolkit modkit table and strings paths: output loads (R-SMOKE-T3), the tools themselves were not run against 1.4.0.
3. d2r-tools no-pet-collision and the sibling worktrees (V2 gap 9).
4. d2r-test-harness repository CI.
5. monster-count (unbuilt WIP).
6. Bind and Summon (ABI 2) and the legacy ABI 2/3 path in general; chat-command clashes between plugins (V1 gap).
7. Custom pages on a TCP/IP guest (V2 gap 3) and same-version TCP/IP with the PD2R set.
8. `d2rl-buffhud.mpq` resource precedence against PD2R and loader MPQs (V2 gap 7).
9. `use_shared_gold_for_payments` against the gold pool and the 5M cap (V2 gap 6).
10. core-ui on the CI-LOG-10 render pass (V1 gap).
11. Install into a running game through `install.ps1` (E-12).
12. The two stray loot filter DLLs: which install route wrote them (C2-09).
13. pd2r-lootfilter and resurrected-web: static only, no owner for a run.
14. placements, common and the PD2R tests: compile only.
15. Build identity of the PD2R plugins on the target install (V1 section 0): not identified, so every log-other row is from an
    unknown build.

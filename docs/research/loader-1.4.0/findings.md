# D2RLoader 1.4.0-beta audit: findings index

One line per finding, grouped by root cause ([remediation-classes.md](remediation-classes.md)). Duplicates share one line that lists every ID. Every statement is the corrected one. Reviewer corrections that cite sources ([v-review-1](lanes/v-review-1.md), [v-review-2](lanes/v-review-2.md)) are applied, and runtime evidence ([lanes/r-runtime.md](lanes/r-runtime.md)) overrides both. Status values: stands / corrected / downgraded / overturned / unresolved. Classification per component: [matrix.md](matrix.md).

Caveat for every log statement: the target install runs a PD2R build that is not the audited one (V1 section 0) and has not been identified.

## RC-01 Image guard

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-04, B2-01, D-12, E-02 | `build_guard::Matches` compares the stamp at exeBase (0x69a774a9 on 1.4.0) with 0x6ab3782c, the stamp of the 1.3.1 loader file. As a result every engine part without `uses` is off on the target: 29 of 34 core-events parts, 7 of 15 core-ui parts, and all core-rules parts except relay reserve and merc gear | Critical | high | corrected (root cause CI-BIN-04, not CI-LOG-13; 0x69a774a9 also present under 1.3.1) | [b1](lanes/b1-plugins.md) [b2](lanes/b2-core-rules.md) [d](lanes/d-saves-mp.md) [e](lanes/e-tooling.md) |
| B1-05 | settings-host's only part is off. Its widget setters work only on 1.4.0 (WidgetService is 64 bytes on 1.3.1) | Medium | high | corrected (understated) | [b1](lanes/b1-plugins.md) |
| C-04 | Six d2r-tools plugins use fixed RVAs for image 0x6ab3782c. The game code layout is the same but the loader patches on top differ, so each site needs a byte check | Medium | medium | corrected (P24) | [c](lanes/c-companions.md) |

## RC-02 Fail-open engine calls

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-01 | nativestats is ON and calls fixed RVAs with imageBase 0. An access violation at 0x34b440 is expected on the first server player tick in town; crash_guard only logs it | Critical | high (static) | stands (runtime X3 owed) | [b1](lanes/b1-plugins.md) |
| B1-01 (area) | nativearea follows the same pattern. Its trigger is a treasure-class drop (a monster kill or a chest), not an inventory drop | Critical | high | corrected (R-2 trigger was wrong) | [v1](lanes/v-review-1.md) |
| B1-02 | Three core-ui parts call fixed RVAs: tabtips (`item_quantity.cpp:182-183` uses `.rva`), split (`stack_split.cpp:226-242`) and affinity (`cells.cpp:120`, `stacking.cpp:11`). core-rules `stash_stacks.cpp:173-175` has the same bug | High | high | stands | [b1](lanes/b1-plugins.md) |
| B1-03 | ormusring (`ormus_ring.cpp:42-55`) and the corruption roll (`corruption_roll.cpp:52-89`) call fixed RVAs. The anyamaps and nativeunique offsets are unverified | High | high | corrected (lines) | [b1](lanes/b1-plugins.md) |
| V1 gap | merc_rules PatchMercGear installs (0x472c2d, 0x159f0d) with an unchecked TerminateProcess path | Medium | medium | unresolved | [v1](lanes/v-review-1.md) |

## RC-03 Signatures and call sites

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| E-02, R | 361 of 367 signatures resolve on a 1.4.0 dump. Missing: PoisonApply, PoisonApplyHook, SpawnCheatKey, PathSetTargetXY. Cache-only: DamageTypeStepSlot, RecordOffsets | High | high | stands (dump) | [r](lanes/r-runtime.md) |
| B2-03 | PathSetTargetXY is a call-site signature. The call site changed; the callee may be intact | High | medium | corrected (X6) | [b2](lanes/b2-core-rules.md) |
| B2-04 | mercai is off because RecordOffsets is cache-only | Medium | high | stands | [b2](lanes/b2-core-rules.md) |
| B1-10 | padbinds, hotkeys and monsters hook near code that may be loader-owned; monsters copies the live entry bytes | Medium | medium | stands | [b1](lanes/b1-plugins.md) |
| R 12 sites | 12 of the 226 detour sites are near bytes that 1.4.0 changed. PD2R: 0x10CE6A, 0x495F51/65, 0x4518C9, 0x4F2FA0. Companions: 0x12BBE0, 0x4ACE80, 0x4BA0F0. Unattributed: 0x2C1DE1, 0x4A9520, 0x4BBAD1, 0x544C3B | High | high | stands | [r](lanes/r-runtime.md) |
| E-10 | dump_image, unit_probe, image_bytes, make_signatures and the d2r-tools `--stamp` default all assume that the exe stamp is the image stamp | Medium | medium | corrected (at risk, not broken) | [e](lanes/e-tooling.md) |

## RC-04 Padlock

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-07, D-05, CI-BIN-12 | core-ui lock FAILED: PlrMsgDispatch has 0 matches, and 0x4F2FA0 starts a 402-byte rewritten block | Medium | high | corrected (not an ABI 5 issue) | [b1](lanes/b1-plugins.md) [a2](lanes/a2-binary.md) |

## RC-05 Rathma poison

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| V1 | rathmalife is off by the guard, DamageTypeStepSlot is cache-only, and the poison site 0x4518C9 is now loader-owned | High | high | stands | [v1](lanes/v-review-1.md) |

## RC-06 Boss aura

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B2-02 | The aura pick fails because umod 30 is no longer a loader thunk. The ABI 5 decideAura route is optional while 1.3.1 is supported | High | high | corrected (mandatory label downgraded) | [b2](lanes/b2-core-rules.md) |

## RC-07 Item event dispatch

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B2-05 | Item event node hiding depends on D2RCore internals. It becomes a live risk once RC-01 is fixed | High after RC-01 | medium | stands | [b2](lanes/b2-core-rules.md) |

## RC-08 Client commands

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| D-05 | Host command handling is reworked. The padlock is off (log), the gold pool is likely off, and the map stack (0x4f40c0) is at risk. The SDK wrappers cannot change bytes, so the pool becomes refuse-only and map use needs a re-implementation plus a pin bump | Medium | medium | corrected | [d](lanes/d-saves-mp.md) |

## RC-09 Pages behind the gate

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| D-02 | The altar page provider is missing while the gate is closed (`ubers/parts.cpp:65-84`). An amulet on the altar page is either removed or stops the load | High | medium | corrected (location, outcome) | [d](lanes/d-saves-mp.md) |
| D-03 | A v5 character with items on custom pages does not load while two page plugins are active | Medium | medium | stands | [d](lanes/d-saves-mp.md) |

## RC-10 Pools

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-06 | core-events grows 6 pools and 1.4.0 covers 2 of them (entity, renderer), so the part is only partly superseded. Double growth of those 2 is a risk | Low | high | corrected (overstated) | [b1](lanes/b1-plugins.md) |

## RC-11 Native options

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B3-02 | `item_percent_stat_fix` defaults to true and PD2R does not set it, so ED on non-weapons now counts (4 jewel prefixes, Protector's Stone). Config sync can strip the key | Medium | medium | corrected (per-item rule) | [b3](lanes/b3-data.md) |
| B3-03 | New defaults are on: relocated drops, merc gear dropped on hire, shared gold pays shops | Low | high | stands | [b3](lanes/b3-data.md) |
| B2-06 | Native gold options overlap PD2R's gold rules | Low | medium | stands | [b2](lanes/b2-core-rules.md) |
| D-04 | Shared tabs are not clamped on load, but the personal stash is at risk of a 2.5M clamp while PD2R's cap is off. A per-tab key cannot express a pool | High | medium | corrected | [d](lanes/d-saves-mp.md) |
| B2-09 | Unlimited books and the almanac are partly superseded | Low | medium | stands | [b2](lanes/b2-core-rules.md) |
| C2-05, C2-06 | Native options replace part of Item Roll Ranges and all of Merc Drop On Hire | Medium/Low | high | stands | [c2](lanes/c2-third-party-companions.md) |

## RC-12 UI rework

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-09 | core-ui may draw in the wrong pass after the render pass rework | Medium | medium | stands | [b1](lanes/b1-plugins.md) |
| B3-06 | The new loader layouts replace the pause, vendor, character-create and monster HUD layouts | Low | medium | stands | [b3](lanes/b3-data.md) |

## RC-13/RC-14 SDK pin, one release

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B1-08, C-07, E-08 | A head build declares ABI 5, which 1.3.1 refuses. Bump the pin only after the move to 1.4.0, or declare ABI 4 explicitly | High (process) | high | stands | [b1](lanes/b1-plugins.md) [c](lanes/c-companions.md) [e](lanes/e-tooling.md) |
| C-06 | The d2r-tools pin 717f727 lacks key listeners (9b06f39), so the bump is mandatory for C-03 | Low | high | corrected | [c](lanes/c-companions.md) |
| Q5/X4/X7 | ABI 4 reaches the Stat, Combat and Chat services on paper, but serviceSize is unverified. ABI 4 listeners get no TownChanged | Medium | medium | unresolved | [change-index](change-index.md) |
| C-10, D-11 | Native widget, key, combat and character-created services are available (optional) | Info | high | stands | [c](lanes/c-companions.md) |
| V1 | StatService is not a replacement for core-ui's split write path | Info | high | stands | [v1](lanes/v-review-1.md) |
| C-05 | The combat and stat services sit near the dps-counter and better-auras hooks | Medium | low | stands | [c](lanes/c-companions.md) |
| B1-11 / B1-12 | GetLevelIdFromUnit is present / the docs describe 1.3.1 | Info/Low | high | stands | [b1](lanes/b1-plugins.md) |

## RC-20 Config sync

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B3-01 | The first 1.4.0 session (10:24:55) rewrote the mod config once. Only core-ui's repair restored the stash keys, so that session ran with 0 tabs / 99 stacks | Medium | high | corrected (P12/P13) | [b3](lanes/b3-data.md) |
| R-CFG-1 | The loader config grew from 9,241 to 14,616 bytes and kept every value | Info | high | stands (runtime) | [r](lanes/r-runtime.md) |
| D-08 | The two installs share one stash with 19 and 77 tabs, so pages may be dropped | Medium | low | stands | [d](lanes/d-saves-mp.md) |

## RC-21 Release pins

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B3-04, E-06 | release.toml lists only 1.3.1, so the launcher says LoaderUnsupported for every 1.4.0 player. A player who rolls back meets v6 saves | High | high | corrected (understated) | [e](lanes/e-tooling.md) |
| E-01 | stage.py expects the exe stamp; an empty key skips the check | Medium | high | downgraded | [e](lanes/e-tooling.md) |
| E-11 | The downloader warns on 1.4.0; PD2R does not ship the downloader | Low | high | stands | [e](lanes/e-tooling.md) |
| E-09 | Only the stamp key in `d2r-93847-addresses.md:3` is false | Low | high | corrected (P24) | [e](lanes/e-tooling.md) |

## RC-22 Trust

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| R-BLOCK-1, R-SMOKE-T1 | The trust dialog defaults to Cancel. Setting trusted_mods was refused by the permission system, so no PD2R plugin ran on 1.4.0 | Critical (audit) | high | stands | [r](lanes/r-runtime.md) |
| B3-05, C-09 | Players are prompted on the first start and after every DLL change, and the files are locked while the game runs | Low | high | stands | [b3](lanes/b3-data.md) |
| E-04 | An unattended start stalls on the prompt and gives a false zero-plugin pass | High | medium | corrected (confirmed, understated) | [e](lanes/e-tooling.md) |

## RC-23 Companions

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| C2-01 | Cast Triggers' signature fails on 95032 under 1.3.1 too (pre-existing) | High | high | stands | [c2](lanes/c2-third-party-companions.md) |
| C2-02 | Stash Search refuses D2RCore verification | High | high | stands (log) | same |
| C2-03 | Left Click Auras refuses 0x12BB40, 0x437460 and 0x433D20 | High | high | stands (log) | same |
| C2-04 | Controller QOL loses identify, aim, Cube, transfer and pad input | Medium | medium | stands (log) | same |
| C2-07 | Five companions load but were never in a game on 1.4.0 | Medium | high | stands | same |
| C2-08 | No author claims 1.4.0 support | Medium | high | stands | same |
| C2-09 | Two stray loot-filter DLLs exist outside the manifest | Low | low | stands | same |
| C2-11 | The Buff HUD Blood Golem opt-out is gone on 3.4 under both loaders (pre-existing) | Info | high | stands | same |

## RC-24 Saves

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| D-01 | One save under 1.4.0 moves a character from v5 to v6 for good, and it no longer loads on 1.3.1. The stash migration is plausible but unsupported, the backup claim is overstated, and backups rotate over 10 sessions | Critical (rollback) | high/low | corrected (P1) | [d](lanes/d-saves-mp.md) |
| D-09 | The save tools have no v6 gate | Medium | medium | stands | same |
| D-10 | A Recovery copy probably omits multispec's side file | Low | medium | stands | same |
| R-SMOKE-T3 | The Slot5 saves were written on 1.4.0; the version word was not read | Info | high | unresolved | [r](lanes/r-runtime.md) |

## RC-25 Multiplayer

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| D-06, C2-10 | No TCP/IP between 1.3.1 and 1.4.0. A companion that refuses on one side changes the Shared set (only for mixed PD2R builds) | Low now / High MP | high | corrected (scope) | [d](lanes/d-saves-mp.md) |
| D-07 | The 4096 payload is fine; Cartographer caps at 224 | Low | medium | stands | same |

## RC-30/31/32 d2r-tools

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| R-TOOLS-1 | Cartographer's LutUpload bytes changed, so map Hue/Saturation is off (WIP, runtime) | Medium | high | stands | [r](lanes/r-runtime.md) |
| C-01 | better-auras has an unguarded 0x3e2b64c and 0x437460 is refused. It likely fails open | Medium | medium | downgraded | [c](lanes/c-companions.md) |
| C-02 | The better-xp-bar guard includes the thunk displacement. readUnitStat is optional, with a 1.3.1 fallback | Medium | medium | stands | same |
| C-03 | better-automap's Tab slot compare. Fix with CI-SDK-02 listeners (not CI-SDK-17) after a pin bump | Medium | medium | corrected | same |
| C-08 | suite.json says 1.3.1 | Low | high | stands | same |
| B2-08 + V1 | RedirectCall is not hit by CI-SDK-01. The exposure is ThunkSlotRva/SwapThunkSlot (charms.cpp 149/155, stash_stacks.cpp 240-262) | Medium | medium | overturned (B2-08) | [v1](lanes/v-review-1.md) |

## RC-40/41 Harness and tooling

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| R-HARNESS-1, R-SMOKE-T2 | The harness patches D2RCore's IAT, and the watcher stops the game after 0.2 s (0xE0D2C001) | Critical (audit) | high | stands | [r](lanes/r-runtime.md) |
| R-HARNESS-2, E-05 | start waits for "D2R startup complete.", which 1.4.0 no longer writes, so start always times out | Medium | high | corrected (upgraded) | same |
| R-PROC-1 | stop reports success while the processes survive (seen once) | Medium | medium | stands | same |
| E-03 | Slot sync would put 1.4.0 into the control slots (4 of 5 configs) | High | high | corrected | [e](lanes/e-tooling.md) |
| E-07 | A live monitor report file stays per session | Medium | high | unresolved (left after T1, absent after T3) | same |
| E-12 | Installs into a running game fail; install.ps1 is unverified | Low | medium | stands | same |
| R-PATH-1 | The game folder resolves through the junction | Low | medium | stands | [r](lanes/r-runtime.md) |
| R-BLOCK-2 | No plugin sweep is possible until the harness and start are fixed | Critical (audit) | high | stands | same |

## No single RC

| ID | Statement | Sev | Conf | Status | Link |
|---|---|---|---|---|---|
| B2-07, CI-BIN-13 | AppHangB1 at 10:25:57 and 10:26:20, about 21 s, no FAULT line. Neither a crash nor a hang is proven, and the cause is open (plugins, environment, winhttp shim). It did not recur without plugins | Critical if linked | low | unresolved | [b2](lanes/b2-core-rules.md) [a2](lanes/a2-binary.md) |
| B3-07 | Tables and strings load on 1.4.0 (168 tables; 36/36 and 19/19) | Info | high | corrected (answered by T3) | [r](lanes/r-runtime.md) |
| start count | A2 counts 2 target starts; V1 counts at least 3 | Info | medium | unresolved | [v1](lanes/v-review-1.md) |

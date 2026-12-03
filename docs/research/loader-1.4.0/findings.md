# D2RLoader 1.4.0-beta audit: findings index

One line per finding, grouped by root cause ([remediation-classes.md](remediation-classes.md)). Duplicate findings share one line that lists every ID.

Every statement is the corrected one. Reviewer corrections that cite sources ([v-review-1](lanes/v-review-1.md), [v-review-2](lanes/v-review-2.md)) are applied. Runtime evidence ([lanes/r-runtime.md](lanes/r-runtime.md)) overrides both. Revision K2 adds lane R phase R2: Slot5 on 1.4.0 with the audited PD2R build and its 17 plugins, keys only.

Status values: stands / corrected / downgraded / overturned / unresolved / confirmed at runtime / not reproduced / resolved / new.

Classification per component: [matrix.md](matrix.md). Upstream issue numbers (#n): [upstream-requests.md](upstream-requests.md).

## RC-01 Image guard

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-04, B2-01, D-12, E-02 | `build_guard::Matches` compares the stamp at exeBase (0x69a774a9 on 1.4.0) with 0x6ab3782c, the 1.3.1 loader stamp. On the audited build every engine part without `uses` stays off. core-events: only nativestats, nativearea, nativeunique, anyamaps and ormusring stay on. core-rules: only merc gear stays on. core-ui: 7 parts off. settings-host: off | Critical | high | confirmed at runtime (R2-1); root cause CI-BIN-04 | [r](lanes/r-runtime.md), [b1](lanes/b1-plugins.md), [b2](lanes/b2-core-rules.md), [e](lanes/e-tooling.md) |
| R2-3 (identity) | Both images carry the same RSDS GUID at the same RVA. So 1.3.1 and 1.4.0 run the same game build, and only the PE header and the loader changes differ | Info | high | new (runtime) | [r](lanes/r-runtime.md) |
| B1-05 | settings-host's only part is off ("host off: game image differs"). Its widget setters need the larger Widget table: 216 bytes on 1.4.0, 64 on 1.3.1 | Medium | high | confirmed at runtime | [b1](lanes/b1-plugins.md), [r](lanes/r-runtime.md) |
| R2-7 (quantity) | With core-ui `quantity` off, the inventory on 1.4.0 shows no stack quantity numbers | Medium | high | new (runtime) | [r](lanes/r-runtime.md) |
| C-04 | Six d2r-tools plugins hold fixed RVAs for image 0x6ab3782c. The game build is the same, so each site needs a byte check, not a rewrite | Medium | medium | corrected (P24) | [c](lanes/c-companions.md) |

## RC-02 Fail-open engine calls

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-01 | nativestats calls a fixed RVA with image base 0. Joining a Hell town game faults at 0x34b440 two seconds after the join key, with core-events on the stack, and no save is written. The bytes at 0x34b440 are equal in both images, so only the base is missing | Critical | high | confirmed at runtime (R2-JOIN-A) | [r](lanes/r-runtime.md), [b1](lanes/b1-plugins.md) |
| R2-JOIN-B | With `core-maps-off.txt` listing nativestats, nativearea and ormusring, the game is stable in town: panels, Save and Exit, and reload all work. This is the config-only stopgap | Info | high | new (runtime) | [r](lanes/r-runtime.md) |
| B1-01 (area) | nativearea has the same pattern. Its trigger is a treasure-class drop (a kill or a chest). It was not separated from the JOIN-A fault | Critical | high | stands (needs an owner run out of town) | [v1](lanes/v-review-1.md) |
| B1-02 | core-ui tabtips (`item_quantity.cpp:182-183`, `.rva`), split (`stack_split.cpp:226-242`) and affinity (`cells.cpp:120`, `stacking.cpp:11`) call fixed RVAs. They are on and stable in town; their triggers need clicks. core-rules `stash_stacks.cpp:173-175` has the same bug | High | high | stands | [b1](lanes/b1-plugins.md) |
| B1-03 | ormusring (`ormus_ring.cpp:42-55`) and the corruption roll (`corruption_roll.cpp:52-89`) use fixed RVAs. The anyamaps and nativeunique offsets are unverified; both parts stay on and are stable in town | High | high | stands | [b1](lanes/b1-plugins.md) |
| V1 gap (merc gear) | Merc gear installs on 1.4.0 at the 1.3.1 addresses (0x472c2d, 0x159f0d). Its TerminateProcess path is unchecked | Medium | medium | unresolved (needs a merc hire, H) | [v1](lanes/v-review-1.md), [r](lanes/r-runtime.md) |

## RC-03 Signatures and call sites

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| E-02, R | All four PD2R plugins resolve 361 of 367 addresses, none of them from the build cache. Not found: PoisonApply, PoisonApplyHook, SpawnCheatKey, PathSetTargetXY. DamageTypeStepSlot and RecordOffsets have no signature | High | high | confirmed at runtime (R2-1) | [r](lanes/r-runtime.md) |
| B2-03 | PathSetTargetXY is a call-site signature. The bytes at 0x342A50 are equal in both images, so the callee is intact and only the call-site pattern needs a change | High | high | corrected (R2-3 settles V1-X6) | [r](lanes/r-runtime.md), [b2](lanes/b2-core-rules.md) |
| B2-04 | mercai, core-events wanderer and core-ui descdam are off because RecordOffsets has no signature | Medium | high | confirmed at runtime | [r](lanes/r-runtime.md) |
| R 12 sites, R2-3 | 1.4.0 makes 63 detours against 226 on 1.3.1. None of the 63 is in or next to bytes that 1.4.0 changed, because the guards kept the plugins off all 12 risky sites. 165 sites are hooked only on 1.3.1 and never ran on 1.4.0. Four of the 12 are still unattributed | High | high | corrected (runtime) | [r](lanes/r-runtime.md), [rc](remediation-classes.md) |
| R2-3 (addresses) | Every "found X at" address printed on 1.4.0 equals its 1.3.1 value. The full list of 361 is not exposed without a diagnostic build | Medium | medium | unresolved | [r](lanes/r-runtime.md) |
| B1-10 | core-ui padbinds, hotkeys and monsters hook near code that may be loader-owned. All three are on; the automap lines are equal in town | Medium | medium | stands | [b1](lanes/b1-plugins.md) |
| E-10 | dump_image, unit_probe, image_bytes, make_signatures and the d2r-tools `--stamp` default assume that the exe stamp is the image stamp | Medium | medium | corrected (at risk) | [e](lanes/e-tooling.md) |

## RC-04 Padlock

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-07, D-05, CI-BIN-12 | core-ui lock FAILED: "PlrMsgDispatch: 0 matches". RVA 0x4F2FA0 holds only `CC` padding on 1.4.0, and the inventory padlock icon is closed | Medium | high | confirmed at runtime | [r](lanes/r-runtime.md), [b1](lanes/b1-plugins.md) |

## RC-05 Rathma poison

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| V1 (rathmalife) | rathmalife is off by the guard. PoisonApply and PoisonApplyHook are not found, and DamageTypeStepSlot has no signature | High | high | confirmed at runtime | [r](lanes/r-runtime.md), [v1](lanes/v-review-1.md) |

## RC-06 Boss aura

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B2-02 | "boss aura pick FAILED (umod 30 table entry is not a loader thunk)": the part fails closed. ABI 5 `decideAura` loads on 1.4.0 but is refused on 1.3.1, so under the single-loader policy the 1.4.0 build uses it directly | High | high | confirmed at runtime | [r](lanes/r-runtime.md), [b2](lanes/b2-core-rules.md) |

## RC-07 Item event dispatch

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B2-05 | Item event node hiding depends on D2RCore internals. It needs a build whose guard accepts the image | High (after RC-01) | medium | unresolved (DIAG) | [b2](lanes/b2-core-rules.md) |

## RC-08 Client commands

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| D-05 | Host command handling is reworked. The padlock is off at runtime and the gold pool is likely off. Map stacks (0x4f40c0) are at risk. The SDK wrappers cannot change bytes, so the pool would become refuse-only (UR-3 only if this fails) | Medium | medium | corrected; unresolved (DIAG) | [d](lanes/d-saves-mp.md) |

## RC-09 Pages behind the gate

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| D-02 | The altar part is off at runtime, so its page provider is missing (`ubers/parts.cpp:65-84`). An amulet left on the altar page is either removed or stops the load | High | medium | corrected; outcome unresolved (needs clicks, H) | [d](lanes/d-saves-mp.md) |
| D-03 | A v5 character with items on custom pages does not load while two page plugins are active | Medium | medium | stands | [d](lanes/d-saves-mp.md) |

## RC-10 Pools

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-06 | core-events grows 6 pools and 1.4.0 covers 2 of them. The pool part is off on 1.4.0, so double growth waits for the guard fix (#14) | Low | high | corrected | [b1](lanes/b1-plugins.md) |

## RC-11 Native options

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B3-02 | `item_percent_stat_fix` defaults to true and PD2R does not set it. ED on non-weapons with flat damage counts (4 jewel prefixes, Protector's Stone) | Medium | medium | corrected (per-item rule) | [b3](lanes/b3-data.md) |
| B3-03 | New defaults are on: relocated drops, merc gear on hire, shared gold pays shops | Low | high | stands | [b3](lanes/b3-data.md) |
| B2-06 | Native gold options overlap PD2R's gold rules | Low | medium | stands | [b2](lanes/b2-core-rules.md) |
| D-04 | Shared tabs are not clamped on load, but the personal stash is at risk of a 2.5M clamp while PD2R's cap is off. A per-tab key cannot express a pool | High | medium | corrected | [d](lanes/d-saves-mp.md) |
| B2-09 | Unlimited books and the almanac are partly superseded | Low | medium | stands | [b2](lanes/b2-core-rules.md) |
| C2-05, C2-06 | Native options replace part of Item Roll Ranges (upstream #6 for native-range bugs) and all of Merc Drop On Hire. Both companions refuse to load on 1.4.0 | Medium / Low | high | confirmed at runtime | [c2](lanes/c2-third-party-companions.md), [r](lanes/r-runtime.md) |

## RC-12 UI rework

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-09 | core-ui may draw in the wrong pass under the render pass rework (upstream #3) | Medium | medium | stands | [b1](lanes/b1-plugins.md) |
| B3-06 | New loader layouts replace the pause, vendor, character-create and monster HUD layouts. The pause menu is equal at runtime; the others need clicks | Low | medium | corrected (pause menu verified) | [b3](lanes/b3-data.md), [r](lanes/r-runtime.md) |

## RC-13 / RC-14 SDK pin, one release

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B1-08, C-07, E-08 | An ABI 5 build is refused by 1.3.1 ("supports up to ABI 4") and loads on 1.4.0. Keep the manifest at ABI 4 with newer headers (#17 asks for the SDK tag) | High (process) | high | confirmed at runtime (R2-6) | [r](lanes/r-runtime.md), [e](lanes/e-tooling.md) |
| Q5, V1 X4, V2 X7 | An ABI 4 plugin on 1.4.0 gets ChatCommand 22 (32 bytes), Combat 23 (72) and Stat 24 (48), plus grown Lifecycle (72), Network (128) and Widget (216) tables. On 1.3.1, ids 22-24 are unknown. A plugin must check the result and `serviceSize` | Medium | high | resolved (runtime) | [r](lanes/r-runtime.md) |
| A1 Q3 | ABI 4 listeners do not get TownChanged (static). Not probed at runtime | Low | medium | unresolved | [v1](lanes/v-review-1.md) |
| R2-6 (Widget) | 1.3.1 reports a 64-byte Widget table while the pinned struct is 208 bytes, so the size check is needed today | Medium | high | new (runtime) | [r](lanes/r-runtime.md) |
| C-06 | The d2r-tools pin 717f727 has no key listeners (9b06f39), so the bump is mandatory for C-03 | Low | high | corrected | [c](lanes/c-companions.md) |
| C-10, D-11 | Native widget, key, combat and character-created services exist (optional) | Info | high | stands | [c](lanes/c-companions.md) |
| V1 (StatService) | StatService does not replace core-ui's split write path | Info | high | stands | [v1](lanes/v-review-1.md) |
| C-05 | The combat and stat services sit near the dps-counter and better-auras hooks | Medium | low | stands | [c](lanes/c-companions.md) |
| B1-11, B1-12 | GetLevelIdFromUnit is present; the plugin docs describe 1.3.1 | Info / Low | high | stands | [b1](lanes/b1-plugins.md) |

## RC-20 Config sync

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B3-01 | In the slot the first 1.4.0 start rewrote the mod toml (2,912 to 4,450 bytes). `add_shared_tabs = 19` and `set_materials_limit = 255` stayed live, no repair line appeared, and plugin sessions left the file unchanged. The stripping seen on the main install did not occur | Medium | high | not reproduced (R2-4); main-install evidence stands | [r](lanes/r-runtime.md), [b3](lanes/b3-data.md) |
| R-CFG-1 | The loader config grew from 9,241 to 14,616 bytes and kept every value | Info | high | stands | [r](lanes/r-runtime.md) |
| D-08 | The two installs share one stash file with 19 and 77 tabs, so pages may be dropped | Medium | low | stands | [d](lanes/d-saves-mp.md) |
| Q7 | Config sync guarantees are undocumented upstream (documentation question, not posted) | Low | high | new | [upstream](upstream-requests.md) |

## RC-21 Release pins

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| B3-04, E-06 | release.toml lists only 1.3.1, so the launcher reports LoaderUnsupported for every 1.4.0 player. A player who rolls back meets v6 saves | High | high | stands | [e](lanes/e-tooling.md) |
| E-01 | stage.py expects the exe stamp; an empty key skips the check | Medium | high | downgraded | [e](lanes/e-tooling.md) |
| E-11 | The downloader warns on 1.4.0; PD2R does not ship it | Low | high | stands | [e](lanes/e-tooling.md) |
| E-09 | Only the stamp key in `d2r-93847-addresses.md:3` is false; the "same game build" claim holds (same RSDS) | Low | high | corrected | [e](lanes/e-tooling.md) |

## RC-22 Trust

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| R-BLOCK-1 | The trust dialog defaults to Cancel. For Slot5 the owner approved `trusted_mods = ["PD2Resurrected"]`, and plugins then load with no dialog | Critical (audit) | high | resolved (R2-1) | [r](lanes/r-runtime.md) |
| B3-05, C-09 | Players are prompted on the first start and after every DLL change, and files are locked while the game runs (#19 asks for installer pre-approval) | Low | high | stands | [b3](lanes/b3-data.md) |
| E-04 | An unattended start without `trusted_mods` stalls on the prompt. With the line, the trust step passes, but `start` still times out (RC-41) | High | high | corrected (runtime) | [e](lanes/e-tooling.md), [r](lanes/r-runtime.md) |

## RC-23 Companions

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| R2-1 (companions) | 14 of the 17 plugins load. Item Roll Ranges, Mercenary Drop On Hire and Stash Search refuse | High | high | new (runtime) | [r](lanes/r-runtime.md) |
| C2-01 | Cast Triggers loads and is inert ("no admitted canonical/Core contract"). The same failure exists on 3.4 under 1.3.1 (pre-existing) | High | high | confirmed at runtime | [c2](lanes/c2-third-party-companions.md) |
| C2-02 | Stash Search fails D2RCore verification | High | high | confirmed at runtime | [c2](lanes/c2-third-party-companions.md) |
| C2-03 | Left Click Auras fails its safety checks at 0x12BB40, 0x437460 and 0x433D20; only move-only clicks stay on. A yellow ground effect is missing in town, probably because of this (unproven). Resolved by #2714: the companion is replaced by the clean-room d2r-tools `left-click-auras`, which installs every part on 1.4.0 | High (parity) | high | confirmed at runtime; resolved | [c2](lanes/c2-third-party-companions.md), [r](lanes/r-runtime.md) |
| C2-04 | Controller QOL loads with refusals at 0x4ACE80 and 0x4BA0EF. IdentifyNative, client transfer, the custom-page shortcut and stash feedback are off | Medium | high | confirmed at runtime | [c2](lanes/c2-third-party-companions.md) |
| C2-07 | Buff HUD, Loot Filter, Bind And Summon, Ethereal Item Rules and Progressive Affixes load with no problem line. Their behaviour needs fights or drops | Medium | medium | corrected (load confirmed; behaviour untested) | [r](lanes/r-runtime.md) |
| C2-08 | No author claims 1.4.0 support; fixes wait on authors and on #16 / #12 | Medium (process) | high | stands | [c2](lanes/c2-third-party-companions.md) |
| C2-09 | Two stray loot-filter DLLs sit outside the manifest | Low | low | stands | [c2](lanes/c2-third-party-companions.md) |
| C2-11 | The Buff HUD Blood Golem opt-out is gone on 3.4 (pre-existing) | Info | high | confirmed at runtime | [r](lanes/r-runtime.md) |

## RC-24 Saves

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| D-01, R2-5 | One 1.4.0 save writes the character as v6 (`06 00 52 44`), and 1.3.1 no longer lists it. A shared stash saved by 1.4.0 makes 1.3.1 refuse every character of that save folder ("bad header", reason 13) until the v5 stash is restored and the game restarted. 1.3.1 leaves the v6 files unchanged | Critical (rollback) | high | confirmed at runtime, worse than stated | [r](lanes/r-runtime.md), [d](lanes/d-saves-mp.md) |
| R2-4 (stash) | The shared stash keeps its 26 pages on 1.4.0, and every page word changes from 5 to 6 | Info | high | resolved (runtime) | [r](lanes/r-runtime.md) |
| R2-5 (backup) | The first 1.4.0 save leaves the v5 character and stash in the loader backup folder (equal hashes). That is the way back; a restore run is still owed | Info | high | new (runtime) | [r](lanes/r-runtime.md) |
| D-01 (rotation) | Backups rotate over ten sessions, so the v5 copy can age out | Medium | medium | stands | [d](lanes/d-saves-mp.md) |
| D-09 | Save tools have no v6 gate | Medium | medium | stands | [d](lanes/d-saves-mp.md) |
| D-10 | A Recovery copy probably omits multispec's side file | Low | medium | stands | [d](lanes/d-saves-mp.md) |
| Q8 | The save downgrade path is undocumented upstream (documentation question, not posted) | Medium | high | new | [upstream](upstream-requests.md) |

## RC-25 Multiplayer

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| D-06, C2-10 | 1.3.1 and 1.4.0 cannot play together over TCP/IP. Three companions refuse on 1.4.0 and load on 1.3.1, so the Shared set differs | Low now, High at MP | high | corrected (runtime refusals); TCP/IP blocked (R2-8) | [d](lanes/d-saves-mp.md), [r](lanes/r-runtime.md) |
| D-07 | The 4096 payload is fine; Cartographer caps itself at 224 | Low | medium | stands | [d](lanes/d-saves-mp.md) |

## RC-30 / RC-31 / RC-32 d2r-tools

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| R-TOOLS-1 | Cartographer's LutUpload bytes changed, so map Hue and Saturation are off (WIP build) | Medium | high | stands (runtime R1) | [r](lanes/r-runtime.md) |
| R2-1 (counters) | dps-counter and potion-counter load on image 0x69a774a9 and turn on at the 1.3.1 RVAs. Counting itself was not observed | Low | medium | new (runtime) | [r](lanes/r-runtime.md) |
| C-01 | better-auras has an unguarded 0x3e2b64c, and 0x437460 is refused. It likely fails open (unreleased, deferred) | Medium | medium | downgraded | [c](lanes/c-companions.md) |
| C-02 | The better-xp-bar guard includes the thunk displacement | Medium | medium | stands | [c](lanes/c-companions.md) |
| C-03 | better-automap compares the Tab slot. The fix is the CI-SDK-02 listeners after a pin bump (unreleased, deferred) | Medium | medium | corrected | [c](lanes/c-companions.md) |
| C-08 | suite.json says 1.3.1 | Low | high | stands | [c](lanes/c-companions.md) |
| B2-08 and V1 | RedirectCall is not hit by CI-SDK-01. The exposure is ThunkSlotRva/SwapThunkSlot, whose parts are off on 1.4.0 (#16) | Medium | medium | overturned (B2-08) | [v1](lanes/v-review-1.md) |

## RC-40 / RC-41 Harness and tooling

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| R-HARNESS-1, R-SMOKE-T2 | The harness patches D2RCore's IAT, so the watcher stops the game. It stays out of Slot5, which leaves no clicks, console or cheats (#20) | Critical (audit) | high | confirmed at runtime | [r](lanes/r-runtime.md) |
| R-HARNESS-2, E-05 | `start` waits for "D2R startup complete." and times out although the game is up (#20) | Medium | high | confirmed at runtime | [r](lanes/r-runtime.md) |
| R-PROC-1 | stop reports success while the processes survive (seen once, during the dialog) | Medium | medium | stands | [r](lanes/r-runtime.md) |
| E-03 | Slot sync would put 1.4.0 into the control slots (4 of 5 configs) | High | high | corrected | [e](lanes/e-tooling.md) |
| E-07 | A monitor session file of about 600 bytes is present while a 1.4.0 game runs. The T1 file was left by the cancel | Medium | high | confirmed at runtime | [r](lanes/r-runtime.md) |
| E-12 | Installs into a running game fail; install.ps1 is unverified | Low | medium | stands | [e](lanes/e-tooling.md) |
| R-PATH-1 | The game folder resolves through the junction | Low | medium | stands | [r](lanes/r-runtime.md) |
| R-BLOCK-2 | Stash tab count, cube, custom pages, tooltips, settings rows, status commands, fights and TCP/IP are untested until the harness works | Critical (audit) | high | stands | [r](lanes/r-runtime.md) |

## No single RC

| ID | Statement | Severity | Conf. | Status | Link |
|---|---|---|---|---|---|
| R2-EXIT-1 | Closing a 1.4.0 game with plugins ends with 0xC0000409 two seconds after "D2R main loop ended." and leaves a monitor report. The saves are complete. Closing is clean without plugins. Correction (#2669): 1.3.1 with Bind And Summon exits the same way. Phase R3: the four PD2R plugins alone close cleanly; the fault sits in the companions (Bind And Summon, Buff HUD or Pyre Loot Filter, or a pair) | Medium | high | new (runtime) | [r](lanes/r-runtime.md) |
| B2-07, CI-BIN-13 | The main install's first start with plugins ended in AppHangB1 with no FAULT line. It did not reproduce in the slot with the same plugins and loader. The main-install cause (environment, winhttp shim) is open | Critical if linked | low | not reproduced (slot); unresolved (main install) | [r](lanes/r-runtime.md), [a2](lanes/a2-binary.md) |
| B3-07 | Tables and strings load on 1.4.0: with plugins, 188 tables (22 game, 166 mod; control 189/167). The missing table is the automap custom table of an off part | Info | high | resolved (runtime) | [r](lanes/r-runtime.md) |
| R2-1 (part count) | The core-events off line says "30 parts" but lists 29 names (34 parts minus 5 on) | Info | high | unresolved (log wording) | [r](lanes/r-runtime.md) |
| PREP-1 | The "Preparing new model files" step prepares every mod model without a saved record in `<game>/d2rloader/data/model_lod_records.json` (only the game-root file counts, read in Phase 11) and keeps their textures in Fog's Streamer. Past about 3 GiB it hangs on the assert "Failed to find file to remove from Streamer!"; the 2.5D maps' models are far more. A junction install is not walked, so it does not hang. Stopgap: tools/model_lod_records.py (run by pd2_25d_install.py) ships the loader's own records in the mod's data/hd, and core-rules' `lodrecords` part adds missing records and replaces stale ones in the game's file at plugin load (#2736). It comes out once the loader fixes the cap (upstream request pending) | High | high | resolved (stopgap) | [#2732](https://github.com/synpoox/pd2-resurrected/issues/2732) |
| Start count | A2 counts 2 target starts on the main install; V1 counts at least 3 | Info | medium | unresolved | [v1](lanes/v-review-1.md) |

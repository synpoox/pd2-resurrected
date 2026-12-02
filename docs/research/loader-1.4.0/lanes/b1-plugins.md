# Lane B1: PD2R native plugins (except core-rules)

Status: complete (static audit + out-of-tree compile). Request loader140-B1. Audit only: no tracked file but this one
was changed, nothing launched. "Target" = the 1.4.0-beta install, "baseline" = the 1.3.1-beta install, "control slot" =
a game slot running 1.3.1-beta on D2R 3.4. F = fact (file:line, command output, log line), H = hypothesis.

Scope: `plugin/core-events`, `plugin/core-ui`, `plugin/settings-host`, `plugin/placements`, `plugin/common`,
`plugin/tests`, the build system, `companions/`. core-rules results are in "For B2" at the end.

Mapping sources: `change-index.md` (A1, re-read at finalize). `lanes/a2-binary.md` was still a skeleton at finalize,
so every "does 1.4.0 own this region" answer below is open and listed under Open questions.

## Key mechanism (read first)

F, from the toolkit pin (`shared/plugin-common/src/`):

- `build_guard::Matches` compares the image stamp with 0x6ab3782c (build 93847 code).
- `d2r::Bind()` (`signatures.h`) resolves every `d2r::sig::` entry on any image: from the cache on 0x6ab3782c, else by scan. It sets `d2r::imageBase` only on the known image.
- `parts::InstallAll` installs a part flagged `engine=true` with no `uses` only on the known image. A part with `uses` installs wherever its listed entries resolved. A part flagged `engine=false` always installs.
- `RecordOffsets` is a cache-only entry (`signatures.h:24`). It resolves only on 0x6ab3782c, so a part that lists it stays off elsewhere.
- `d2r::Engine<Fn>(uint64_t offset)` returns `imageBase + offset`. `d2r::Engine<Fn>(const sigscan::Entry&)` returns `entry.address`.

F, from the target logs (`mods/<mod>/d2rloader/logs`, 2026-12-02):

- The target runs image 0x69a774a9 ("MISMATCH"), with "engine addresses: 361/367". The 6 misses are DamageTypeStepSlot (no signature), PoisonApply, PoisonApplyHook, SpawnCheatKey, PathSetTargetXY and RecordOffsets (no signature).
- The control slot reads "image 0x6ab3782c (expects 0x6ab3782c, match)" and "367/367 (367 from the build cache)".
- Lane D (`d-saves-mp.md:80`) reports the D2R.exe is byte-identical on the target and a control slot. So the image the plugins see is the loader's (CI-LOG-13, "D2R 3.4 support"), not a different D2R.exe.

The consequence:

- A part is a crash risk when it:
  1. installs on the new image (`engine=false`, or has `uses`), and
  2. calls a function through `Engine(uint64)` with a `d2r::rva::` constant (or `.rva`).
- Such a part calls `0 + rva`, a low absolute address, which is an access violation.
- Reading `d2r::rva::` struct offsets without listing RecordOffsets is a wrong-data risk.

## 1. Inventory

| DLL (installed name) | PluginInfo id / name | Flags | ABI (RCDATA 1001) | Version | Parts | Depends on |
|---|---|---|---|---|---|---|
| core-events.dll | `core-maps` (legacy id, kept for saves) / PD2 Resurrected Core Events | Shared, NativeHooks | 4 (installed), `D2RL_PLUGIN_ABI_VERSION` | 0.3.1 | 34 (table below) | plugin-common, placements (compiled in); optional Cartographer contract `common/event_link.h` via PluginCommunicationService (observe-only today) |
| core-ui.dll | `core-ui` / PD2 Resurrected Core UI | Client, NativeHooks | 4 | 0.3.1 | 15 (`core-ui/plugin.cpp:64-80`) | plugin-common; xinput; D2RCore export `GetLevelIdFromUnit` (automap) |
| aa-settings-host.dll | `aa-settings-host` | Client | 4 | 0.3.1 | 1: `host`, engine=true, no `uses` | publishes the PluginCommunication service "settings" and event "ready" for companions |
| (core-rules.dll) | see B2 | Shared, NativeHooks | 4 | 0.3.1 | n/a | compiles in `placements/*.cpp` and `core-events/arena_spots.cpp` |

Other components:

- `plugin/common`: header-only shared code (`placements.h`, `stash_home.h`, `event_link.h`, `property_ids.h`, and others).
- `plugin/placements`: pure data registries (Binding and Place), with no engine calls. Compiled into core-rules and core-events.
- `plugin/tests`: 34 host-side check executables (CTest when `MODKIT_BUILD_TESTS=ON`). No engine access.

Build system:

- `plugin/CMakeLists.txt` builds the 4 DLLs through `modkit_add_plugin`.
- The toolkit is found via `D2R_TOOLKIT` or a walk up the tree. `find_package(D2rToolkit)` checks the pin in `toolkit.version` (1c5ae85f…).
- plugin-common is added with `add_subdirectory`. It takes the PluginSDK from the cache variable `PLUGIN_COMMON_SDK_DIR`, default `<toolkit>/third_party/PluginSDK` (a submodule pinned to 03a5af9, ABI 4).
- `plugin/build.ps1` calls the toolkit's `plugin-template/build.ps1` (Strict pin).
- The header comment in `plugin/CMakeLists.txt` names 93847 + loader 1.3.1 as the target (B1-12).

`companions/`:

- `manifest.json` pins 13 third-party plugins by sha256. Five are "1.3.1+rev" builds: the loot filter, stash search, item roll ranges, controller QoL and buff HUD.
- `config/` holds their tomls and loot filter json files.
- Lane C owns their compatibility.
- B1-relevant fact (target `d2rloader.log`): three companions report "could not load" on 1.4.0: item roll ranges (D2RCore PE fingerprint), merc drop on hire (hooks not committed) and stash search (signature/D2RCore verification). The settings-host consumers are therefore partly gone too.

## 2. Engine touchpoints per plugin

### 2.1 core-events (most depth)

"Events" in core-events means PD2's map events and boss encounters. It is not a software event bus. There is no event
bus to core-rules. The only inter-plugin contract is the optional `event_link.h` (Cartographer), which publishes nothing
today.

Load order (`core-events/plugin.cpp`):

1. plog Init
2. crash_guard
3. off_switch (`core-maps-off.txt`)
4. `propids::Init`
5. `g_imageKnown = d2r::Bind()`
6. parts in ascending `order` (`part_registry.h`, `PartReg(order, word, install, uses)`, 64 slots)
7. console command (status, life, kill, corrupt/desecrate, event)

The event catalogue below shows, for each part, its trigger (the hook or listener), when it runs, its state on the
target (F, from `core-maps.log`), and the native SDK equivalent at head 27491ca.

| Order | Part | Produced by (hook / listener) | When it runs | Target state | SDK equivalent (head) |
|---|---|---|---|---|---|
| 5 | nativemaps | engine data (map tiers) | load | off (image) | none |
| 6 | nativeopen | MutationService patch + ItemSpellUse/Check hooks | item use | off | none (item spell table) |
| 7 | nativestats | inline hook PlayerTick | every player tick, server | **ON** (uses PlayerTick, GameCounter) | LevelChanged/TownChanged + `registerStatRule` (CI-SDK-21/24), not equivalent (per-tick, client/server split) |
| 8 | nativearea | hooks AreaMonsterLevel, DropItemAt | level build, every drop | **ON** (8 `uses`) | none for area level; drop: none |
| 9 | nativeunique | DataTablesLoaded listener | table load | **ON** (long `uses`) | already SDK (listener) |
| 10 | cube | hook CubeRecipeSearch | cube transmute | off | none |
| 20 | open | map open | map item use | off | none |
| 40 | mapevents | hooks RoomPopulate, UseItem; operate slot 35 `PatchWriteU64`; LocalPlayerReady | room build, item use | off | partial: LocalPlayerReady already SDK |
| 50 | pool | `tlsf_add_pool` on six engine pools | load | off | **superseded** by loader `entity_pool_mb` / renderer pool (CI-LOG-14) |
| 55 | placements | registry count | load | off | n/a (data) |
| 57 | arena | arena spots | room build | off | none |
| 60 | keys | SDK MonsterDeath listener | monster death | off | already SDK |
| 61 | maxlevel | gameplay events | level up | off | already SDK |
| 70 | trist | MutationService patch | load | off | none |
| 80 | lucion | MonsterDeath | death | off | already SDK |
| 81 | altar | `registerPlayerPage`, `registerPanel`, UI msg, frame callback, many sigs | UI | off | Panel/Widget/custom page (CI-LOG-08, CI-SDK-15) |
| 90 | primes | AI table slots (ai_registry) | monster think | off | prime-evil mark + `decideAura` (encounters.h, ABI 5), partial |
| 100 | temple | operate table patch | object operate | off | none |
| 110 | events | event scheduler | game tick | off | none |
| 120/130/150/160/270 | lucionai, rathmaai (`imageBase + AiSummoner`), dcloneai, guardianai, megademonai | AiTable slot writes | monster think | off | none |
| 140 | rathmalife | DamageTypeStepSlot patch, PoisonApplyHook | damage / poison | off (both sigs missing on target) | combat TimedState + per-type Damage listeners (CI-SDK-22/23), near-equivalent |
| 156/157 | uberkey, dclonefort | item spell table `PatchWriteU64`, RoomReleasable hook (uber_entry) | portal / room free | off | none |
| 170 | wanderer | lists RecordOffsets | room build | off (RecordOffsets) | none |
| 180/190/195 | treasurefallen, invaders, invaderart | MonsterDeath, spawn, art paths | event | off | death: SDK; art: none |
| 240 | anyamaps | AnyaGiftExecute hook (uses FindUnit, ItemRecord) | Anya reward | **ON** (0x546cc0) | none |
| 260 | gheedstore | vendor | store open | off | none |
| 280 | ormusring | hook at 0x5e9ba0 (uses FindUnit, ItemPage, UnitPackedXY) | Ormus reward | **ON** | none |
| (wired) | horazon (MonsterDeath), map_open (operate slot 60, PresetSpawn, SpawnCore), lucion_chests / native_zhar (operate table `PatchWriteU64`, `native_zhar.cpp:425`) | | | off | none |

Ordering: parts install in `order`, and their listeners run in SDK registration order. No part depends at runtime on
another part's state except through shared counters (`CountersReg`).

Consumers:

- The player (map events, ubers, drops, rewards).
- core-rules has no consumers.
- The Cartographer contract has none.

### 2.2 core-ui

Each part is listed with its engine flag and its state on the target (F, from `core-ui.log`).

| Part | Engine flag | Touchpoints | Target state |
|---|---|---|---|
| pictures | engine=true | HD item art hooks | off |
| split | engine=false | SDK input plus fixed `rva::UnitStatEntries` and `SetUnitStat` (`stack_split.cpp:226-242`) | ON |
| padbinds | engine=false | StackTabActivate 0x2cf760, StackTabRightClick 0x2ce2c0 | ON |
| hotkeys | engine=false | InputMessage 0x2a98b0, InventoryRightClick 0x2c3310; offsets UnitIdField, UnitMode, UnitData | ON |
| quantity | engine=true | none listed | off |
| tabtips | engine=false | GetMaxStack 0x3719e0, AdvancedStashSlotDraw 0x2ce4d0; `Engine(sig::UnitStat.rva)` and `Engine(sig::SetUnitStat.rva)` (`item_quantity.cpp:182-183`) | ON |
| palette | engine=true | none listed | off |
| lock | engine=false | PlrMsgDispatch (signature) | FAILED: 0 matches. Lane D: 1.4.0 changes the dispatch bytes in memory |
| affinity | engine=false | NetworkService channel (lane D, N2); fixed `rva::UnitStat` in `stash_affinity_parts/cells.cpp:120`, `stacking.cpp:11` | ON |
| tabs | engine=false | second tab row, frame/overlay draw | ON |
| monsters | engine=false | zone info builder 0x14751e0, TextBoxSetText 0x86dd50, MonsterRegionSpawned 0x509520; entry bytes copied from live code | ON |
| corrupt | engine=true | none listed | off |
| menunames | engine=true | none listed | off |
| descdam | engine=true | uses RecordOffsets | off |
| automap | engine=true | D2RCore export `GetLevelIdFromUnit` via GetProcAddress | off. F: the export is present in the target D2RCore.dll (709 exports) |

### 2.3 settings-host

One part, `host`, flagged engine=true with no `uses`. On the target it is "host off: game image differs" (F).

Touchpoints:

- Services: Widget, SharedEvent, Overlay (AfterGameUi frame), PanelService, PluginCommunication (publishes "settings" and "ready").
- Native dropdown signatures: PanelFetch, WidgetFind, DropdownSelect (the pattern embeds offset 0x3794) and DropdownStates.
- Loot filter yield: LootFilterConfig, LootFilterClear, `ActiveNameSize` 0x28.

### 2.4 placements, common, tests

No engine touchpoints in placements or tests. Two touchpoints in common:

- `property_ids.h:81` reads a file (`_wfopen`, a C4996 warning).
- `event_link.h` is an SDK service contract.

## 3. Hook/patch vs loader 1.4.0

For every row, "forbids/replaces" is pending A2. A2 has no data yet, so no region is proven loader-owned (Open question
OQ-1). The A1 rows that apply are noted.

| Hook / patch | Plugin | 1.4.0 replaces/forbids? | Replacing SDK API | Mandatory? | Semantically equivalent? |
|---|---|---|---|---|---|
| PlayerTick inline hook (nativestats) | core-events | unknown (A2). H: not owned | TownChanged (CI-SDK-21) + StatRule (CI-SDK-24) | Fix mandatory (fixed-RVA calls inside, B1-01). Migration optional | No: per-tick, both sides vs event-driven |
| AreaMonsterLevel, DropItemAt hooks (nativearea) | core-events | unknown | none | Fix mandatory (B1-01) | n/a |
| AnyaGiftExecute, Ormus reward hooks | core-events | unknown | none | Fix mandatory (B1-03) | n/a |
| Operate table slots 35/60/Zhar, item spell tables (`PatchWriteU64`) | core-events | unknown. CI-LOG-01 (direct D2RCore changes blocked) does not cover D2R tables | none | Only once a 0x69a774a9 cache exists | n/a |
| AiTable slot writes | core-events | unknown | partial: encounters `decideAura` (ABI 5) | Optional | Partial |
| DamageTypeStepSlot, PoisonApplyHook (rathmalife) | core-events | signatures missing on target (F) | combat TimedState / Damage listeners (CI-SDK-22/23) | Mandatory to regain the feature (no sig on new image) | Near (H) |
| `tlsf_add_pool` on engine pools (pool) | core-events | **superseded** by CI-LOG-14 | loader `entity_pool_mb` (to 2040 MiB), renderer pool 48 MiB | Mandatory to drop or keep off (double pool growth H) | Yes, for capacity |
| CubeRecipeSearch | core-events | unknown | none | n/a | n/a |
| Player page / panel (altar) | core-events | CI-LOG-08 (custom inventory pages 247), CI-SDK-15 | registerPlayerPage (existing) | Re-test (lane D, D-02) | Expected yes |
| PlrMsgDispatch (lock) | core-ui | bytes changed in memory by 1.4.0 (lane D F). CI-LOG-03, CI-SDK-11/12 | server command observers/wrappers (CI-SDK-11/12) | Mandatory to regain the feature | Likely yes (H) |
| StackTab / InputMessage / InventoryRightClick / AdvancedStashSlotDraw / zone info hooks | core-ui | installed on target (F). A2 Q2 open | partial: input/key bindings (CI-LOG-11) | Optional | Partial |
| UnitStat/SetUnitStat calls (tabtips, split, affinity) | core-ui | n/a (function calls, not hooks) | StatService `readUnitStat` / `setUnitStat` (CI-SDK-24, ABI 5) | Fix mandatory (B1-02) | Yes (H) |
| Frame / overlay drawing (settings-host, tabs, altar, lock) | all | CI-LOG-10: drawings in a separate render pass | Overlay service (existing) | Re-test | Order may differ |
| Native dropdown calls (settings-host) | settings-host | unknown | widget setters `setDropdownSelection`, `getDropdownSelection`, `setText`, `getToggleState`, `setSliderValue` (CI-SDK-02, already in the pinned SDK) | Optional (removes 4 sigs and offset 0x3794) | Yes |
| `GetLevelIdFromUnit` export (automap) | core-ui | export present (F) | none needed | No | n/a |

## 4. Compile check

Setup (F):

- Out of tree. The toolkit worktree's PluginSDK submodule is not initialized, so each SDK revision was extracted with `git archive` from an upstream PluginSDK clone into a scratch dir. It was passed with `-DPLUGIN_COMMON_SDK_DIR`.
- No tracked file was changed. The generator was VS 16 2019 x64.

Commands, run once per revision (`<rev>` = 03a5af9 pin, 27491ca upstream head):

```
$env:D2R_TOOLKIT=<toolkit worktree>; $env:D2R_TOOLKIT_STRICT=1
cmake -S plugin -B <scratch>/build-<rev> -A x64 -DMODKIT_PLUGIN_NAME=core-rules -DMODKIT_MOD_NAME= -DMODKIT_SOUND_ROWS= -DMODKIT_TOOLKIT_DIR=<toolkit worktree> -DMODKIT_BUILD_TESTS=ON -DPLUGIN_COMMON_SDK_DIR=<scratch>/sdk-<rev>
cmake --build <scratch>/build-<rev> --config Release -- /m
ctest --test-dir <scratch>/build-<rev> -C Release
```

| | 03a5af9 (pin) | 27491ca (head) |
|---|---|---|
| configure | exit 0 | exit 0 |
| build | exit 0, 4 DLLs | exit 0, 4 DLLs |
| ctest | 34/34 passed | 34/34 passed |
| unique warnings | 10 | the same 10 (no new warnings) |
| RCDATA 1001 (declared ABI) | 04000000 | **05000000** |
| DLL sizes (settings-host / core-events / core-rules / core-ui) | 259584 / 505856 / 684544 / 473088 | identical |

The CMakeCache confirms each build used its own SDK dir.

Warnings (both revisions):

- C4996 `_wfopen`: `common/property_ids.h:81`, `core-ui/hotkeys.cpp:100,102`.
- C4100/C4189: `core-rules/skill/fend_splash.cpp:110-111`, `core-rules/.../temp_buff.cpp:113-114`.
- C4127: `tests/stash_toml_check.cpp:45-46`.
- MSB8029: intermediate directory under temp.

The installed target DLLs declare ABI 4 (F), and `d2rloader.log` on the target accepts all 4 PD2R DLLs.

A clean compile proves only source compatibility with the head headers. It says nothing about runtime: the defects in
section 6 compile cleanly on both revisions.

## 5. Compatibility table

| Component | Classification | Evidence | Confidence |
|---|---|---|---|
| core-events load / ABI 4 | no static incompatibility found (untested) | target log: loaded, ABI 4 accepted; A1 section 3 | high |
| core-events nativestats | **at risk (crash expected)** | ON on target (F) + fixed-RVA calls `native_stats.cpp:79-82,182,234` (F) + `imageBase=0` on unknown image (F, toolkit) | high static; runtime untested |
| core-events nativearea | **at risk (crash expected)** | ON (F) + `native_area.cpp:57,179` fixed RVAs | high static |
| core-events ormusring | **at risk (crash expected)** | ON (F) + `CorruptItem` (`corruption_roll.cpp:45`), `rva::SendItem` | high static |
| core-events anyamaps, nativeunique | at risk (wrong data) | ON (F) + unverified offsets (ItType 0x12e, ItCode 0x80, GameDifficulty 0x104, GameCounters 0x1aac8) without RecordOffsets | medium |
| core-events other 29 parts | **partially functional (feature lost)** | off on target (F) | high |
| core-events pool | superseded | CI-LOG-14 | high |
| core-ui tabtips | **at risk (crash expected)** | ON (F) + `item_quantity.cpp:182-183` `.rva` into `Engine(uint64)` | high static |
| core-ui split, affinity | **at risk (crash on use)** | ON (F) + `stack_split.cpp:226-242`, `cells.cpp:120`, `stacking.cpp:11` | high static |
| core-ui padbinds, hotkeys, tabs, monsters | at risk | ON with signatures (F); hotkeys reads unverified offsets; monsters copies live entry bytes; A2 Q2 and CI-LOG-10/11 open | medium |
| core-ui lock | confirmed broken (feature off, no crash) | "lock FAILED … 0 matches" (F) | high |
| core-ui pictures, quantity, palette, corrupt, menunames, descdam, automap | partially functional (feature lost) | off on target (F) | high |
| settings-host | **confirmed broken (feature off)** | "host off: game image differs" (F) | high |
| placements, common, tests | no static incompatibility found (untested) | data / host-only; 34/34 tests pass on both SDKs | high |
| build system | no static incompatibility found; at risk on ABI 5 rebuild | compile results; ABI 05000000 on head build (F) | high |
| companions manifest | untested-blocked (lane C) | 3 companions fail to load on target (F) | high |
| Startup on target | untested-blocked | target process exits (0xCFFFFFFF) in Phase 11 GameGraphics; no FAULT line in our logs (F). H: not our code | low |

## 6. Findings

**B1-01: Critical. Static high, runtime untested.**

- Files: `core-events/maps/native_stats.cpp` (`LevelOf` 79-82, `Remove`, PlayerTick hook 182, `RouteMapStats` 234) and `core-events/maps/native_area.cpp` (`LevelOf` 57, `DropItemAtHook` 179, `rva::ItemIsEthereal`, `SetItemSockets`).
- Root cause (CI-LOG-13): the parts install on 0x69a774a9 because their `uses` resolve. They then call `d2r::rva::` functions through `Engine(uint64)`, which is `imageBase(0) + rva`.
- Player impact: an access violation on the first player tick after joining a game, and on the first item drop.
- Required fix: call the `d2r::sig::` entries (`Engine(entry)`) and list them in `uses`, or add RecordOffsets to the `uses` of both parts.
- Suggested toolkit fix (lane E): make `Engine(uint64)` assert or refuse on `imageBase==0`, plus a lint for `rva::` in parts that have `uses` or are `engine=false`.

**B1-02: High. Static high.**

- Files:
  - `core-ui/item_quantity.cpp:182-183` (tabtips, ON). It passes `sig::UnitStat.rva` and `sig::SetUnitStat.rva` to the uint64 overload.
  - `core-ui/stack_split.cpp:226-242`, `core-ui/stash_affinity_parts/cells.cpp:120` and `stacking.cpp:11` (engine=false, ON). These call fixed `rva::UnitStat`, `UnitStatEntries` and `SetUnitStat`.
- Root cause: CI-LOG-13, the same mechanism as B1-01.
- Player impact: a crash when drawing advanced stash slots with stacks, when splitting a map stack, or when quick-moving maps or materials.
- Required fix: use `.address` or `Engine(sig::X)`.
- Optional modernization: StatService `readUnitStat` / `setUnitStat` (CI-SDK-24), which needs an ABI 5 build (see B1-08).

**B1-03: High. Static high.**

- Files:
  - `core-events/maps/ormus_ring.cpp`, which calls `CorruptItem` (`corruption_roll.cpp:45`, using `rva::UnitStat`, `CubeRecipe`, `CubeRecipeCount` and `ApplyCubeMod`), `rva::SendItem` and `ItemStorePage`.
  - `anya_maps.cpp` and `native_unique.cpp`, which read unverified offsets.
- Root cause: CI-LOG-13.
- Player impact: the Ormus reward crashes. The Anya reward and unique tables may read wrong fields.
- Required fix: the same as B1-01 (signature entries or RecordOffsets gating).

**B1-04: High. Confirmed from the target logs.**

- Most parts are off on 1.4.0 because the image guard mismatches: 29 of 34 in core-events, and 7 of 15 in core-ui.
- Root cause: CI-LOG-13, plus no cache for 0x69a774a9 and an unchecked RecordOffsets.
- Player impact:
  - core-events loses map events, ubers, cube changes, AI, temple/Zhar/Lucion and altar.
  - core-ui loses HD pictures, quantity, palette, corruption marks and descdam.
- Required fix:
  1. Generate a signature cache for 0x69a774a9 (toolkit `make_signatures.py`, lane E).
  2. Re-verify the offsets and add a RecordOffsets row for it.
  3. Find signatures for the 6 missing entries.
  4. Move `engine=true` parts to `uses` lists.

**B1-05: Medium. Confirmed.**

- File: `settings-host/plugin.cpp`. Its single part is `engine=true` with no `uses`, so the host is off.
- Player impact: no companion Options rows, and no loot filter panel yield.
- Required fix: gate the part on its own signatures (`uses`).
- Optional modernization: replace the native dropdown calls with the CI-SDK-02 widget setters already in the pinned SDK. This removes 4 signatures and the 0x3794 offset.

**B1-06: Low. High confidence.**

- The core-events `pool` part (`tlsf_add_pool` on six engine pools) is superseded by CI-LOG-14.
- Required fix (when it becomes active again): retire the part, or keep it off on 1.4.0, so the pools are not grown twice (H).

**B1-07: Medium. Confirmed.**

- core-ui `lock` reads "PlrMsgDispatch: 0 matches" (F), so Lock Inventory is lost. This degrades gracefully, with no crash.
- Root cause: 1.4.0 changes the dispatch bytes in memory (lane D, D-05; CI-LOG-03).
- Required fix: move to the server command observers (CI-SDK-11/12, ABI 5).

**B1-08: High (process). High confidence.**

- A head SDK rebuild declares ABI 5 (F, RCDATA 05000000). Per A1, 1.3.1 accepts ABI 2..4, so ABI 5 DLLs would be rejected by the baseline and the control slots.
- Required fix: stay on the ABI 4 pin for any build that must run on both loaders, or ship separate builds per loader. Any CI-SDK-11..24 migration forces the ABI 5 path.

**B1-09: Medium. Medium confidence.**

- Frame and overlay callbacks (settings-host, tabs, altar, lock) are at risk from CI-LOG-10 (plugin drawings in a separate render pass): the draw order or z-order versus the game UI may change.
- Required fix: none known. Runtime check.

**B1-10: Medium. Medium confidence.**

- core-ui padbinds, hotkeys and monsters hooks install on the new image (F).
- `monsters_remaining` copies its expected entry bytes from live code, which defeats the SDK entry check.
- If 1.4.0 owns or patches any of these regions (A2 Q2), the hook may chain wrongly.
- Optional: compare against fixed expected bytes, or use the CI-LOG-11 key bindings for hotkeys.

**B1-11: Info.**

- core-ui automap and core-rules uber_cloak use the D2RCore export `GetLevelIdFromUnit`. It is present in the target D2RCore.dll (F), so there is no static incompatibility.

**B1-12: Low.**

- `plugin/CMakeLists.txt` comments and the toolkit `CLAUDE.md` still name 93847 + 1.3.1 as the only target, and the toolkit `Caches[]` lists only 0x6ab3782c (`signatures.h:46-48`).
- Required fix: documentation and pin update once B1-04 lands.

**Note (not a finding): target startup exit.**

- The target process exits with 0xCFFFFFFF during Phase 11 GameGraphics. There is no FAULT line in any PD2R log, and three companions failed to load before it.
- H: not caused by B1 code. Lane R should bisect it (request R-5).

### For lane D (saves / network pointers)

- altar `registerPlayerPage` (custom page; CI-LOG-08, CI-SDK-15).
- core-ui stash_affinity NetworkService channel (`stash_affinity_parts/shared.h:77-78`).
- core-rules socket_rules channel.
- The Shared flag on core-events and core-rules.
- The legacy id `core-maps` recorded in saves.
- Lane D already covers these in `d-saves-mp.md` (N2, N4, N5, N9, S4).

### For B2 (core-rules)

- Compile: core-rules builds on both SDKs, with the same warnings (`fend_splash.cpp:110-111`, `temp_buff.cpp:113-114`) and an identical size of 684544.
- The same `.rva` bug: `core-rules/stash_stacks.cpp:173-175` passes `sig::…​.rva` to `Engine(uint64)`. That part is off on the target today (F, log), but it crashes once enabled on an unknown image.
- Target log: image mismatch. Merc gear installs by signature (MercEquipServer 0x472c2d, MercEquipClient 0x159f0d) and the relay reserve is on. Skills, arena, items, mercs, cube, stacks and prices are off.

## Runtime requests for lane R (ordered by value)

1. **R-1 (B1-01).** On 1.4.0, with PD2R enabled, join a game in town.
   - Expect a crash, or a crash_guard FAULT line in `core-maps.log`, on the first player tick (UnitRoom 0x34b440).
   - Control: put `nativestats nativearea ormusring` in `core-maps-off.txt` and confirm the game is stable.
2. **R-2 (B1-01).** In town, drop an item from the inventory to trigger DropItemAt. Expect a crash if R-1 survived.
3. **R-3 (B1-02).** Open the shared stash material/advanced tab holding stacks (tabtips). Then Ctrl+click a stack (split). Then quick-move a map (affinity).
4. **R-4 (B1-05, B1-09).** Open Options. Confirm the companion settings rows are missing. Check the stash second tab row and the overlay draw order.
5. **R-5 (startup).** Reproduce the target startup exit (0xCFFFFFFF, GameGraphics) with all PD2R plugins disabled, then with companions disabled, to bisect.
6. **R-6 (B1-08).** Check whether loader 1.3.1 rejects an ABI 5 build of core-ui (load line in `d2rloader.log`).

Requests R-1 to R-3 can only run once R-5 gets the target past startup.

## Open questions

- **OQ-1 (A2 Q2, A1 Q2).** Does 1.4.0 own or patch any D2R region that PD2R hooks: PlayerTick, DropItemAt, AreaMonsterLevel, StackTab*, InputMessage, AdvancedStashSlotDraw, the zone info builder, or the operate/item spell tables? A2 is still a skeleton.
- **OQ-2.** Which image is 0x69a774a9 (D2R 3.4 code reshaped by the loader), and can a signature cache plus offset verification be generated for it from a dump (lane E)?
- **OQ-3 (A1 Q3).** Do ABI 4 listeners receive the new lifecycle events (TownChanged)? Not needed today, but this decides the B1-01 modernization path.
- **OQ-4.** Is the startup exit caused by the loader or a companion, or is it environmental (R-5)?

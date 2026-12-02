# Lane A2: loader binary differential analysis (1.3.1-beta vs 1.4.0-beta)

Status: complete for static work (2026-12-02). Audit only. All installs were read-only; binaries were copied to a
scratch folder and analysed there (pefile, capstone, string and export diffs). No loader protection was bypassed:
the integrity watcher and the packed launcher sections were not disassembled or unpacked.

Names: **target** = install with D2RLoader 1.4.0-beta on D2R 3.4.95032. **baseline** = install with 1.3.1-beta on
D2R 3.3.93847. **slot** = test slot with 1.3.1-beta on D2R 3.4.95032 (same game build as the target).
Marks: **V** = verified (hash, disassembly, file or log line seen). **H** = hypothesis, with a confidence.
SDK and changelog IDs (`CI-SDK-*`, `CI-LOG-*`, `Q*`) refer to [change-index.md](../change-index.md).

## Change IDs (summary)

| ID | Change | Mark | Touches |
|---|---|---|---|
| CI-BIN-01 | Accepted plugin ABI range: 1.3.1 = 2..4, 1.4.0 = 2..5 | V | all plugins; answers Q11 (ABI part) |
| CI-BIN-02 | New in-memory integrity watcher over D2RCore.dll: any write or page-protection change stops the game | V (strings), scope H | hooks/patches into D2RCore; CI-LOG-01, Q1 |
| CI-BIN-03 | Mod plugins and patches pass a trust gate: file hashes in `d2rloader\data\loader-state.json`, or the mod is in `trusted_mods` | V | installers, CI-SDK-08/10 |
| CI-BIN-04 | The PE header at `context->exeBase` now has stamp `0x69a774a9`, not the loader file stamp (`0x6ab3782c` on 1.3.1). Code layout of the game image is the same | V (stamp, 13/13 RVAs), H high (same image) | every image-stamp guard |
| CI-BIN-05 | D2RCore replaces more game code: non-forwarded exports 494 -> 633, ~97 new named replacements (packets, poison/burn, NPC trade, mercenary, cheats, start-up, cursor, stash) | V (names), RVAs pending | hooks on those functions; Q2 |
| CI-BIN-06 | Game sites with changed bytes or lost signatures under 1.4.0, seen in plugin logs | V | see the table at the end |
| CI-BIN-07 | Launcher hardening: CFG (`GUARD_CF`, `SetProcessValidCallTargets`), start-up stops if a debugger is attached while loading, launcher stub packed, embedded helper PE (resource 10/203) removed | V | debuggers, trampolines (H low) |
| CI-BIN-08 | Separate crash monitor process, new report name `d2r-monitor-crash-report (pid-...)`, log in 13 named phases | V | crash triage tooling, CI-LOG-13 |
| CI-BIN-09 | Config template grows 9235 -> 14610 bytes: new native features and the trust keys | V | CI-LOG-04/05 |
| CI-BIN-10 | Plugin loader rules: non-plugin DLLs in a plugin folder are skipped but usable as dependencies; limit 64 -> 256; patch files are all-or-nothing; faulting command wrappers are removed | V (strings) | CI-SDK-07/11/12, CI-LOG-06 |
| CI-BIN-11 | Table compiler cache: `compilerRevision` 3 -> 4, folder `compiler\3.4.0` | V | cache tooling |
| CI-BIN-12 | Three companion plugins bundled with the mod refuse to load on 1.4.0; four PD2R core plugins load with most engine parts off | V | lanes B, C |
| CI-BIN-13 | Both 1.4.0 sessions of the target with the mod hung in graphics start-up and were ended as not responding | V (event), cause open | lane R |
| CI-BIN-14 | `winhttp.dll`, `bnet_emu.ini`, `ladder-disabled`, `launcher-disabled` are not loader components and not a 1.4.0 change | V | none |

## 1. Fingerprints

All values V. Timestamps are the PE `TimeDateStamp` (UTC).

| File | Where | SHA-256 | Size | PE stamp | Version |
|---|---|---|---|---|---|
| D2RLoader.exe | target | `ebca4731f2a9e0115b50efe397b0c4028c40d1f0da9f4d75905c0350ce2d12a5` | 22834520 | `0x6b0f6e7a` (2026-12-02 01:03:54) | 1.4.0-beta (numeric 1,4,0,0) |
| D2RLoader.exe | baseline, slot | `93021dad48533bcfca8a95c69a0cc00cdb9008a3ce6ceba1d04c7aca71985a10` | 23331160 | `0x6ab3782c` (2026-09-23 06:56:44) | 1.3.1-beta |
| D2RCore.dll | target | `ee2ad5b74b4c2bd2bb76b7dbcf3a6c24e7bb5bad005987995655ccd8e4517d2a` | 23290712 | `0x6b0f6e5b` | 1.4.0-beta |
| D2RCore.dll | baseline, slot | `2a868d013d2e0830bd2d9e04b918b19e46a73cf726c833e70d089b948fdeb5a2` | 18938712 | `0x6ab37824` | 1.3.1-beta |
| D2R.exe | target, slot | `a04cfaeee9890ed0215c8ab68b6b9c0f8d5cfdef3bc81119b8ccdc3bb4d2f30d` | 32180944 | `0x6ad81202` | 3.4.95032 (3.4.29496.0) |
| D2R.exe | baseline | `e1f5436e3d9687f644ef16938b1b183d1fdef434f18cf66d852cf68f48cc8936` | 32109264 | `0x6a6b96a4` | 3.3.93847 (3.3.28311.0) |
| D2R_loader.dll | target, slot | `fc173134640a5f69fd660a1bbb4f95fc0e0969e590bfbf037d67a2ccc60e4093` | 40552656 | `0x6ac7f135` | game vendor file |
| D2R_loader.dll | baseline | `3c9befdbc28cf74f4696cea247c25dd057de955357a23d8f63dfff0c4dcb14a6` | 36673232 | `0x6a28b82d` | game vendor file |
| d2rloader.mpq | target | `7051907880932fb9dd88a40ee094ed05902bb378fc472cfb785f6da59584b121` | 11980860 | | |
| d2rloader.mpq | baseline, slot | `1f02aa4e3179cb8a8417125160aa3ef18003ea81ee1a4f54e0a76fd3f22d933b` | 11398483 | | |

Signing (V, `Get-AuthenticodeSignature` on the copies): D2RLoader.exe and D2RCore.dll of both versions carry a
self-issued certificate `CN=D2RLoader` (valid 2026-05-09 to 2027-05-09); Windows reports the status as not trusted.
D2R.exe and D2R_loader.dll carry a valid signature of the game vendor.

Sections of D2RLoader.exe (V). Both versions hold the same empty game skeleton, with **identical virtual sizes**:
`.text` RVA 0x1000 size 0x1caf000, `.rdata` 0x5df000, `.data` 0x1970000, `.pdata` 0x1ba000, `_RDATA`, `.rodata`,
`.rsrc` 0x1f000, `.reloc` 0x4c400 (raw size 0 on disk, filled at start-up from resource 10/201). After the skeleton:

| | 1.3.1 | 1.4.0 |
|---|---|---|
| Relay thunk sections | `.maho` 0x2a00, `.seija` 0x400, `.koishi` 0x1200 | `.maho` 0x3a00, `.seija` 0x400, `.koishi` 0x1400 |
| Loader data after the thunks | `.d2rrel` 0x4a000, `.bspace` 0x188000 | `.satori` 0x1d0000 |
| Launcher stub | `.btext` (0xb36 bytes of code) and 6 small `.b*` sections | 10 sections, 0x25d97 + 0x14bb85 bytes of code, one packed section of 16 MiB virtual size (entropy 8.00) |
| SizeOfImage, entry point | 0x5643000, 0x4001100 | 0x64a5000, 0x400f130 |
| DllCharacteristics | 0x8100 | 0xc100 (`GUARD_CF` added) |
| Resources (type 10) | 201 game blob 18565752 bytes, 202 config template 9235, 203 embedded PE 4361744 | 201 game blob 17406280, 202 config template 14610, 203 removed |
| Imports | 14 | 9: adds `SetProcessValidCallTargets`, `GetProcessMitigationPolicy`, `VirtualQuery`, `LoadLibraryExW`, `GetModuleHandleW`; drops `VirtualAlloc`, `RtlAddFunctionTable`, `FlushInstructionCache`, resource and message-box calls |

D2RCore.dll (V): preferred base `0xC0DE5000000` in both. SizeOfImage 0x12e0000 -> 0x170f000. `.text` 0x539cc6 ->
0x695e36, `.d2rlapi` 0x29a59 -> 0x35a5e, `.d2rsym` 0xd90d0 -> 0x29b820 (pairs of game slot and stub: 55563 entries
over 2452 slots -> 170880 over 3796). Exports 763 -> 902 (269 KERNEL32 forwarders in both; non-forwarded 494 -> 633;
in `.d2rlapi` 324 -> 419). Imports 513 -> 554 (adds thread pool, clipboard, window procedure, `ClipCursor`,
`RegisterHotKey`, `WinHttpSetStatusCallback`).

## 2. Folder and file-level diff

`d2rloader\` tree (V):

| Item | baseline / slot (1.3.1) | target (1.4.0) |
|---|---|---|
| `config\d2rloader.toml` | present (the slot also has a copy in the game root) | present; differs from the 1.4.0 template only by `default_mod` and `trusted_mods = ["PD2Resurrected"]` |
| `data\loader-state.json` | absent | **new**: `ignored_unsupported_versions: ["3.4.0"]` and `allowed_mod_extensions` (per mod: aggregate SHA-256 plus path, size, SHA-256 of each file; 17 `plugins/*.dll` of the mod; the plugin's `.mpq` is not listed) |
| `data\compiler\<game version>\manifest.json` | `3.3.0`: format 4, gameBuild 93847, d2rloaderVersion 1.3.1, compilerRevision 3, 367 files | `3.4.0`: format 4, gameBuild 95032, d2rloaderVersion 1.4.0, **compilerRevision 4**, runtimeRevision 2, 367 files |
| `crashes\` | `d2r-crash-report *.log/.dmp`, `d2r-lastresort-crash-report` | older last-resort reports (written before the update) plus 2 new `d2r-monitor-crash-report (pid-...)` |
| `logs\d2rloader.log` | flat lines with tags (`[BUILD]`, ...) | grouped into numbered phases, overwritten per session |
| `patches\` | empty | empty (also empty in the mod folder) |
| `plugins\` | global plugins | no active global plugin |
| `ladder-disabled\`, `launcher-disabled\` | present, each with `plugins\` and `patches\` holding parked files | absent |

Game root (V): the baseline and the slot have `winhttp.dll` and `bnet_emu.ini`; the target has neither.

CI-BIN-14, explained from evidence (V unless marked):
- `winhttp.dll` (1925960 bytes, SHA-256 `7491aae0...4f1c71`) is not the system library: it imports only KERNEL32 and
  SHELL32, exports 65 functions without forwarding, has PE checksum 0, and its copied operating-system signature fails
  with a hash mismatch. `bnet_emu.ini` configures it (account, game id, locale, entitlements). It is a third-party
  shim that lets the game start without the vendor's launcher. No D2RLoader or D2RCore string names either file.
  The target is started through the vendor's launcher files, which are present there.
- `ladder-disabled` and `launcher-disabled` hold plugins and patches moved out of the active folders. No string in
  D2RLoader.exe or D2RCore.dll of either version names them; the baseline config folder holds
  `.launcher-config-backups`. H (high): an external mod launcher made them, not the loader.
- None of these four is added or removed by 1.4.0. One side effect to keep in mind (H, medium): D2RCore imports
  `winhttp.dll` for its HTTP service, so where the shim is present the loader's own HTTP calls resolve to the shim.

Default config template (resource 10/202), new keys in 1.4.0 (V, CI-BIN-09):

| Section | New keys (default) |
|---|---|
| `[d2rcore.game_rules]` | `shared_stash_gold_per_tab = 2500000`, `item_percent_stat_fix = true` |
| `[d2rcore.items]` | `relocate_blocked_monster_drops = true` |
| `[d2rcore.gold]` (new) | `enabled = false`, `pickup_range_percent = 100`, `stationary_pickup = true`, three delay keys |
| `[d2rcore.player]` | `drop_mercenary_equipment_on_hire = true` |
| `[d2rcore.stash]` | `use_shared_gold_for_payments = true` |
| `[d2rcore.shop]` (new) | `stock_refresh_enabled = false`, `stock_refresh_price = 0`, `stock_refresh_price_per_level = 0` |
| `[d2rcore.monster_hud]` (new) | `enabled = false`, show life/level/auras/aura levels/resistances, `replace_immunity_text`, four format keys. A mod that ships its own `hudmonsterhealthhd.json` keeps its layout |
| `[d2rloader]` | `custom_shader_cast_shadows = "model"` |
| `[d2rloader.advanced]` | `entity_pool_mb = 70`, **`ask_before_mod_extensions = true`**, **`trusted_mods = []`** |

Unchanged: `allow_global_extensions`, `allow_mod_extensions`, global folders `<game>\d2rloader\plugins|patches`, mod
folders `<game>\mods\<mod>\d2rloader\plugins|patches`. Three defaults are on and change gameplay without any plugin:
`item_percent_stat_fix`, `relocate_blocked_monster_drops`, `drop_mercenary_equipment_on_hire` (Q9).

## 3. D2RCore.dll / D2RLoader.exe diff

### 3.1 Plugin ABI range (CI-BIN-01, V)

The ABI check in D2RCore compares the manifest value with two constants and prints "Plugin ABI %u is too old;
D2RLoader requires ABI %u or newer" or "... supports up to ABI %u". Disassembly at the references to those strings:

| Loader | Check functions (D2RCore RVA) | Minimum | Maximum |
|---|---|---|---|
| 1.3.1 | 0x475710, 0x477470 | 2 | **4** |
| 1.4.0 | 0x585a40, 0x5860b0 | 2 | **5** |

So an ABI 4 plugin loads on both (seen in the target log: 14 ABI 4 plugins loaded), and an ABI 5 plugin is refused
by 1.3.1. This confirms the guess in the toolkit note and CI-SDK-24. The custom page limit of Q11 has no plain
string in the binary: not answered here.

### 3.2 Plugin discovery and loading (CI-BIN-10, V from strings)

Same in both: entry points `D2RLoaderGetPluginInfo`, `D2RLoaderLoadPlugin`, `D2RLoaderUnloadPlugin`; scopes global
and mod; `d2rloader.plugins.load_order`; "Plugin is mod-only"; reserved plugin ids; Native Hooks need an opt-in;
a hook or patch fails when "game bytes did not match what the plugin expected", when the range is outside D2R.exe
or the target is too far away. The hook engine status texts (`MH_ERROR_*`) are in both versions.

New in 1.4.0:
- A DLL in a plugin folder that is not a plugin is skipped with a log line, and "a plugin in the same folder can
  still use it" (dependency DLLs next to plugins are fine; CI-SDK-07).
- The plugin and patch arrays allow 256 entries (was 64; CI-LOG-06).
- Memory patch files: range checks against the game image, and a failed write restores the earlier patches of the
  same file; a partly applied file asks for a restart.
- Command wrappers (CI-SDK-11/12): a wrapper that raises an exception is counted and "removed after %u faults"; a
  wrapper that returns PassThrough without calling `callNext` is treated as Done.
- Stat rules, combat listeners, aura encounter callbacks, chat command callbacks and character-created listeners
  each have their own "failed while running" message (CI-SDK-16/19/24/25): the services exist in the binary.
- "Plugin resource collision:" is reported (CI-LOG-07).
- Saves (CI-SDK-15, CI-LOG-02/08): custom inventory items are removed when their plugin is not loaded, with a
  recovery copy of the save; saves without a plugin identity for custom items are refused when more than one custom
  page is active.
- Multiplayer and cheats (CI-LOG-03/12): malformed inventory, unit-update and cosmetics commands are dropped;
  `spawnmode` and two `questcontrol` modes are refused.

### 3.3 Trust prompt (CI-BIN-03, V)

- Applies only to the mod folders. "The global folders never ask."
- With `ask_before_mod_extensions = true` the loader hashes the mod's plugins and patches and compares with the
  entry in `loader-state.json`. Unknown or changed files: the player is asked. "Always allow this mod" adds the mod
  to `trusted_mods`, and then "D2RLoader does not check the files of these mods".
- Log line when trusted: "The active mod is in trusted_mods. Its plugins and patches load without a check." (seen
  in the target).
- Failure texts: files changed after they were allowed, or could not be checked -> **none** of the mod's plugins and
  patches load for that start, and the next start asks again.
- Consequence for installers (H, high): an install that replaces a plugin DLL changes the hash; unless the mod is in
  `trusted_mods`, the next start shows the prompt. An unattended test run then waits on a dialog.

### 3.4 The D2RCore modification restriction (CI-BIN-02; answers Q1 as far as strings allow)

V, from message texts that exist only in D2RLoader.exe 1.4.0:
- "Changing D2RCore.dll is not allowed, also not from a plugin."
- "D2RCore.dll was changed in memory, so D2RLoader stopped the game." / "The D2RCore integrity watcher stopped the
  game."
- Reasons it reports: the bytes are not the bytes of the D2RCore.dll file; the memory is not the image that
  D2RLoader checked at the start; the page protection changed; code wrote to the page ("The bytes can be the same as
  before"); the page cannot be read.
- It points authors to a bug report or feature request instead.
- A separate text covers a failed self-check: "This is a problem with the check. It does not mean that your game or
  your mods are wrong."
- At start-up the log says "D2RCore.dll identity and build verification completed." D2RCore refuses to load without
  matching launcher information (that text is in 1.3.1 too).

What this means concretely:
1. The check is on the **loaded image in memory** (and on the file at start), not only on the file on disk.
2. Any write into D2RCore.dll pages stops the game: an inline hook on a D2RCore export, a byte patch, even a write
   of the same bytes. A `VirtualProtect` on those pages is enough.
3. It stops the game with a message; it does not silently undo the change.
4. Reading D2RCore is not blocked as far as seen: one companion plugin read its PE fingerprint and then refused by
   its own choice.
5. Not covered by the texts (open): the relay thunk sections inside the game image and the loader's `FF 25` slots.
   Game code that the loader already detours stays under the older rule: one owner per site.

### 3.5 What D2RCore replaces in the game (CI-BIN-05)

1.3.1, V, from an existing memory dump of the 1.3.1 game image (stamp `0x6ab3782c`): 493 pointers into D2RCore,
reaching 476 exports. 340 jump detours (104 direct `FF 25`, 236 `E9` to a relay thunk; 99 of them exactly at a
function entry), 3009 redirected `E8` call sites, 24 `FF 15` call slots, 19 data slots. Per site:
[a2-loader-owned-131.tsv](a2-loader-owned-131.tsv). The areas are in the table at the end.

1.4.0, V for names (export table), RVAs unknown until lane R dumps the image. New named replacements by area:

| Area | New D2RCore exports in 1.4.0 |
|---|---|
| Client/server messages | `DispatchClientMessage`, `DispatchServerPacket`, `DispatchImageServerCommand`, `ProcessServerMessages`, `ProcessGameServerPacketStream`, `ProcessLocalServerPacketStream`, `PreprocessMessageQueue`, `QueueLocalClientPacket`, `QueueReceivedServerPacket`, `HandleDeferredUnitCommand`, `DestroyRemoteClientPacketStreamState`, `SendItemEx`, `SendItemUnitEx` |
| Combat and monsters | `ApplyPoison`, `ApplyBurn`, `EnsureMonsterRegeneration`, `HandleColossalDeath`, `Monster_HasActiveModeFlagWithNeutralReset`, `PickGroupVariant`, `PickGroupVariantFromList`, `UpdateItemArmageddon`, `SetupItemSkill`, `StartPersistentItemSkill` |
| NPC trade and mercenary | `PurchaseFromNpc`, `RepairFromNpc`, `IdentifyItemsAtNpc`, `HireMercenaryFromNpc`, `ReviveMercenaryFromNpc`, `DestroyReplacedMercenary` |
| Stash and items | `ApplyAdvancedStashInsert`, `SendAdvancedStashMove`, `TryInsertAdvancedStashMaterial`, `FreeAdvancedStashPreview`, `CanStoreHeldItemAtPoint`, `ReadBoundedItemName`, `FindLootFilterItemPanel` |
| Units and rooms | `FindUnit`, `AddUnitToRoom`, `RemoveUnitFromRoom`, `SortRoomUnits`, `DestroyByUnitKey`, `UpdateAsyncClientUnits`, `InitializeEntityPool`, `RegisterObjectPool`, `RegisterUiSystemPool` |
| Cheats and console | `SpawnMonsterCheat`, `SpawnSetsCheat`, `SetStatCheat`, `SkillMaxLevelCheat`, `RunQuestControlCommand` |
| Difficulty and online conversion | `EnableDesktopDifficulty`, `GetJoinMaximumDifficulty`, `IsConsoleDifficultyRestricted`, `IsPreparedNightmareRestricted`, `SetPreparedHellProperty`, `CanConvertOnlineLod`, `GetConvertibleCharacter`, `FindEnabledConversionLegend`, `MigrateTerrorZoneSettingsFromStartup` |
| Start-up, window, graphics | `MainInitialize`, `AppInitialize`, `AppInitWithDiag`, `AppCreateOsWindow`, `InitializeGraphicsAndUi`, `FileInitializeDataArchives`, `SoundInitializeSoundData`, cursor clip functions, `PrismBlit*`, `UploadTextureSubresourceInBands`, loading painter hand-off |

28 ordinal-only exports of 1.3.1 are gone and about 71 new ordinal-only exports exist. The dump of 1.3.1 already
shows the whole stat system, stat packets, item charges, skill cost and cooldown, crushing blow, the effect
registry, repair and price reads, string lookup and Excel table loading in loader hands. 1.4.0 adds the message
dispatchers and poison/burn on top: a plugin hook at the entry of one of those game functions now sits on a loader
detour or is never reached.

### 3.6 Launcher hardening and crash monitor (CI-BIN-07, CI-BIN-08, V)

- CFG is on for the launcher and it registers valid call targets itself. H (low): no effect on plugin trampolines
  was seen; plugins installed hooks in the target session.
- "a debugger is attached during loading. Startup stops (0xE042200B)." Attach-at-start debugging of the target is
  not possible; reading memory from another process later is a different operation and was not seen refused.
- The crash monitor is the same executable started with `--d2rl-crash-reporter`. Its report names the start-up phase
  (13 phases: Native, Launcher, Install, Config, Mod, GameImage, Dependencies, Core, ..., GameServices,
  GameGraphics, GameContent, Frontend) and lists the mapped images with their owner.
- Mapped images in a 1.4.0 session (from such a report): game image at `0x140000000`, size **`0x3E30000`**. That size
  is the game skeleton plus the three relay thunk sections and ends before `.satori` and the launcher stub
  (section table above). On 1.3.1 the whole D2RLoader.exe image (0x5643000) was the main module.

### 3.7 Image stamp at `exeBase` (CI-BIN-04)

V:
- 1.3.1: plugins see stamp `0x6ab3782c`, which is the file stamp of D2RLoader.exe 1.3.1. It is the same on game
  builds 93847 (baseline) and 95032 (slot).
- 1.4.0: plugins see `0x69a774a9` (2026-03-03 23:54:17). The D2RLoader.exe file stamp is `0x6b0f6e7a`. The value
  `0x69a774a9` is not stored as plain bytes in any of the files on disk.
- The game skeleton sections have the same sizes in both loader versions.
- All 13 engine sites that plugins located by signature under both loaders have the same RVA (examples: 0x472c2d,
  0x159f0d, 0x2cf760, 0x2ce2c0, 0x2c3310, 0x2a98b0, 0x3719e0, 0x2ce4d0, 0x86dd50, 0x509520, 0x44a9b0, 0x846170,
  0x856220).
- `blz-log.txt` of the 1.4.0 session prints "BUILD: 91923"; the 1.3.1 dump holds the text "D2 1.15.0.91923".

H (high): both loader versions run **their own embedded game image with the same code layout**, whatever D2R.exe
build is installed. On 1.3.1 the header at `exeBase` was the launcher's own header; on 1.4.0 the game image is
mapped by itself and carries its original header. So the stamp changed, the code mostly did not. RVAs of the
93847 table stay valid where the loader did not change the bytes; the exact-stamp guard is what turns the
fixed-RVA parts off. Proof needs the byte comparison of section 5.

## 4. Log mining

Target, one 1.4.0 session with the mod (V):
- Phases 1 to 10 complete: launcher, crash monitor, D2RCore identity check, "D2R version: 3.4.0 (build-name 95032)",
  build configuration `c8f3ac29...`, mod found (metadata schema 1, extended save format), trusted mod, 27 of 27
  dependencies, D2RCore loaded.
- "Plugin files handled: 17 of 17", "**14 plugins loaded; 3 plugins failed; no memory patches.**"
- Phase 11 GameGraphics: render context, "HD entity pool initialized: 70 MiB.", one more line, then nothing.

Plugins that failed to load (companions bundled with the mod; all "The plugin reported that it could not load"):

| Plugin | Its own reason | Native 1.4.0 feature that overlaps |
|---|---|---|
| Item Roll Ranges | "unsupported D2RCore PE fingerprint; requires the qualified 1.3.1-beta build" | `item_stat_ranges` |
| Mercenary Drop On Hire | "Required mercenary hooks could not be committed." | `drop_mercenary_equipment_on_hire` (on by default) |
| Pyre Stash Search | "signature or D2RCore verification failed." | none seen |

Plugins that loaded with parts off (V, their own logs of the same minute):
- The four PD2R core plugins: "image 0x69a774a9 (expects 0x6ab3782c, MISMATCH: engine parts off ...)", engine
  addresses 361 of 367. Not found: `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey`, `PathSetTargetXY`; no signature:
  `DamageTypeStepSlot`, `RecordOffsets`.
- core-rules: off are skills, arena, items, mercs, cube, stacks, prices, almanac, shrines, loot, sockets, summons,
  mercenary AI. "boss aura pick FAILED (umod 30 table entry is not a loader thunk)". Still installed: mercenary gear.
- core-ui: off are pictures, quantity, palette, corrupt, menu names, damage description, automap. "PlrMsgDispatch: 0
  matches", then the server message lock failed (found at 0x4f2fa0 under 1.3.1).
- core-events: most parts off; native stats, native area, native unique and two NPC parts still on.
- Left Click Auras: "safety-check patch failed at RVA 0x12BB40 / 0x437460 / 0x433D20: game bytes did not match what
  the plugin expected"; features off.
- Buff HUD: one opt-out "needs a 3.3 game build (this is 3.4.0)".
- Damage counter, potion counter, loot filter and three item-rule plugins report no problem at load.

Visible failure (CI-BIN-13, V): two `d2r-monitor-crash-report` files of 2026-12-02, 23 seconds apart: kind
"unexpected process exit", start-up "GameGraphics (11/13) ... Initializing runtime render context", exit code
`0xCFFFFFFF`, "No final exception context was received". The Windows application log has an `Application Hang`
entry (event 1002, hang type `AppHangB1`) for D2RLoader.exe (1.4.0-beta) at both times. So both starts hung about 16
seconds after the last log line and were ended as not responding. No dump exists. The cause is open: the loader
alone, or one of the plugins that run with parts off.

Controls on 1.3.1 (V): the slot (same game build 95032) logs "Unsupported D2R version reminder skipped for this
exact build", loads the same 17 mod plugins without a failure and reaches the game. The baseline loads its plugins
on build 93847 with configuration `623f7a1f...`. Crash reports in the slots from today are from other lanes' tests
on 1.3.1 and are not related to 1.4.0.

## 5. Runtime experiment for lane R

The comparison "D2R.exe on disk against memory" cannot work: D2R.exe code is encrypted on disk, the D2RLoader.exe
game sections are empty on disk, and the running image is the loader's own. The workable form compares two memory
dumps. Everything is read-only; nothing is injected.

Tools that exist in the toolkit (V): `tools/dump_image.py` (opens the running D2RLoader.exe with query and
read rights only, writes a memory-layout PE named by the in-memory stamp), `testing/image_bytes.py` (reads bytes of
the running image and compares), `testing/unit_probe.py` (reads client units). Two short scripts are in this lane's
scratch folder, `A2\scripts\`: `loader_owned.py` (lists every site of a dump that leads into D2RCore, with kind,
containing function and nearest D2RCore export; it produced the 1.3.1 table) and `owned_diff.py` (joins two such
tables by site RVA and counts differing 16-byte rows of `.text`).

Steps:
1. Loader 1.4.0, no mod plugins (`allow_mod_extensions = false` or no mod), start to the main menu. Run
   `py -3 tools\dump_image.py`. Note the stamp it prints (expected `0x69a774a9`) and the image size (expected
   `0x3E30000`).
2. Loader 1.3.1 in a slot on the same game build, same state, same dump. (The existing 1.3.1 dump is from game
   build 93847; a dump on 95032 also proves or refutes "same image on both game builds".)
3. `py -3 loader_owned.py <dump> <D2RCore.dll of that loader> <out.tsv>` for each dump.
4. `py -3 owned_diff.py <131.tsv> <140.tsv> <dump131> <dump140>`.
   - `only-140` rows with kind `entry-jmp*` = game functions that 1.4.0 newly owns. Match hook sites against them.
   - A call site redirected only in 1.4.0 shows its original callee in the 1.3.1 dump: that callee is a function
     whose entry hooks no longer see those calls.
   - `.text` rows that differ outside the listed sites = loader byte patches that are not detours.
5. Check these addresses first: 0x12BB40, 0x437460, 0x433D20, 0x4f2fa0, and the monster modifier table entry 30.
6. Optional: repeat step 1 with the mod's plugins to see plugin hooks next to loader detours.

Limits: if the 1.4.0 main module is not the game image, pass the process id and check that the dump's `.text`
is at RVA 0x1000; if reading is refused, stop and report it (do not work around it). The hang of CI-BIN-13 may
stop step 6 before the main menu.

## 6. D2R.exe 93847 -> 95032 (background)

V: D2R.exe changed (3.3.93847 -> 3.4.95032, `.text` 0x15cbdc0 -> 0x15dadc0, still encrypted on disk). The toolkit
has one address registry, `knowledge/d2r-93847-addresses.md`, keyed to image stamp `0x6ab3782c`; it already states
that a 3.4.0 install runs under loader 1.3.1 on the same image, and the slot logs confirm it (stamp match, same
RVAs). There is no registry for another image. For 1.4.0 the registry's RVAs are probably still right (section
3.7), but its stamp key is not, and entries inside functions that 1.4.0 newly owns are stale. The installed D2R.exe
build decides only the data and the "unsupported version" reminder, not the code that plugins hook.

## Hooks or game regions the loader now owns

RVAs are for the game image that both loader versions run. "1.3.1" rows are V from the dump (full list in
[a2-loader-owned-131.tsv](a2-loader-owned-131.tsv)) and are expected to hold on 1.4.0 (H, high). "1.4.0" rows are new.

| Region or site | Loader | How owned | Evidence | Confidence |
|---|---|---|---|---|
| Unit stat lists: read, set, add, attach, expire, clamp (0x2f2880..0x2fa060, about 50 entries) | 1.3.1+ | entry detour | dump | high |
| Max life/mana/stamina, defense, weapon damage, poison stat, durability reads (0x2f4b60..0x2f61c0) | 1.3.1+ | entry detour | dump | high |
| Stat network sync: 0x12c8d0, 0x12e760, 0x12e9f0, 0x12f520, 0x43eb30, 0x47a190, 0x539890, 0x53a210; client/server stat-changed callbacks 0xfd1c0, 0x1a27f0, 0x46fdd0 | 1.3.1+ | entry detour | dump | high |
| Skill level, mastery, cost and cooldown: 0x33d1e0, 0x33d4f0, 0x33deb0, 0x33ea20, 0x339e60, 0x3400a0, 0x347fe0, 0x436750, 0x436830, 0x438230, 0x450070 | 1.3.1+ | entry detour | dump | high |
| Timed stat effect 0x433d20; crushing blow 0x581bd0, 0x426d20; mirrored blades 0x51d7b0, 0x51dd20; missile damage 0x3bdea0; effect registry 0x5881e0..0x588670 | 1.3.1+ | entry detour | dump | high |
| Item charges and properties: 0x3733f0, 0x373540, 0x3cbf90, 0x3ceba0, 0x3d12b0, 0x3d4950, 0x3d4c10, 0x46f310, 0x1c8280 | 1.3.1+ | entry detour | dump | high |
| Prices, repair, level requirement: 0x36ab40, 0x375330, 0x376de0, 0x377b10, 0x37c160, 0x37c390 | 1.3.1+ | entry detour | dump | high |
| Item stat tooltip list 0x2da760, stat comparison 0x1688c0, stat table visit 0x1d2620 | 1.3.1+ | entry detour | dump | high |
| Drop row selection (0x444084, 0x4440a4, 0x4440c4), rare name (0x58af39, 0x58af48), player stat read 0x533791, belt use (0x228769, 0x228789) | 1.3.1+ | jump inside a function | dump | high |
| String lookup by id or key (1674 call sites, about 180 small stubs near 0x120eed..0x1219ba) | 1.3.1+ | call redirect | dump | high |
| Callers of act lookup (118), cast id (97), Excel table load (91), outdoor preset placement (61), widget update (53 calls, about 50 jumps), item decode/serialize (58), chat push (34), client packet send (30), item name (12) | 1.3.1+ | call redirect: the original callee is not reached from these sites | dump | high |
| Debug overlays and console output (0x11c280..0x11c300, 0x5182d0), log callback 0x76890, game shutdown 0x2508e0 | 1.3.1+ | entry detour | dump | high |
| Data pointers in `.data`: 0x229bd08..0x229c008, 0x28881b0, 0x3bbce38..0x3bbd3b0 | 1.3.1+ | data slot | dump | high |
| 0x433d20 (timed stat effect) | 1.4.0 | bytes differ from 1.3.1 (it was a `FF 25` detour there; the detour form or slot changed) | plugin patch refused | high |
| 0x12BB40, 0x437460 (function entries, plain game code on 1.3.1; 0x437460 contains cast-id calls) | 1.4.0 | bytes changed, probably new detours | plugin patch refused; 1.3.1 dump bytes | medium |
| Server message dispatch to the player (0x4f2fa0 on 1.3.1) | 1.4.0 | signature no longer found; new exports `DispatchClientMessage`, `ProcessServerMessages`, `DispatchServerPacket` | plugin log, export table | medium |
| Poison and burn application | 1.4.0 | signatures no longer found; new exports `ApplyPoison`, `ApplyBurn` | plugin log, export table | medium |
| Monster modifier 30 (aura enchanted) table entry | 1.4.0 | entry is no longer a loader thunk of the 1.3.1 form; native aura callback exists (CI-SDK-24/25) | plugin log, strings | medium |
| Spawn cheat key, console cheats | 1.4.0 | signature no longer found; new exports `SpawnMonsterCheat`, `SetStatCheat`, `RunQuestControlCommand`, ... | plugin log, export table | medium |
| NPC purchase, repair, identify; mercenary hire, revive, replace | 1.4.0 | new exports; a companion's mercenary hooks could not be committed | export table, plugin log | medium (RVAs pending) |
| Unit lookup and room lists, packet queues, advanced stash moves, start-up and window creation, cursor clip | 1.4.0 | new exports | export table | medium that they are detours, RVAs pending |
| D2RCore.dll itself (all pages) | 1.4.0 | integrity watcher: no write, no protection change | launcher texts | high |

Rule that follows (H, high): a plugin whose expected bytes include a loader detour (`FF 25` or `E9` at a site the
loader owns) breaks on every loader update, because the displacement changes. 0x433d20 is the example.

## Open questions

1. RVAs of the game functions that 1.4.0 newly owns (section 5, steps 1 to 4). Until then the 1.4.0 rows above name
   areas, not addresses.
2. Is the 1.4.0 game image byte-identical to the 1.3.1 one outside loader sites? Where does stamp `0x69a774a9` come
   from (section 3.7)?
3. Cause of the start-up hang (CI-BIN-13): does the target start without the mod, with the mod but without plugins,
   and with only the plugins that report no problem?
4. Scope of the integrity watcher: D2RCore only, or also the relay thunk sections and detour slots in the game image?
   Not tested and not to be tested by writing.
5. Does the trust prompt appear after a plugin reinstall when the mod is not in `trusted_mods`, and does it block
   unattended starts (section 3.3)?
6. Does CFG in the launcher reject indirect calls into plugin-allocated trampolines? Nothing in the logs says so.
7. What did the embedded PE in resource 10/203 of 1.3.1 do, and where did that function go? Not analysed.
8. Custom page limit 247 or 252 (Q11): no plain string found; needs the SDK headers or a runtime check.
9. Q3 to Q8 and Q10 of the change index need runtime checks; the binary strings give no answer.

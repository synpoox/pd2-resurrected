# Lane R: runtime differential (loader 1.3.1 control vs 1.4.0-beta target)

Request `loader140-R1`. Only this lane touches game slots. Audit only: nothing here is a fix.
Run owner (lock name): `loader140-R`. Project `pd2-resurrected`, testing config `C:/D2RTestSlots/modkit-testing-pd2.toml`.
Scratch (range lists, log copies, scripts): session scratchpad, folder `R` (outside every repo).

## Current slot state (keep this block current)

| Slot | Role | Loader now | Lock | Backup of replaced files | Notes |
|---|---|---|---|---|---|
| Slot4 | control | 1.3.1-beta (untouched) | **released** at the end of phase R2 | `C:\D2RTestSlots\backups\loader140-Slot4-1.3.1` (saves, mod plugins, mod loader config) | PD2R build `f819bc7c` installed, all plugins in place, test saves restored from the backup (hashes equal). Probe plugins removed. Any free PD2R slot on 1.3.1 with this build can serve as the control again. |
| Slot5 | target in phases R1-R3, now a normal slot again | **1.3.1-beta again** (was on 1.4.0 from 2026-12-02 10:52 to 12:07; restored with `restore_slot.ps1 -Slot 5`, hashes checked) | **released** at the end of phase R3 | `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (loader files, loader config and data, saves, mod plugins) | Back in its state from before the audit: the four loader files, the root and the folder loader config, loader data, mod config, the 17 mod plugins, the game-wide plugins **with `test-harness.dll`** and the test saves all equal the backup. **The trust line is gone with the restored 1.3.1 config** (1.3.1 has no such setting). One harness start on 1.3.1 after the restore: 18 plugins loaded, menu, console command handled, stopped. Kept outside the slot: the 291 MB crash dump of R2-2 in the backup folder under `evidence\` (never commit it). Today's small crash and monitor reports stay in the slot's `d2rloader\crashes`. |
| Slot11 | d2r-tools control then target (menu only) | **1.3.1-beta again** (was on 1.4.0 for one run, restored with `restore_slot.ps1 -Slot 11 -Loader`, hashes checked) | released | `C:\D2RTestSlots\backups\loader140-Slot11-1.3.1` (loader files, loader config and data, game-wide plugins) | Back in its earlier state, harness in place. No character was loaded, saves untouched. |

State at the end of phase R3 (2026-12-02): no game process running, all locks released, **every slot is on loader 1.3.1 and
usable for normal checks**; test saves of Slot4 and Slot5 equal their backups. The loader's own save backups made by today's runs
stay under `Saved Games\...\D2RLoader Backups\` for both slots.

To make Slot5 a 1.4.0 target again: (1) lock it (`game_slots.py lock 5 <run> --wait 0`); the lock copies the harness plugin into
the slot if it is missing. (2) Copy the three loader files of the target install over the slot's (`D2RLoader.exe`, also as
`D2RLoader-s5.exe`, `D2RCore.dll`, `d2rloader.mpq`); the backup folder still holds the 1.3.1 set. (3) Move `test-harness.dll` out
of `d2rloader\plugins` (on 1.4.0 it ends the game, R-HARNESS-1), also after every new lock. (4) Start once: 1.4.0 migrates the
loader config. (5) The trust line `trusted_mods = ["PD2Resurrected"]` in the migrated loader config **needs the owner's approval
again**; without it every start with the plugins stops at the trust prompt. (6) Start with `start140.ps1` from scratch, not with
`game_ctl start` (R-HARNESS-2).
To put a slot's test saves back: `restore_slot.ps1 -Slot <N> -Saves` from its backup folder.

Restore commands: see "Restore the target slot" (written before the swap).

## Step log

- 2026-12-02: status read: Slot2-5 all free, no game running. Locked Slot4 and Slot5 (one `--wait 0` attempt each, both won).
- Loader file set determined by hash (below). Backups of both slots made, manifests written, restore script placed in each backup folder.
- One PD2R build installed into both slots, control smoke on Slot4 (pass), Slot5 swapped to 1.4.0.
- Target starts: with plugins (trust prompt, cancelled), mod data + harness (loader ended the game), mod data only (pass).
- Read-only image dumps under both loaders, range lists and site tables written to scratch.
- Phase R2 (2026-12-02): Slot5 on 1.4.0 with the 17 plugins (menu, join fault, off-list control), plugin-loaded image diff,
  save round trip into Slot4, ABI probes on both slots, key-only town comparison. Saves restored, probes removed, locks released.
- Phase R3 (2026-12-02): bisect of the exit code `0xC0000409` (five starts), crash dump moved to the backup's `evidence\`, Slot5
  restored to 1.3.1 and checked with one harness start, lock released.
- Slot11: one d2r-tools plugin at the menu on 1.3.1 and on 1.4.0, then restored and unlocked.

## Loader file set (1.3.1 vs 1.4.0)

Hashed in the target install, the baseline install and Slot5 (SHA-256, first 16 hex):

| File (game root) | 1.3.1 (slots and baseline, identical) | 1.4.0 (target) |
|---|---|---|
| `D2RLoader.exe` | `93021DAD48533BCF` (23,331,160 B) | `EBCA4731F2A9E011` (22,834,520 B) |
| `D2RCore.dll` | `2A868D013D2E0830` (18,938,712 B) | `EE2AD5B74B4C2BD2` (23,290,712 B) |
| `d2rloader.mpq` | `1F02AA4E3179CB8A` (11,398,483 B) | `7051907880932FB9` (11,980,860 B) |
| `D2R.exe` | slots `A04CFAEEE9890ED0` (same file as target) | `A04CFAEEE9890ED0` |

- The loader ships exactly three files. `d2rloader\patches` is empty in all three copies. `d2rloader\data` (compiler cache,
  `state.json`, `loader-state.json`, console history) and `d2rloader\config` are written at run time, not shipped: the swap leaves
  them in place (backed up) so the new loader's migration of them can be observed.
- The slot also holds a renamed loader copy (`D2RLoader-s<N>.exe`, plus an owner-named hard link the harness makes from it): the
  swap replaces `D2RLoader-s5.exe` too, or the harness would keep launching the 1.3.1 executable.
- `winhttp.dll` and `bnet_emu.ini` exist in the slots and the baseline but not in the target. They are not loader files (different
  date, not in the loader package): left untouched in the slot. Recorded as a slot/target difference to test if the target slot fails.
- The slot has a stale `d2rloader.toml` in the game root beside the live `d2rloader\config\d2rloader.toml`; the target has only the
  latter (14,640 B against the slot's 9,241 B: the 1.4.0 schema is larger).
- 1.4.0 keeps a trust list in `d2rloader\data\loader-state.json` (`allowed_mod_extensions`: mod name, a mod hash, and per plugin
  file path, size and SHA-256) and logs `d2rloader.advanced.ask_before_mod_extensions` and `trusted_mods`. The slot's file holds only
  `ignored_unsupported_versions`. Expect a trust prompt on the first 1.4.0 start with mod-shipped plugins.

## Restore the target slot

Backup (made 2026-12-02 before any change, lock held): `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1\`

- `slot\D2RLoader.exe`, `slot\D2RLoader-s5.exe`, `slot\D2RCore.dll`, `slot\d2rloader.mpq`, `slot\d2rloader.toml` (root files)
- `slot\d2rloader\config\`, `slot\d2rloader\data\` (whole folders), `slot\d2rloader\plugins\`
- `slot\mods\PD2Resurrected\d2rloader\plugins\` and `...\config\` (the build installed before this lane)
- `saves\` (the slot's whole save folder `%USERPROFILE%\Saved Games\Diablo II Resurrected\mods\PD2Resurrected-Slot5`)
- `manifest.sha256.txt` (SHA-256 of every backed-up file), `restore_slot.ps1`

Slot4 (control) has the same backup without the loader files: `C:\D2RTestSlots\backups\loader140-Slot4-1.3.1\`.

Restore, with the slot's game closed and the lock held (`game_slots.py lock 5 <owner> --wait 0`):

```powershell
# everything (loader 1.3.1 binaries, loader config + data, mod-local loader config, plugins, saves):
powershell -ExecutionPolicy Bypass -File C:\D2RTestSlots\backups\loader140-Slot5-1.3.1\restore_slot.ps1 -Slot 5
# only the loader:   ... -Slot 5 -Loader        only saves: ... -Saves        only plugins: ... -Plugins
# expected afterwards: D2RLoader.exe 93021DAD48533BCF..., D2RCore.dll 2A868D013D2E0830... (the script prints both)
```

By hand: delete `D2RLoader.exe`, `D2RLoader-s5.exe`, every `D2RLoader-s5-*.exe`, `D2RCore.dll`, `d2rloader.mpq` in the slot and copy
the four backed-up files in (delete first: never overwrite in place, slot files can be hard links); mirror `slot\d2rloader\config`
and `slot\d2rloader\data` back over the slot's folders (remove files the new loader added); mirror `saves\` back. The script does
not restore the mod data folder (`PD2Resurrected.mpq`): reinstall any build with `tools\install.ps1` as usual.

## Builds under test

One build, installed into both slots with the documented route (`plugin\build.ps1`, then `tools\install.ps1 -Game <slot> -Data . -NoValidate`,
toolkit at the pin `1c5ae85`, lock held). Source: this worktree, `research/loader-1.4.0-audit` at `f819bc7c` = `next` `562385d9` plus the
docs-only handoff commit (no code or data change). Mod version in `metadata.json`: `0.3.1-alpha`.

Verified after install: the 2,103 files of the mod data folder are byte-identical in Slot4 and Slot5 except `modinfo.json` (each slot's own
savepath), and the plugin folders are byte-identical. Full hash lists: scratch `R\moddata-s4.sha256.txt`, `R\plugins-s4.sha256.txt` (and `-s5`).

| Plugin DLL (mod `d2rloader\plugins`) | Bytes | SHA-256 |
|---|---|---|
| `aa-settings-host.dll` | 259,584 | `54773F15F7427253...` |
| `core-events.dll` | 505,856 | `734446A95D24FCE0...` |
| `core-rules.dll` | 684,544 | `E7E80F2679E1C0B3...` |
| `core-ui.dll` | 473,088 | `BF77A17B5851B442...` |
| 13 companion DLLs (pinned by `companions/manifest.json`) | | same files as before the install; hashes in the scratch list |
| `test-harness.dll` (game-wide `d2rloader\plugins`, testing only) | 165,376 | `482979A77AA25D8C...` (Slot4's copy put into Slot5 too) |

Placements is not a DLL in this build (four plugin DLLs: core-rules, core-events, core-ui, aa-settings-host).

Saves: both slots run the same save set, a copy of Slot4's test saves mirrored into Slot5's save folder (both originals are in the backups).

Install notes for other lanes (tooling, not loader): `plugin\build.ps1` refuses the nearest toolkit checkout when it is off the pin (set
`D2R_TOOLKIT` to a pinned worktree), and the data build needs `MODKIT_CASCLIB` when that worktree has no CascLib build.

## Smoke differential

Steps (same on both): harness `start`, main menu, select the level-99 test sorceress, PLAY, Hell, status console commands
(`core-rules`, `core-rules installs failed`, `core-ui`, `aa-settings-host`, `core-events`), idle 60 s, Esc, Save and Exit, harness `stop`.

### Control: Slot4, loader 1.3.1, full PD2R plugin set (R-SMOKE-C, pass)

- Start to "slot is up": 24 s. Loader log: "D2RCore.dll signature verified", 18 plugins loaded (17 mod + the test harness), none
  failed, "D2R startup complete.". No dialog. The main menu shows an "Update Available: D2RLoader 1.4.0-beta" panel (not blocking).
- Character loaded into a Hell game (Act 5 town), all status commands handled, Save and Exit returned to the menu and wrote the save
  files, harness `stop` closed the game, no new crash file.
- Evidence: scratch `R\runs\control-smoke\` (loader log, every plugin log, blz-log, config copies).

### Target: Slot5, loader 1.4.0, full PD2R plugin set (R-SMOKE-T1, blocked at a dialog)

- The start stops in "Phase 5: Mod" at a Windows task dialog titled "D2RLoader": **Allow the plugins of "PD2Resurrected"? This mod
  includes 17 plugin files.** Buttons: "Allow" (asks again only when the mod's files change), "Always allow this mod" (adds the mod
  to `trusted_mods`), "Start without plugins" (asks again at the next start), "Cancel" (default: the game does not start).
- The log lists "Mod plugin and patch files hashed: 17 of 17" with size and SHA-256 per file. The harness `start` timed out after 120 s.
- The dialog was closed with its own Cancel (a close message to the dialog window): "The game did not start, because the player
  selected Cancel ... Startup cancelled in phase Mod after 225.10 s. Exit code: 0". One monitor session file
  (`d2r-monitor-crash-report (pid-...)`) stayed in `d2rloader\crashes` although the exit was clean.
- Consequence for every agent or CI game check: a slot whose mod ships plugins cannot start unattended on 1.4.0 unless the mod is in
  `d2rloader.advanced.trusted_mods` of the slot's loader config, or its current file hashes are in `allowed_mod_extensions` of
  `d2rloader\data\loader-state.json` (written by "Allow"; any plugin reinstall changes the hashes and brings the prompt back).
  Plugins in the game-wide `d2rloader\plugins` folder are not asked about (the test harness DLL sits there).
- Evidence: scratch `R\runs\target-1-trust-prompt\`.

### 1.4.0 refuses termination of its processes (R-PROC-1)

A 1.4.0 session is two processes (game and crash monitor, the same executable). Harness `stop` printed "killing pid ... slot 5
stopped", but both processes were still running; `taskkill /PID <pid> /F` from the same user returned "Access is denied". Under 1.3.1
the same call ends the game. So on 1.4.0 the harness reports a stop it did not achieve, and a hung game cannot be ended by a
non-elevated agent: only a normal window close (or the dialog's Cancel) works. Tooling finding for lane E. Seen once, while the
trust dialog was open; a running 1.4.0 game (R-SMOKE-T3) and the error dialog of R-SMOKE-T2 closed normally on the window close
that `stop` sends first, so the forced path was not needed again.

### Config migration by 1.4.0 (R-CFG-1)

The first 1.4.0 start rewrote the slot's `d2rloader\config\d2rloader.toml` before the prompt (9,241 -> 14,616 bytes), existing values
kept. New keys seen: `shared_stash_gold_per_tab`, `item_percent_stat_fix`, `relocate_blocked_monster_drops`, `[d2rcore.gold]`
(`pickup_range_percent`, `stationary_pickup`, ...), `drop_mercenary_equipment_on_hire`, `use_shared_gold_for_payments`,
`[d2rcore.shop]`, `[d2rcore.monster_hud]`, `custom_shader_cast_shadows`, `entity_pool_mb`, `ask_before_mod_extensions = true`,
`trusted_mods = []`. The 1.3.1 file is in the backup; the restore script puts it back.

### Bisect on the target slot (plugin folders staged out of the slot for the run, then put back)

| Run | 1.4.0 with | Result |
|---|---|---|
| R-SMOKE-T2 | PD2R mod data, no mod plugins, test harness plugin (game-wide folder) | **Stopped by the loader 0.2 s after the plugin loaded**: "D2RCore.dll was changed in memory, so D2RLoader stopped the game ... section .rdata, RVA 0x007D0000 to 0x007D0FFF: the bytes are not the bytes of the D2RCore.dll file". Exit code `0xE0D2C001`, monitor report kind "unexpected process exit", start-up "GameServices (10/13)", an error dialog stays open until closed. |
| R-SMOKE-T3 | PD2R mod data, no plugin at all | **Pass.** "Startup complete in 8.37 s. The game is running." Main menu, all eight test characters listed, a level-99 character loaded into Hell (Act 5 town), 60 s idle, Save and Exit wrote the save files, window close ended both processes, no crash file, no error or warning line in the loader log. |

- **R-HARNESS-1 (confirmed, toolkit/test-harness regression):** the test harness plugin cannot run on 1.4.0. RVA 0x7D03F8 to 0x7D1638
  of D2RCore.dll 1.4.0 is its import address table, and the harness source says it "swaps a few USER32 entries in the import tables
  of the game image and D2RCore.dll" (cursor position and button state for clicks). The 1.4.0 integrity watcher (A2: CI-BIN-02)
  treats that as tampering and ends the game. Until the harness stops patching D2RCore's imports, agent checks on 1.4.0 have keys
  only (PostMessage): no clicks, no console commands, no cheats. This lane used Enter (Play), `H` (Hell), Esc, Up, Up, Enter (Save
  and Exit) to get through the smoke.
- **R-HARNESS-2 (confirmed, toolkit regression):** `game_ctl start` waits for the log line "D2R startup complete."; 1.4.0 prints
  "Startup complete in N s. The game is running." instead, so `start` always times out after 120 s on 1.4.0 although the game is up.
- Mod data alone is fine on 1.4.0: same compiled code page sizes for the mod's tables as on 1.3.1 (4924, 18905, 14364, 482, 0, 1144
  bytes), "String table files loaded: 36 of 36 / 19 of 19", no string or table warning. 1.4.0 compiled 168 mod tables where 1.3.1
  reported 167, and built a new base snapshot ("compiler snapshot 3.4.0 ... the D2RLoader version does not match") on its first start.
  The log ends with "Setup checksum: not available ... unavailable=2:map-resource-set" (new 1.4.0 fingerprint block, not an error).
- Start-up time, no plugins, to the menu: 1.3.1 10 s by the harness (R-SMOKE-C2, Slot4), 1.4.0 8.4 s by its own log.
- The 1.4.0 hang of the target install in graphics start-up (A2: CI-BIN-13) did **not** reproduce with mod data only, so it needs
  the plugins (or something of that install): open until R-BLOCK-1 is lifted.
- Evidence: scratch `R\runs\target-2-noplugins\`, `R\runs\target-3-nothing\`, `R\runs\control-2-nothing\`.

### Per-plugin load result

| Plugin | Control (1.3.1, Slot4) | Target (1.4.0, Slot5) |
|---|---|---|
| core-rules, core-events, core-ui, aa-settings-host | loaded, status commands handled | not run: R-BLOCK-1 (trust prompt) |
| 13 companion plugins | loaded, none failed | not run: R-BLOCK-1 |
| test harness (game-wide) | loaded, works | loads, then the loader ends the game (R-HARNESS-1) |

The only 1.4.0 evidence with the PD2R plugins is the target install's own log, read by lane A2 (three companions refuse to load, the
four PD2R plugins load with most engine parts off, then the hang).

## Feature sweep

Control (1.3.1): only the smoke steps were run. Target (1.4.0): not possible. It needs the plugins (R-BLOCK-1) and console commands
and clicks (R-HARNESS-1). Not started on either side as a sweep, so there is no pair to compare.

## Memory differential

Reading is allowed: `OpenProcess` with query and read rights and `ReadProcessMemory` on the 1.4.0 game process returned every page
of the image (no unreadable page). All dumps are read-only snapshots at the main menu, slot game build 3.4.95032.

| Dump (scratch `R\dumps\`) | Loader | Plugins | Image stamp | Image size |
|---|---|---|---|---|
| `131-noplug-menu` | 1.3.1 | none | `0x6ab3782c` | 0x5643000 |
| `131-pd2r-menu` | 1.3.1 | 17 mod plugins + harness | `0x6ab3782c` | 0x5643000 |
| `140-noplug-menu` | 1.4.0 | none | `0x69a774a9` | 0x3E30000 (`.maho`, `.seija`, `.koishi` thunk sections at the end) |

Section layout of the game part is the same in both (`.text` RVA 0x1000, size 0x1CAF000). D2RCore.dll sits at `0xC0DE5000000` in both.

**1.3.1 against 1.4.0, no plugins** (`R\ranges-131-vs-140-noplug.tsv`; executable sections, bytes compared 1:1 at the same RVA):

- **8,511 ranges, 578,518 bytes differ.** By length: 3,838 ranges of 1 to 8 bytes (8,558 B; mostly call or jump displacements to
  moved thunks), 1,067 of 9 to 64 bytes (23,480 B), 3,545 of 65 to 1,024 bytes (360,151 B), 61 above 1 KiB (186,329 B). A2's
  16-byte row count for the same pair: 42,861 of 1,879,808 `.text` rows.
- So 1.4.0 does not only add detours: it carries **rewritten game code**. Largest blocks (RVA, length): 0x644870 17,453;
  0x4AABA0 9,169; 0x4BEA50 8,390; 0x4AE440 8,231; 0x642400 8,154; 0x4B6720 7,777; 0x4C3DC0 5,559; 0x4B2530 5,490; 0x4B0470 5,483.
  Densest 64 KiB regions: 0x4B0000 (64,902 B), 0x4A0000, 0x120000, 0x640000, 0x4C0000, 0xE90000.
- Loader-owned sites (A2's `loader_owned.py`, tables in scratch `R\loader-owned-140.tsv`, `R\loader-owned-131-b95032.tsv`, join
  in `R\owned-diff-131-140.tsv`): 1.3.1 3,444 rows (same as A2's table from game build 93847 but one data slot: **the 1.3.1 image is
  the same on both game builds**); 1.4.0 **3,839 rows, 620 pointers into D2RCore, 595 exports named**: 347 entry jumps (100 direct,
  242 through `.maho`, 5 through `.koishi`), 3,229 redirected call sites, 25 call slots, 25 data slots. New in 1.4.0: 274 call sites,
  11 entry jumps, 5 data slots, 2 call slots; gone: 56 call sites, 4 entry jumps.
- Known addresses: 0x12BB40 lies in a 645-byte rewritten block (0x12BA70); 0x4F2FA0 (server message dispatch) starts a 402-byte
  rewritten block; 0x433D20 is a loader jump in both versions; 0x437460 and the 13 signature sites A2 lists have unchanged first
  16 bytes.
- core-rules address constants (lane B2's `b2-core-rules-rvas.csv`, 68 rows of kind `address`): 62 have the same first 16 bytes
  under both loaders; 6 are loader jumps under both (`CrushingBlowApply`, `ListStatValue`, `SetUnitStat`, `StatCallback`,
  `UnitMaxLife`, `UnitStat`); none starts in a rewritten block. Run `rangestat.py` (scratch) with any other address list.

**1.3.1 without against with the PD2R plugins** (`R\ranges-131-noplug-vs-plugins.tsv`): the 17 mod plugins and the harness change
308 ranges (1,658 bytes) of game code: 137 jumps and 89 calls to trampolines, 82 other byte patches. Of those 226 detour sites,
**12 sit in or within 16 bytes of bytes that 1.4.0 changed** (`R\plugin-sites-131-vs-loader-delta.tsv`): 0x10CE6A, 0x12BBE0,
0x2C1DE1, 0x4518C9, 0x495F51, 0x495F65, 0x4A9520, 0x4ACE80, 0x4BA0F0, 0x4BBAD1, 0x4F2FA0, 0x544C3B. The other 214 land on bytes
that are identical under 1.4.0. Trampolines are outside any module, so the list is per site, not per plugin.

Not done: the 1.4.0 dump with the PD2R plugins loaded (R-BLOCK-1). Noise to ignore: the 1.3.1 no-plugin dump has one jump and one
call into a third-party overlay DLL that was running on the machine.

## d2r-tools plugin set (Slot10/11)

Slot10 and Slot11 hold one d2r-tools plugin each (Cartographer 0.1.0, a work-in-progress build, different in the two slots), not the
released set. Slot11 was run twice with that one plugin and the harness staged out: as is on 1.3.1, then swapped to 1.4.0, then
restored to 1.3.1 (hashes checked), harness put back, lock released. Menu only, no character, saves untouched.

| Step | 1.3.1 | 1.4.0 |
|---|---|---|
| Plugin discovery and load | "Cartographer 0.1.0 ... [global]", 1 plugin loaded | same, no trust prompt (game-wide folder), no ABI refusal |
| Image stamp the plugin sees | `0x6ab3782c` | `0x69a774a9` |
| Parts found by signature | 105 | 104 |
| `LutUpload` / `LutSubmit` | found by signature, hooked | **R-TOOLS-1:** `LutUpload` "its entry bytes are not the recorded ones" -> not hooked, "map Hue and Saturation are off"; `LutSubmit` found, not hooked |
| Game directory the plugin logs | `C:\D2RTestSlots\Slot11\...` | **R-PATH-1:** `F:\D2RTestSlots\Slot11\...`: the slot folder is a junction and 1.4.0 hands out the resolved target path |
| Rest of the plugin log (133 lines) | | identical |
| Reaching the menu | no: "Excel TXT table could not be loaded: SuperUniques.txt" (a row of the plugin's test data names a missing string key) | no: the same error, shown in a "D2RLoader Excel Error" dialog |

The table error is the slot's own state and the same under both loaders, so it is not a loader finding, but it stopped the run
before the menu on both sides. A real d2r-tools comparison needs the released plugin set installed in a slot (next step).
Evidence: scratch `R\runs\tools-control\`, `R\runs\tools-target\`.

## Phase R2 (request `loader140-R2`): PD2R plugins on 1.4.0

R-BLOCK-1 lifted by the owner through the orchestrator: Slot5's loader config has `trusted_mods = ["PD2Resurrected"]` (this lane
did not edit it). Harness still out of Slot5 (R-BLOCK-2): keys only, no clicks, no console, no cheats on 1.4.0.
Before the run Slot5's saves were reset to the pristine test set (copy of the Slot4 backup); the files the earlier no-plugin 1.4.0
session had written are kept in scratch `R\saves-140-noplug\`.

### R2-1 start with the 17 mod plugins (done)

- Menu wait: first session 3 min 16 s (11:27:19 to the join key at 11:30:35). A later session with the same plugins sat at the
  menu for 5 min 20 s (11:49:00 to 11:54:20): process alive and responding, working set 2,465 -> 2,468 MB, no new log line, no
  fault, no watcher stop.
- Per plugin and part, 1.4.0 against the control (1.3.1: every plugin loaded, 367 of 367 engine addresses from the build cache,
  no part off, no FAILED line). On 1.4.0 all four PD2R plugins log "image 0x69a774a9 (expects 0x6ab3782c, MISMATCH: engine parts
  off ...)" and "engine addresses: 361/367 ... (0 from the build cache)": not found `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey`,
  `PathSetTargetXY`; no signature `DamageTypeStepSlot`, `RecordOffsets`.

| Plugin | 1.4.0 state (reason line) |
|---|---|
| core-events | **ON:** nativestats, nativearea, nativeunique, anyamaps (1/1 installed), ormusring (1/1 installed). **OFF, 30 parts**, "game image differs from the one this plugin was built for": nativemaps, nativeopen, cube, open, mapevents, pool, placements, arena, keys, maxlevel, trist, lucion, altar, primes, temple, events, lucionai, rathmaai, rathmalife, dcloneai, uberkey, dclonefort, guardianai, treasurefallen, invaders, invaderart, gheedstore, megademonai; wanderer ("RecordOffsets has no signature") |
| core-rules | ON: merc gear ("found MercEquipServer at 0x472c2d", "MercEquipClient at 0x159f0d", installed). OFF, 13 parts, same reason: skills, arena, items, mercs, cube, stacks, prices, almanac, shrines, loot, sockets, summons; mercai (RecordOffsets). **bosses 0/1 installed: "boss aura pick FAILED (umod 30 table entry is not a loader thunk)"**. Relay reserve 16 blocks, later "released for Cast Triggers" |
| core-ui | ON: split, padbinds, hotkeys, tabtips, affinity, tabs ("add_shared_tabs = 19 from the mod's d2rloader.toml"), monsters remaining ("zone info builder at 0x14751e0"). OFF: pictures, quantity, palette, corrupt, menunames, automap (image); descdam (RecordOffsets). **lock FAILED** ("skipped PlrMsgDispatch: 0 matches ... the server message dispatch: signature or bytes differ") |
| aa-settings-host | "host off: game image differs ..." (its only part) |
| Item Roll Ranges | not loaded: "unsupported D2RCore PE fingerprint; requires the qualified 1.3.1-beta build" |
| Mercenary Drop On Hire | not loaded: "Required mercenary hooks could not be committed." |
| Pyre Stash Search | not loaded: "signature or D2RCore verification failed." |
| Left Click Auras | loaded, "safety-check patch failed at RVA 0x12BB40 / 0x437460 / 0x433D20"; left slot auras, single emanation, live level, controller aura activation, level up in place, takeover in place all off; "move only clicks on" |
| Controller QOL Updates | loaded; "safety-check patch failed at RVA 0x4ACE80", "bytes patch failed at RVA 0x4BA0EF", Guided Arrow packet hook refused, pickup call-site guard mismatch, IdentifyNative "core-hash-mismatch", client transfer, custom-page shortcut and stash feedback off |
| Cast Triggers | loaded and inert: "the unit-stat or weapon-mastery helper has no admitted canonical/Core contract; plugin refused" |
| Buff HUD | loaded; one warning "Blood Golem aura opt-out needs a 3.3 game build (this is 3.4.0)"; resolver ready; reports "D2R build 93847; PluginSDK 0.3.0/ABI 4" |
| Ethereal Item Rules, Progressive Affixes | loaded, active, no problem line |
| Pyre Loot Filter | loaded, 82 rules, "native /filter registration result=0", ready |
| DPS Counter, Potion Counter (the two d2r-tools plugins in the set) | loaded on image `0x69a774a9`, "counter on" at the same RVAs as on 1.3.1 (0x44a9b0; 0x846170, 0x856220) |
| Bind And Summon | loaded, empty log (as on 1.3.1) |

- No refused memory patch at loader level ("no memory patches"); no D2RCore watcher stop in any plugin session.
- Tables: "Compiled 188 tables from TXT: 22 game, 166 mod" (control 189 / 167). No "Custom table ready: d2rloader/core-ui/automap"
  line on 1.4.0 (core-ui automap part is off). String tables loaded, no pool or schema warning.
- Evidence: scratch `R\runs\target-4-plugins\menu\` (logs at the menu) and `...\mod\`, `...\loader\` (after the fault below).

### R2-2 join a Hell town game: prediction B1-01 **confirmed**

| Run | Steps | Result |
|---|---|---|
| R2-JOIN-A | 1.4.0, all plugins, Enter, `H` | **Fault 2 s after the join key.** Every PD2R plugin's crash guard logs "FAULT 0.3.1: 0xc0000005 at 0x34b440 (image +0xfffffffec034b440 ...) tried to execute non-code memory at 0x34b440 (a bad function address)"; core-events adds "plugin +0xd523 ... this plugin is on the stack: likely involved | image stamp 0x69a774a9". Loader crash report "unhandled exception ... EXCEPTION_ACCESS_VIOLATION, RIP 0x34B440" plus a monitor report and a 291 MB dump. The window stayed on the loading screen for about a minute, then the process ended by itself. The save files were not written. |
| R2-JOIN-B | same with `core-maps-off.txt` = `nativestats nativearea ormusring` in the mod's `d2rloader\config` | **Stable.** Log: "leaves out: nativestats nativearea ormusring" (the log calls the file `core-events-off.txt`; the file it reads is `core-maps-off.txt`). 70 s in town, inventory, automap and the pause menu open by keys, Options panel opens, Save and Exit, reload of the same character, Save and Exit again: no fault line, no crash report during play. |
| control | 1.3.1, all plugins (R-SMOKE-C) | no fault |

- 0x34b440 is the right RVA with image base 0: the bytes at RVA 0x34b440 are identical in both images, so the address is fine and
  only the base is missing, as B1-01 says.
- **R2-EXIT-1 (new):** closing the 1.4.0 game with the plugins loaded ends with exit code `0xC0000409` two seconds after "D2R main
  loop ended." and leaves a monitor report "unexpected process exit ... exited without a matching completed shutdown marker". The
  no-plugin 1.4.0 session closed cleanly, and 1.3.1 closes cleanly with the plugins (corrected by #2669: not with Bind And Summon). Not bisected to a plugin. Saves were complete
  (written before the close).
- A monitor session file (about 600 bytes) is present in `d2rloader\crashes` while a 1.4.0 game runs (lane E request 3).
- Evidence: scratch `R\runs\target-4-plugins\crashes\`, `R\runs\target-5-offlist\`. The dump stays in Slot5's `d2rloader\crashes`.

### R2-3 memory differential with plugins on 1.4.0

- 1.4.0 without against with the plugins (`R\ranges-140-noplug-vs-plugins.tsv`, menu): **70 ranges, 352 bytes; 63 detours** (46
  jumps, 17 calls) plus 7 byte patches. On 1.3.1 the same set made 226 detours: 61 sites are hooked under both loaders, **165 are
  only hooked on 1.3.1** (`R\plugin-sites-only131.tsv`), 2 only on 1.4.0. Per site: `R\plugin-sites-140.tsv`.
- **None of the 63 detours installed on 1.4.0 lies in or next to bytes that 1.4.0 changed.** The guards kept the plugins off the 12
  sites listed in phase R1 (two of them are the Controller QOL refusals at 0x4ACE80 and 0x4BA0EF, one is the missing dispatch at
  0x4F2FA0).
- Image identity (reviewer 1 X1): the 1.4.0 image has a real PE header (stamp `0x69a774a9`, SizeOfImage 0x3E30000) with a debug
  directory at RVA 0x20DC850: CodeView record at 0x20E79BC, RSDS GUID `677feeec8f666948837a24aad1cfe4b7`, age 1. The 1.3.1 image has
  the launcher's header (stamp `0x6ab3782c`, no debug directory), but **the same RSDS record sits at the same RVA**: both loaders
  carry the same original game build; only the header and the loader's changes differ.
- Probe bytes: RVA 0x342A50 and 0x34B440 are identical in both images; RVA 0x4F2FA0 holds function code on 1.3.1 and only `CC`
  padding on 1.4.0 (the server message dispatch is gone from that place).
- Signature addresses against the 1.3.1 cache: the plugin logs print only a few "found X at" lines on 1.4.0 and all of them equal
  the 1.3.1 values (0x472c2d, 0x159f0d, 0x546cc0, 0x5e9ba0, 0x44a9b0, 0x846170, 0x856220). The full 361-address list is not exposed
  by a log or a cache file ("0 from the build cache"), so the complete comparison was not possible without a diagnostic build.

### R2-4 config and stash across the first plugin session on 1.4.0 (B3-01, reviewer 2 X1)

- Mod-local `d2rloader.toml`: 1.3.1 layout 2,912 bytes (Slot4). In Slot5 the first 1.4.0 start (phase R1, before any plugin ran)
  rewrote it to 4,450 bytes. **`add_shared_tabs = 19` and `set_materials_limit = 255` stayed as live values** (not commented out), no
  new `.bak` was written, and the file did not change again in the plugin sessions. core-ui logs "stash tabs: add_shared_tabs = 19
  from the mod's d2rloader.toml"; there is **no "add_shared_tabs was" repair line**. So B3-01's stripping did not happen here.
  Copies: `R\runs\t4-pre\`.
- Shared stash file: 26 pages before, **26 pages after** the first 1.4.0 save (with and without plugins) and after the second;
  8 pages hold items before and after. The per-page version word changed `05 00 52 44` -> `06 00 52 44`, size 4,297 -> 4,299.
- Visible tab count in the stash panel: not checked (opening the stash needs a click).

- Second and third 1.4.0 starts with plugins: the mod toml stayed byte-identical (4,450 bytes, time of the first 1.4.0 start).

### R2-5 save round trip 1.4.0 -> 1.3.1 on copies (D-01, R-D1): **confirmed, one-way**

Files saved by Slot5 under 1.4.0 with the plugins (off-list active): character `.d2s` (version word `06 00 52 44`), its `.d2rl`,
shared stash `.d2i` (page version 6). Copied over the same names in Slot4's test save folder, Slot4 started on 1.3.1 (all plugins).

| Run | Slot4 save folder | Result on 1.3.1 |
|---|---|---|
| R2-RT-A | v6 character + v6 stash | **The v6 character is missing from the character list** (the list starts with the next character; the control list starts with it). No log line about it. A red warning mark sits next to Play that the control menu does not show (hover text not read). **No character can enter a game:** picking a difficulty with a v5 character shows the game error screen "Unable to enter game, bad header" and returns to the menu. Loader log, each try: `[ERROR] Shared stash rejected: a page is damaged or its save format is unsupported or disabled for this mod.` then `[WARN] Game error screen: reason=13 (BadHeader) string_id=5375.` |
| R2-RT-B | v6 stash replaced by the v5 original while 1.3.1 sits at the menu | still rejected: the stash result is kept from the start, a restart is needed |
| R2-RT-C | v6 character + v5 stash, fresh start | a v5 character enters Hell, saves and exits normally; the v6 character stays unlisted |

- 1.3.1 changed none of the v6 files (same hashes after the runs); it does not delete or rewrite them.
- So one 1.4.0 session makes the played character invisible to 1.3.1, and the shared stash it saved blocks **every** character
  of that save folder on 1.3.1 until the stash file is put back from a backup.
- Loader save backups exist under `Saved Games\...\D2RLoader Backups\<savepath>\Characters\<name>\<UTC time>\` (`.d2s`, `.d2rl`) and
  `...\Shared Stashes\ModernSharedStashSoftCoreV2\<UTC time>\` (`.d2i`). Slot5 today: one set per Save and Exit under 1.4.0
  (18:05:40Z no-plugin session, 18:33:19Z and 18:35:51Z plugin sessions). The 18:05:40Z set is the only 1.4.0-made copy that
  can still be the pre-conversion v5 state; not opened to check which state a backup holds.
- Evidence: scratch `R\runs\x-131-loads-140-save\` (two loader logs), `R\saves-140-plugins-2\` (the copied files).
  Slot4 test saves restored from the backup afterwards (hashes equal the pristine set).

- Which state a loader backup holds: **the file as it was before that save replaced it.** The 18:05:40Z and 18:33:19Z sets are
  the v5 originals (same hashes as the pristine files), the 18:35:51Z set is the v6 state of the save before. So the first save
  under 1.4.0 leaves a v5 copy of the character and of the stash in the backup folder: that is the way back to 1.3.1.

### R2-6 ABI probes (scratch diagnostic plugins, game-wide, removed after each run)

Probe: one source, no hooks or patches; at load it calls the SDK's `QueryService` (raw id, version 1) and logs the result and
the service's `serviceSize`. Built twice with MSVC: against the pinned SDK (manifest resource `04 00 00 00`) and against upstream
HEAD (`05 00 00 00`). Also lane E's ABI 5 build of the plugin template (`mod-core.dll`). Source and DLLs: scratch `R\abiprobe\`.

| Loader | ABI 4 probe | ABI 5 probe | ABI 5 template build |
|---|---|---|---|
| 1.3.1 (Slot4) | loads | **refused:** "Plugin needs a newer D2RLoader version" / "Plugin ABI 5; this D2RLoader supports up to ABI 4" | refused, same two lines |
| 1.4.0 (Slot5) | loads | **loads** | refused as a game-wide plugin: "Plugin is mod-only" (its own flag, not the ABI) |

Service query results (0 = success, 2 = unknown service), `serviceSize` as reported by the loader:

| Service (id) | 1.3.1, ABI 4 probe | 1.4.0, ABI 4 probe | 1.4.0, ABI 5 probe | struct size in pinned / HEAD SDK |
|---|---|---|---|---|
| Lifecycle (1) | 0, size 56 | 0, **size 72** | 0, size 72 | 56 / 72 |
| Network (6) | 0, size 64 | 0, **size 128** | 0, size 128 | 64 / 128 |
| Widget (12) | 0, size 64 | 0, **size 216** | 0, size 216 | 208 / 216 |
| ChatCommand (22) | 2 | **0, size 32** | 0, size 32 | none / 32 |
| Combat (23) | 2 | **0, size 72** | 0, size 72 | none / 72 |
| Stat (24) | 2 | **0, size 48** | 0, size 48 | none / 48 |
| unassigned id 99 (self-check) | 2 | 2 | 2 | |

- **Answer:** one ABI 4 binary can load on both loaders and still use the new services on 1.4.0. The loader hands services 22,
  23 and 24 and the grown Lifecycle, Network and Widget tables to an ABI 4 plugin; the plugin must check the query result and
  `serviceSize` before each new field (on 1.3.1 the three new ids answer "unknown service"). It needs the newer headers to know
  the structs, with the manifest kept at ABI 4.
- The ids in upstream `services.h` are ChatCommand = 22, Combat = 23, Stat = 24 (the request listed them in another order).
- Side fact: 1.3.1 reports a Widget table of 64 bytes while the pinned SDK's struct is 208 bytes, so the size check is already
  needed today for Widget fields past byte 64.
- The ABI 5 template build as a **mod** plugin on 1.4.0 (one start, removed again; lane E request 6): loads ("mod-core 0.1.0
  [mod]", 15 loaded), same image mismatch line and 361/367 addresses, envguard ok, soundguard, typeids and skills off, "hook on:
  whirlwind hit delay 0x56ac00 counted".
- Evidence: scratch `R\runs\abi-131\`, `R\runs\abi-140\`.

### R2-7 town observations by keys, 1.4.0 (off-list active) against 1.3.1, same character, same town

| Panel (key) | 1.3.1 | 1.4.0 |
|---|---|---|
| Character sheet (C) | opens | opens, every shown value equal (damage, rating, life, mana, resistances, stat points) |
| Skill tree (T) | opens | same tabs, icons and levels |
| Quest log (Q) | opens | opens (not compared in detail) |
| Inventory (I) | potion stacks show their **quantity numbers**; padlock icon at the gold row open | **no quantity numbers** (core-ui part `quantity` is off); padlock icon closed; items and layout otherwise equal |
| Automap (Tab) | map, NPC and stash markers, area and mod info lines top right | same picture and lines (core-ui part `automap` is off: no visible difference in town) |
| Pause menu (Esc) | six rows | same six rows |
| Options | opens on the Video tab | opens on the Video tab; the Gameplay tab with the mod's rows needs a click: not compared. settings-host logs "host off" |
| In the world | a yellow ground effect around the character | **no such effect** (probably the left-click aura companion, whose aura features are off on 1.4.0; not proven) |

Not checked on 1.4.0 because they need a click, a hover or a console line (R-BLOCK-2): stash panel and its tab count, cube,
custom pages, item tooltips and roll ranges, stash search, merc hire, vendor windows, the settings rows, cheat-spawned items,
every `status` console command of the four PD2R plugins, leaving town. A tooling click on Slot5 is refused: "the plugin harness
of slot 5 is not reachable".

### R2-8 TCP/IP host and join across loaders: **blocked**

Not run. Hosting or joining needs the Multiplayer button and the address dialog (clicks and typed text); on 1.4.0 the tooling has
no clicks without the harness plugin, and this lane sends no other input. Open for a human or for a harness that works on 1.4.0.

### Requests of other lanes still open after R2

Blocked by R-BLOCK-2 (console, clicks, cheats on 1.4.0): b1 R-2..R-6 beyond the fault itself, b2 R1-R9 (rule behaviour in
fights), b3 visible stash tabs, c RR-01..08 and c2 RR-C2-01..09 beyond the load lines above, d R-D2/R-D3 (multiplayer), e 1, 2,
4, 5, 7. Not attempted for time: bisect of R2-EXIT-1 to a plugin; full 361-address comparison (needs a diagnostic build).

### R2-1 start with the 17 mod plugins (first notes)

- Log: "The active mod is in trusted_mods. Its plugins and patches load without a check." No dialog.
- "14 plugins loaded; 3 plugins failed; no memory patches." Failed ("The plugin reported that it could not load"): Item Roll Ranges,
  Mercenary Drop On Hire, Pyre Stash Search. Loaded: the four PD2R plugins and ten companions.
- **"Startup complete in 7.32 s."** The main menu is up with all test characters. The graphics hang of the target install
  (CI-BIN-13) did **not** reproduce in the slot with the same plugin set and loader.

## Phase R3 (request `loader140-R3`): bisect of R2-EXIT-1, Slot5 back on 1.3.1

### R3-1 bisect of the `0xC0000409` exit (Slot5, loader 1.4.0, menu only, closed with the tooling's `stop` as in R2)

The other mod plugin DLLs were moved to the backup folder's `staged-out\r3\` for each run and put back after it (17 in the slot
after every run). Five starts, the limit.

| Run | Plugins in the slot | Loaded | Exit | Monitor report | End of the loader log |
|---|---|---|---|---|---|
| a (void) | the four PD2R plugins, **plus the harness plugin**: the new lock had copied it back into the slot | 5 | `0xE0D2C001` during start | "unexpected process exit", "Startup: GameServices (10/13)" | "D2RCore.dll was changed in memory, so D2RLoader stopped the game." (R-HARNESS-1 again; harness moved out, run repeated) |
| a2 | core-events, core-rules, core-ui, settings-host | 4 | **clean** | none | fingerprint table, "Setup checksum: not available ...", "D2R main loop ended." |
| b | the 13 companions | 10, 3 failed | **`0xC0000409`** | "unexpected process exit", "Startup: Frontend (13/13) \| Running", "exited without a matching completed shutdown marker" | same lines, last "D2R main loop ended." |
| c | Bind And Summon, Controller QOL Updates, Buff HUD, Left Click Auras, Cast Triggers, Pyre Loot Filter | 6 | **`0xC0000409`** | same as b | same |
| d | Controller QOL Updates, Left Click Auras, Cast Triggers | 3 | **clean** | none | same, last "D2R main loop ended." |

- **Result:** the PD2R plugins are not the cause. The exit comes from the companion half and, if one plugin alone causes it, that
  plugin is **Bind And Summon, Buff HUD or Pyre Loot Filter**. Not separated further (start limit). A cause that needs two of
  the six together is not excluded.
- The loader log looks the same in clean and failing runs: it ends with "D2R main loop ended." and the process dies about two
  seconds later, so the fault is in unload or process teardown. Only the monitor report and the exit code show it.
- On 1.3.1 the same set closes cleanly (corrected by #2669: Bind And Summon exits 0xC0000409 on 1.3.1 too). Evidence: scratch `R\runs\r3-a`, `r3-a2`, `r3-b`, `r3-c`, `r3-d` (loader log and monitor
  report of each run).
- Side finding for the tooling: `game_slots.py lock` puts the harness plugin back into a slot that lacks it, so on a 1.4.0 slot
  it has to be moved out again after every new lock.

### R3-2 restore of Slot5

- Before the restore the 291 MB dump was moved from Slot5's `d2rloader\crashes` to
  `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1\evidence\`.
- `restore_slot.ps1 -Slot 5` with the game closed and the lock held. Checked afterwards against the backup, all equal:
  `D2RLoader.exe`, `D2RLoader-s5.exe`, `D2RCore.dll`, `d2rloader.mpq` (file version 1.3.1-beta), root `d2rloader.toml`, loader
  config folder (**no `trusted_mods` line any more**: the backed-up config is the 1.3.1 one), mod config, the 17 mod plugins,
  game-wide plugins with `test-harness.dll`, test saves.
- One normal harness start on 1.3.1: "18 plugins loaded; no memory patches", "D2R startup complete.", menu, `core-rules status`
  answered "handled", stopped; saves still equal the backup. Lock released.

## Blockers and next steps

- **R-BLOCK-1 (resolved):** no slot is on 1.4.0 any more. A new 1.4.0 target slot needs the trust line approved by the owner again
  (steps in the slot state block). History: in phase R1 the target slot could not start with the PD2R plugins without one trust decision;
  this lane may not send input to the dialog and its own attempt to write the trust line was refused by the agent permission
  system (not retried). For phase R2 the orchestrator wrote `trusted_mods = ["PD2Resurrected"]` into Slot5's loader config and
  stated the owner's approval; this lane only checked that the line is there. Every player install on 1.4.0 still meets the
  prompt once (R-SMOKE-T1).
- **R-BLOCK-2 (open, toolkit):** R-HARNESS-1 and R-HARNESS-2. A 1.4.0 slot has no clicks, no console and no cheats until the
  harness plugin stops patching D2RCore's import table, and `start` needs the new "Startup complete" line. What this prevented in
  phase R2 is listed under R2-7, R2-8 and "Requests of other lanes still open".

Next steps, in order: (1) make the harness work on 1.4.0 (R-BLOCK-2), then the feature sweep and the lanes' open requests.
(2) Finish R2-EXIT-1: one or two more starts separate Bind And Summon, Buff HUD and Pyre Loot Filter (R3-1). (3) TCP/IP across
loaders (R2-8). (4) d2r-tools released
plugin set in Slot10/11 with working test data.

Scratch tools of this lane (read-only on the game): `memdump.py` (image dump by process id), `memdiff.py` (range list of two dumps),
`rangestat.py` (summary, address list against a range list), `capture.py`, `backup_slot.ps1`, `restore_slot.ps1`.

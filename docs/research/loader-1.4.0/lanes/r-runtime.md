# Lane R: runtime differential (loader 1.3.1 control vs 1.4.0-beta target)

Request `loader140-R1`. Only this lane touches game slots. Audit only: nothing here is a fix.
Run owner (lock name): `loader140-R`. Project `pd2-resurrected`, testing config `C:/D2RTestSlots/modkit-testing-pd2.toml`.
Scratch (range lists, log copies, scripts): session scratchpad, folder `R` (outside every repo).

## Current slot state (keep this block current)

| Slot | Role | Loader now | Lock | Backup of replaced files | Notes |
|---|---|---|---|---|---|
| Slot4 | control | 1.3.1-beta (untouched) | **released** at the end of phase R1 | `C:\D2RTestSlots\backups\loader140-Slot4-1.3.1` (saves, mod plugins, mod loader config) | PD2R build `f819bc7c` installed, all plugins in place, test saves restored from the backup. Any free PD2R slot on 1.3.1 with this build can serve as the control again. |
| Slot5 | target | **1.4.0-beta** (swapped 2026-12-02 10:52: `D2RLoader.exe`, `D2RLoader-s5.exe`, `D2RCore.dll`, `d2rloader.mpq`) | held by `loader140-R` | `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (loader files, loader config and data, saves, mod plugins) | Same PD2R build, the 17 mod plugins in place, loader config migrated by 1.4.0 (`trusted_mods = []`: a start shows the trust prompt). `test-harness.dll` is **out** of the slot's game-wide plugin folder (it ends a 1.4.0 game, R-HARNESS-1); the copy is in the backup folder under `staged-out\`. Saves: copy of Slot4's test saves, played once on 1.4.0 without plugins. |
| Slot11 | d2r-tools control then target (menu only) | **1.3.1-beta again** (was on 1.4.0 for one run, restored with `restore_slot.ps1 -Slot 11 -Loader`, hashes checked) | released | `C:\D2RTestSlots\backups\loader140-Slot11-1.3.1` (loader files, loader config and data, game-wide plugins) | Back in its earlier state, harness in place. No character was loaded, saves untouched. |

State at the end of phase R1 (2026-12-02): no game process running. Slot5 stays locked by `loader140-R` on purpose: it waits for
the owner's trust decision (R-BLOCK-1), and an unlocked slot on 1.4.0 without the harness would break another agent's check. Release
after restoring it: `restore_slot.ps1 -Slot 5`, then `game_slots.py unlock 5 loader140-R` under the PD2R testing config.
To put a slot's test saves back: `restore_slot.ps1 -Slot <N> -Saves` from its backup folder.

Restore commands: see "Restore the target slot" (written before the swap).

## Step log

- 2026-12-02: status read: Slot2-5 all free, no game running. Locked Slot4 and Slot5 (one `--wait 0` attempt each, both won).
- Loader file set determined by hash (below). Backups of both slots made, manifests written, restore script placed in each backup folder.
- One PD2R build installed into both slots, control smoke on Slot4 (pass), Slot5 swapped to 1.4.0.
- Target starts: with plugins (trust prompt, cancelled), mod data + harness (loader ended the game), mod data only (pass).
- Read-only image dumps under both loaders, range lists and site tables written to scratch.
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

## Blockers and next steps

- **R-BLOCK-1 (open, needs the owner):** the target slot cannot start with the PD2R plugins without one trust decision. This lane may
  not send input to the dialog (slot policy), and its attempt to set `trusted_mods = ["PD2Resurrected"]` in Slot5's loader config was
  refused by the agent permission system, so it was not made and is not being worked around. Either the owner clicks "Always allow
  this mod" once in Slot5, or approves that config line for test slots. Until then: no 1.4.0 run with plugins, no feature sweep on
  1.4.0, no plugin-loaded memory diff.
- **R-BLOCK-2 (open, toolkit):** R-HARNESS-1 and R-HARNESS-2. Even with trust given, a 1.4.0 slot has no clicks, no console and no
  cheats until the harness plugin stops patching D2RCore's import table, and `start` needs the new "Startup complete" line.

Next steps, in order: (1) lift R-BLOCK-1, then rerun the smoke on Slot5 with the plugins (keys only) and capture each plugin's log
against scratch `R\runs\control-smoke\`; watch for the graphics hang of CI-BIN-13 and, if it comes, add the plugins one at a time.
(2) Dump the 1.4.0 image with the plugins loaded and run `memdiff.py` against `140-noplug-menu`. (3) Feature sweep on both loaders
once the harness works on 1.4.0. (4) Lane D's runtime requests R-D1 to R-D5. (5) d2r-tools released plugin set in Slot10/11.

Scratch tools of this lane (read-only on the game): `memdump.py` (image dump by process id), `memdiff.py` (range list of two dumps),
`rangestat.py` (summary, address list against a range list), `capture.py`, `backup_slot.ps1`, `restore_slot.ps1`.

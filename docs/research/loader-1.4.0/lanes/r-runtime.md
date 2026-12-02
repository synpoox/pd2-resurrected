# Lane R: runtime differential (loader 1.3.1 control vs 1.4.0-beta target)

Request `loader140-R1`. Only this lane touches game slots. Audit only: nothing here is a fix.
Run owner (lock name): `loader140-R`. Project `pd2-resurrected`, testing config `C:/D2RTestSlots/modkit-testing-pd2.toml`.
Scratch (range lists, log copies, scripts): session scratchpad, folder `R` (outside every repo).

## Current slot state (keep this block current)

| Slot | Role | Loader now | Lock | Backup of replaced files | Notes |
|---|---|---|---|---|---|
| Slot4 | control | 1.3.1-beta (untouched) | held by `loader140-R` | `C:\D2RTestSlots\backups\loader140-Slot4-1.3.1` (saves, mod plugins, mod loader config) | |
| Slot5 | target | **1.4.0-beta** (swapped 2026-12-02 10:52: `D2RLoader.exe`, `D2RLoader-s5.exe`, `D2RCore.dll`, `d2rloader.mpq`) | held by `loader140-R` | `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (loader files, loader config and data, saves, mod plugins) | |

Restore commands: see "Restore the target slot" (written before the swap).

## Step log

- 2026-12-02: status read: Slot2-5 all free, no game running. Locked Slot4 and Slot5 (one `--wait 0` attempt each, both won).
- Loader file set determined by hash (below). Backups of both slots made, manifests written, restore script placed in each backup folder.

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
non-elevated agent: only a normal window close (or the dialog's Cancel) works. Tooling finding for lane E.

### Config migration by 1.4.0 (R-CFG-1)

The first 1.4.0 start rewrote the slot's `d2rloader\config\d2rloader.toml` before the prompt (9,241 -> 14,616 bytes), existing values
kept. New keys seen: `shared_stash_gold_per_tab`, `item_percent_stat_fix`, `relocate_blocked_monster_drops`, `[d2rcore.gold]`
(`pickup_range_percent`, `stationary_pickup`, ...), `drop_mercenary_equipment_on_hire`, `use_shared_gold_for_payments`,
`[d2rcore.shop]`, `[d2rcore.monster_hud]`, `custom_shader_cast_shadows`, `entity_pool_mb`, `ask_before_mod_extensions = true`,
`trusted_mods = []`. The 1.3.1 file is in the backup; the restore script puts it back.

## Feature sweep

pending

## Memory differential

pending

## d2r-tools plugin set (Slot10/11)

not started

## Blockers and next steps

- **R-BLOCK-1 (open, needs the owner):** the target slot cannot start with the PD2R plugins without one trust decision. This lane may
  not send input to the dialog (slot policy), and its attempt to set `trusted_mods = ["PD2Resurrected"]` in Slot5's loader config was
  refused by the agent permission system, so it was not made and is not being worked around. Either the owner clicks "Always allow
  this mod" once in Slot5, or approves that config line for test slots. Until then: no 1.4.0 run with plugins, no feature sweep on
  1.4.0, no plugin-loaded memory diff.

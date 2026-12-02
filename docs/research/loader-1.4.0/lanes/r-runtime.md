# Lane R: runtime differential (loader 1.3.1 control vs 1.4.0-beta target)

Request `loader140-R1`. Only this lane touches game slots. Audit only: nothing here is a fix.
Run owner (lock name): `loader140-R`. Project `pd2-resurrected`, testing config `C:/D2RTestSlots/modkit-testing-pd2.toml`.
Scratch (range lists, log copies, scripts): session scratchpad, folder `R` (outside every repo).

## Current slot state (keep this block current)

| Slot | Role | Loader now | Lock | Backup of replaced files | Notes |
|---|---|---|---|---|---|
| Slot4 | control | 1.3.1-beta (untouched) | held by `loader140-R` | `C:\D2RTestSlots\backups\loader140-Slot4-1.3.1` (saves, mod plugins, mod loader config) | |
| Slot5 | target | 1.3.1-beta (swap not done yet) | held by `loader140-R` | `C:\D2RTestSlots\backups\loader140-Slot5-1.3.1` (loader files, loader config and data, saves, mod plugins) | |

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

pending

## Smoke differential

pending

## Feature sweep

pending

## Memory differential

pending

## d2r-tools plugin set (Slot10/11)

not started

## Blockers and next steps

none yet

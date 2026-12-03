# Updating to D2RLoader 1.4

PD2 Resurrected runs on **any D2RLoader 1.4.x**, prereleases included (1.4.0-beta, 1.4.0, 1.4.2, ...). **1.3.1 and
older are no longer supported**, and neither is 1.5 or later until a release says so. A new 1.4 loader patch usually
needs no new PD2R release.

**Tested** is narrower than **supported**: each release notes the loader builds it was tested on (this one: 1.4.0-beta).
Another 1.4.x patch is accepted, but untested until a release says so. If a loader patch breaks something, the
plugins switch off what they cannot use, write the reason in the loader log, and keep the game running.

## Before you update the mod

1. **Back up your characters**: `Saved Games\Diablo II Resurrected\mods\PD2Resurrected\`.
2. **Update D2RLoader yourself first**, from https://d2rloader.net/. Neither the launcher nor the mod installs or updates
   the loader. Then update PD2 Resurrected (launcher: `Update`; manual: see below).
3. Use launcher 0.2.1 or later. Older launchers keep the previous PD2R release and offer no update until they update
   themselves.

## Saves are one-way

The first time D2RLoader 1.4 saves a character, it rewrites the save, and the shared stash, in its new format.
**D2RLoader 1.3.1 cannot read them afterwards**: a converted shared stash stops every character in the folder from
entering a game on 1.3.1. Keep your backup if you might go back.

## Bundled plugins that changed

- **No longer bundled:** Mercenary Drop On Hire and Item Roll Ranges (D2RLoader 1.4's own options replace them; the
  mod's loader config turns them on).
- **New builds for 1.4:** Bind and Summon (rewritten: it no longer crashes the game on exit), Left Click Auras, Pyre
  Loot Filter, Pyre Stash Search and Controller QOL Updates.

The launcher removes the old files. With a manual install, delete these from
`mods\PD2Resurrected\d2rloader\plugins\` before unpacking, if they are there: `Item Roll Ranges.dll`,
`d2rl-mercenary-drop-on-hire.dll`, `BindAndSummon.dll` and `d2rl-celestialrayone-left-click-auras.dll`. The old
`d2rloader\config\bindandsummon.toml` is no longer used and can be deleted.

## Multiplayer

Everyone in a TCP/IP game needs the **same PD2 Resurrected version and the same D2RLoader version**: when the
loader updates, update everyone before playing together.

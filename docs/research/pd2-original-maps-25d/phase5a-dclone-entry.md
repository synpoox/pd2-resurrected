# 2.5D phase 5A step 1: normal Dclone entry into level 170

Lane note for #2328 (part of #2319), first step only: the Dclone key opens PD2's own layout (level 170, staged by #2321
and #2323). Later lanes trial Rathma/Mendeln, Lucion and the events.

## Root cause (how entry worked before)

- The key `dcma` (`misc.txt` `len` 145, item spell 19) runs `uber_entry.cpp`: `KeyRefusal` needs a placements binding with
  `uber`, and for a `Private` binding a built Cartographer arena (`ArenaReady`). `WarpGroup` then warps the group and
  `PlaceAtArrival` moves them to the arena's `arrival` spot.
- On 145, Cartographer spawns Dclone and four souls from `arenaspots.txt` (`Monster` column). The AI centre
  (`dclone_ai.cpp`), the skeleton waves (`monster_kits.cpp`) and the arrival read the named spots from
  `cartographer.arena.v1`, keyed by `LevelOf("dclone")`.
- Level 170 has no Cartographer arena, so every one of those reads failed there. It also had no spawns: the DS1 objects
  are cleared (#2321) and MonDen is 0.

## Switch

- **Runtime, fail-safe:** `misc.txt` `dcma` `len` stays 145. At load, the core-events part `dclonefort` (`InstallDcloneFort`)
  looks for level 170's DS1 (lvlprest 170's File1). It checks under the loader's `modDirectory` in both mod layouts,
  the same way `property_ids.h` does. `KeyDestination` then sends the key to 170 only when that DS1 is present. When it
  is missing, a `len` of 170 also goes to 145. The part's report line (one line, at startup) says which level the key opens.
- **Binding:** `placements/dclone.cpp` adds `dclonefort` (170, `Source::Vanilla`, uber, no waypoint), with its places.
  `Vanilla` here means a native level from PD2R's own tables with no Cartographer arena. `KeyRefusal` therefore lets it
  through with no code change.
- **One owner per level:** the new `ArenaSpotAt(level, spot)` reads Cartographer for a `Private` binding and the binding's
  placements otherwise. `ArenaSpotOf` is now a wrapper over it, so Lucion and Rathma are unchanged.
- **Spawns:** `DcloneRoom` (in `dclone_ai.cpp`, called from both room-populate paths in `map_events.cpp`, as `RathmaRoom` is)
  spawns each `dclonefort` place that has a monster when its room populates, once per game (`UBDS` bits). It does nothing
  on any other level. No new hook.
- **Re-entry:** a grey portal into a non-`Private` uber level also runs `PlaceAtArrival`. The arenas keep the warp's spot.

## Actors and their one owner

| Actor | 145 (opt-out) | 170 |
|---|---|---|
| Dclone, souls | Cartographer, `arenaspots.txt` | `DcloneRoom` from `placements/dclone.cpp` |
| Arena centre (AI, novas, waves) | Cartographer spot | `dclonefort` `centre` |
| Arrival (key and re-entry) | Cartographer `arrival` (key only) | `dclonefort` `arrival` (key and grey portal) |
| Grey portals, fountain | `placements/uber_entry.cpp` (Harrogath) | same |

`test_each_dclone_level_has_one_placement_owner` checks the split: no `dclone` places, no arenas.txt row for 170, and the
spawner's list equal to the places that have a monster.

## Placements (PD2 evidence)

The fight units are PD2's own DS1 monster presets (`UberDiabloLvl.ds1`, sha256 in `phase0-dclone.md`; Act IV monpreset
rows 29-34 in s14 `MonPreset.txt`). They sit at world subtile (15000 + x, 6500 + y), because 170 keeps PD2 137's offset.
That puts uberdiablonew at (15129, 6548), which is PD2's arena centre from the DLL. There are nine souls: soul1-5 inside
and four more soul2 at the plateau corners. The 145 arena has four. `arrival` (15137, 6522) is the interior floor tile
farthest from any fight unit (tile 27, 4). The plateau's five pillars (DS1 orientation 7) sit at subtiles (15122, 6532),
(15147, 6537), (15112, 6547), (15117, 6567) and (15147, 6567).

The arrival is about 50 subtiles from the warp's spot, past the rooms next to the player, so it finds its room from the
level (Rathma's `LevelRoomAt`), not `RoomAtXY`. Two outer souls, soul5 (tile 21, 4) and soul7 (tile 21, 15), sit on the
west wall and the cliff row. When no free spot is found there, the spawn steps 4, 8 and 12 subtiles toward the centre.

## Opt-out and rollback

A plain install (no overlay) opens 145, exactly as before. With the overlay installed, the word `dclonefort` in
`core-events-off.txt` also keeps the key on 145. The Cartographer arena, its spots and its spawns are untouched, and
`cheat goto 145` still works. Rollback: remove the overlay's `pd2r25d` folders.

## Gaps

- PD2's gold exit portal at Dclone's body is still not ported (`uber_drops.cpp` shortcut). The exit is a town portal, the same as 145.
- Pillar missile blocking is deferred to a visual check. It is the DT1 collision, with no plugin code. Stand at
  (15112, 6540), cast a missile due south at the pillar (15112, 6547), and watch it stop.
- D2R's default warp spot in 170 is untested. If the warp fails, the key reports "nobody reached level 170".

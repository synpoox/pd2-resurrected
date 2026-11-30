---
status: accepted
---

# Native PD2 maps move into core-events; Cartographer steps back

Supersedes the map ownership of [ADR 0006](0006-cartographer-and-core-events.md): Cartographer no longer owns maps.
PD2's own map runtime (item spell 16 opening PD2's native map levels, map stats, area stats, map bosses and drops)
returns as part of core-events, in `plugin/core-events/maps/native_*.cpp`, rebuilt from the removed core-maps code on
signature-found hooks (epic #2353; contracts in `docs/research/pd2-native-maps/phase0-runtime.md`, section 3).

One hook owner per site. The loader cannot hook one address twice, and Cartographer held the item spell dispatchers,
PlayerTick and the other sites the runtime needs, so until its retirement the native parts ran only when
`cartographer.dll` was not loaded. `tools/tests/test_hook_owners.py` holds the site table and fails on a second owner.

Map context is per game (D2R's game counters), never per process, for the multiplayer host. Saved ids stay append-only:
Cartographer's map stats 564-651 still apply through a translation table. ADR 0004's image check holds: on an unknown
PE stamp the parts load, log it and stay off.

The rest of ADR 0006 stands: core-events keeps the map events and ubers.

2026-11-29 (#2367, lane B8): Cartographer is retired. No companion pin, no install flag (`install.ps1 -NoCartographer`
is a no-op, and an old `cartographer.dll` in the mod folder is moved out), no Cartographer header, service or switch:
the native parts always install. The uber arenas are PD2's own native levels (#2369); Diablo Clone's old Cartographer
arena 145 is refused, and his key opens 170. Kept for saves: itemstatcost 371-653, the translation table, the map
items' rows. Cartographer's own table data goes in #2377.

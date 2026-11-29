---
status: accepted
---

# Native PD2 maps move into core-events; Cartographer steps back

Supersedes the map ownership of [ADR 0006](0006-cartographer-and-core-events.md): Cartographer no longer owns maps.
PD2's own map runtime (item spell 16 opening PD2's native map levels, map stats, area stats, map bosses and drops)
returns as part of core-events, in `plugin/core-events/maps/native_*.cpp`, rebuilt from the removed core-maps code on
signature-found hooks (epic #2353; contracts in `docs/research/pd2-native-maps/phase0-runtime.md`, section 3).

One hook owner per site. The loader cannot hook one address twice, and Cartographer holds the item spell dispatchers,
PlayerTick and the other sites the runtime needs, so the native parts run only when `cartographer.dll` is not loaded.
With it loaded every native part logs `native maps: off (Cartographer loaded)` and installs nothing, and the game is
unchanged. `tools/tests/test_hook_owners.py` holds the site table and fails on a second owner. `install.ps1
-NoCartographer` installs without Cartographer for the native lanes' checks.

Map context is per game (D2R's game counters), never per process, for the multiplayer host. Saved ids stay append-only:
Cartographer's map stats 564-651 still apply through a translation table. ADR 0004's image check holds: on an unknown
PE stamp the parts load, log it and stay off.

The rest of ADR 0006 stands: core-events keeps the map events and ubers, and the uber arenas stay on Cartographer until
a later uber lane. Cartographer is retired (pin, install flag, headers) only after the native runtime passes its gate
(lane B8).

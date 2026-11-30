// Placements of one encounter (#947): a private author edits this file only (docs/cartographer/contracts.md).
#include "placements.h"

#include <iterator>

namespace {
using placements::Source;
// Lucion's arena (#2369): level 227, PD2's own Lucion Arena (PD2 188, lucionarena.ds1) as a native level at PD2's offset,
// so these are PD2's world subtiles. Its DS1 placeholder (lesserhydra1) becomes Lucion and LucionControl
// (map_open.cpp). centre: PD2's arena square (0x620d + rand 44, 0x17cb + rand 44) about it, and its spawner corners
// (0x622d/0x6217 by 0x17eb/0x17d5); temple-portal: his death portal (0x6221, 0x17df). No `arrival`: D2R's default spawn.
// The Temple of the Triune (#2456): level 228, PD2's own Lucion Vault (PD2 189, lucionvault.ds1); its chests and altar
// stand at the DS1's spots (map_open.cpp's TempleSpots).
const placements::Binding bindings[] = {
	{"lucion", 227, 227, Source::Vanilla, true, false},
	{"temple", 228, 228, Source::Vanilla, false, false},
};
const placements::Place places[] = {
	{"lucion", "centre", 25123, 6113, 0, 0, 0},
	{"lucion", "temple-portal", 25121, 6111, 0, 0, 0},
};
const placements::Reg reg(bindings, std::size(bindings), places, std::size(places));
}  // namespace

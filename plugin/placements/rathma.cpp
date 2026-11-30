// Placements of one encounter (#947): a private author edits this file only (docs/cartographer/contracts.md).
#include "placements.h"

#include <iterator>

namespace {
using placements::Source;
// Rathma's three levels (#2369): 224-226, PD2's own Necropolis Jungle, Swamp and Void (PD2 161-163, necropolis_2/1/3.ds1)
// as native levels at PD2's offsets, so these are PD2's world subtiles from 0x1036fef0 (port #525). Per level: portal0..
// (the in-level ghostly portal; the third level picks one of its three), marker (where it takes the group; the tier-0
// re-entry spot), next (the portal to the next level: PD2's death portal at the boss, 0x103767d0 and 0x10376760),
// boss0/boss1 (arg: merged monstats class, 950 RathmaBone, 951 RathmaPoison, 952 BoneClone, 953 PoisonClone) and arena
// (the 80 x 80 subtiles about it). No `arrival`: the key's warp keeps D2R's default spawn, as PD2's act spawn spot.
const placements::Binding bindings[] = {
	{"rathma1", 224, 224, Source::Vanilla, true, true},
	{"rathma2", 225, 225, Source::Vanilla, false, true},
	{"rathma3", 226, 226, Source::Vanilla, false, true},
};
const placements::Place places[] = {
	{"rathma1", "portal0", 18530, 13885, 0, 0, 0},
	{"rathma1", "marker", 18283, 13779, 0, 0, 0},
	{"rathma1", "next", 18284, 13759, 0, 0, 0},
	{"rathma1", "boss0", 18284, 13759, 0, 0, 951},
	{"rathma1", "arena", 18284, 13759, 0, 0, 0},
	{"rathma2", "portal0", 18570, 14885, 0, 0, 0},
	{"rathma2", "marker", 18391, 14689, 0, 0, 0},
	{"rathma2", "next", 18387, 14667, 0, 0, 0},
	{"rathma2", "boss0", 18387, 14667, 0, 0, 950},
	{"rathma2", "arena", 18387, 14667, 0, 0, 0},
	{"rathma3", "portal0", 20401, 5520, 0, 0, 0},
	{"rathma3", "portal1", 20464, 5404, 0, 0, 0},
	{"rathma3", "portal2", 20630, 5449, 0, 0, 0},
	{"rathma3", "marker", 20120, 5145, 0, 0, 0},
	{"rathma3", "boss0", 20119, 5123, 0, 0, 953},
	{"rathma3", "boss1", 20125, 5123, 0, 0, 952},
	{"rathma3", "arena", 20122, 5123, 0, 0, 0},
};
const placements::Reg reg(bindings, std::size(bindings), places, std::size(places));
}  // namespace

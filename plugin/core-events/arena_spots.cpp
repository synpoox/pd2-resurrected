// Named spots of the uber arenas (arena_spots.h): each level's placements (plugin/placements). Cartographer's arena
// service is retired (#2367), so a Private level has none.
#include "arena_spots.h"

#include <cstdio>

auto InstallArenaSpots(const D2RL::PluginContext* context, char* report, size_t size) noexcept -> int {
	std::snprintf(report, size, "arena spots from the placements");
	return context != nullptr ? 1 : 0;
}

auto ArenaSpotAt(int32_t level, const char* spot, placements::Spot* out) noexcept -> bool {
	const placements::Binding* bound = placements::BindingAt(level);
	const placements::Place* p = bound != nullptr ? placements::Find(bound->encounter, spot) : nullptr;
	if (p != nullptr) {
		*out = {p->x, p->y};
	}
	return p != nullptr;
}

auto ArenaSpotOf(const char* encounter, const char* spot, placements::Spot* out) noexcept -> bool {
	return ArenaSpotAt(placements::LevelOf(encounter), spot, out);
}

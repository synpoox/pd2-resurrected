// Map boss loot follows the map tier (#1423): the treasure classes a map boss rolls, by the open map's tier.
// No engine types: tests/map_boss_tier_check.cpp checks it on the host.
#pragma once

#include <cstddef>
#include <cstring>

namespace pd2::mapboss {

constexpr int Tiers = 3;     // the swapped classes: Map Boss T1-T3
constexpr int MapTiers = 5;  // PD2 s14's map tiers (misc.txt type t1m-t5m, #2383)
// treasureclassex rows: a boss's TC cell names one of these (superuniques.txt TC, TC(N), TC(H) Desecrated: plain; TC(H): Blood)
constexpr const char* TcName[2][Tiers] = {{"Map Boss T1", "Map Boss T2", "Map Boss T3"},
                                          {"Map Boss T1 Blood", "Map Boss T2 Blood", "Map Boss T3 Blood"}};

// The class a `configured` boss TC (a TcName) is rolled as in a map of PD2 tier `tier` (1-5). Tiers 4 and 5 roll T3's:
// PD2's Map Boss T4 has T3's rows and no Blood variant, and their own bosses name their own classes. Any other name, or a
// tier outside 1-5: nullptr.
constexpr auto TcForTier(const char* configured, int tier) noexcept -> const char* {
	if (configured == nullptr || tier < 1 || tier > MapTiers) {
		return nullptr;
	}
	tier = tier > Tiers ? Tiers : tier;
	for (const auto& family : TcName) {
		for (const char* name : family) {
			if (std::strcmp(name, configured) == 0) {
				return &family == &TcName[0] ? TcName[0][tier - 1] : TcName[1][tier - 1];
			}
		}
	}
	return nullptr;
}

}  // namespace pd2::mapboss

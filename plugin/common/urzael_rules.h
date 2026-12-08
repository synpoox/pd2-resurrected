// core-events: Urzael's think decisions (#3080), ported from PD2's BaalMinion think, its branch for hcIdx 0x3e4
// (westmarchMapBoss): ProjectDiablo.dll 0x10358110 (pinned build e7eec256; 0x103580a0 in the legacy 2ff6c327
// analysis, the same code).
// Pure so tests/urzael_rules_check.cpp can pin it; plugin/core-events/maps/megademon_ai.cpp acts on it.
#pragma once

#include <cstdint>

namespace pd2::urzael {

// Skill1-4 are the monstats slots (BruteFireSlam, BruteMoltenBoulder, BruteVigor, BruteShockWave).
enum class Act { Skill1, Skill2, Skill3, Skill4, Approach };

struct Step {
	Act act;
	int32_t cooldown;  // stat 446 (mon_cooldown1) after the think
	bool delay;        // aidel after the cast (Skill4 only)
};

// life: percent (D2Common 11027); cooldown: stat 446; distance: the tick's, in subtiles; aip6/aip7: the Hell column,
// unsigned. `roll` is called only where PD2 rolls (0x103a18f0(100) on the unit's seed).
template <class Roll>
constexpr auto Decide(int32_t life, int32_t cooldown, bool target, bool melee, int32_t distance, int32_t aip6,
                      int32_t aip7, Roll roll) noexcept -> Step {
	if (life < 76) {
		if (cooldown < 1) {
			return {Act::Skill3, 1, false};
		}
		if (cooldown < 10) {
			if (!target || !melee) {
				return {Act::Approach, cooldown + 1, false};
			}
			return {Act::Skill4, 10, true};  // PD2 writes cooldown + 1, then 10
		}
	}
	if (distance > 34) {
		return {Act::Approach, cooldown, false};
	}
	const int32_t r = roll();
	if (r <= aip6) {
		return {Act::Skill1, cooldown, false};
	}
	if (r > aip6 + aip7) {
		return {Act::Approach, cooldown, false};
	}
	return {Act::Skill2, cooldown, false};
}

}  // namespace pd2::urzael

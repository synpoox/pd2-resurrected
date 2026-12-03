// Warlord of Blood think decisions (#2295), ported from PD2 0x1035a930 (S14 ProjectDiablo.dll, Warlord branch).
// Pure so tests/warlord_rules_check.cpp can pin them; plugin/core-events/maps/warlord_ai.cpp acts on them.
// Distances are squared subtile distances; INT_MAX when no player is in the level, as in PD2.
#pragma once

#include <cmath>
#include <cstdint>

namespace pd2::warlord {

// What one think does before combat: PD2 checks these in this order.
enum class Phase { Return, EnterArena, Blink, Combat, Hold };

constexpr auto PhaseOf(int32_t blinks, int32_t phase, int32_t targetCentre, int32_t bossCentre) noexcept -> Phase {
	if (blinks > 3) {
		return Phase::Return;  // immunity off, params cleared, Skill2 at the point
	}
	if (targetCentre > 700 && phase < 1) {
		return Phase::EnterArena;  // immunity on, phase 1, Blink to the point
	}
	if (bossCentre > 650 && phase < 1) {
		return Phase::Blink;
	}
	if (phase != 1) {
		return Phase::Combat;
	}
	return bossCentre > 400 ? Phase::Blink : Phase::Hold;  // Hold: idle, aidel, immunity off once the target is back
}

// Combat actions: Skill1-5 are the monstats slots (MonCharge, UberTalicWhirlwind, UberTalicBlaze, Bash, Blink).
enum class Act { Skill1, Skill2, Skill3, Skill4, Skill5, Swing, Walk };

// roll() is PD2's rand() % 100; it is drawn once per band, so a fall-through rolls again.
template <class Roll>
constexpr auto CombatAct(int32_t distance, bool melee, Roll&& roll) noexcept -> Act {
	if (distance > 600) {
		const int32_t r = roll();
		if (r < 50) {
			return Act::Skill1;
		}
		if (r < 80) {
			return Act::Skill5;
		}
	}
	if (distance > 400) {
		const int32_t r = roll();
		if (r < 40) {
			return Act::Skill1;
		}
		if (r < 80) {
			return Act::Skill2;
		}
	}
	const int32_t r = roll();
	if (r < 20) {
		return melee ? Act::Skill4 : Act::Skill2;
	}
	if (r < 45) {
		return Act::Skill2;
	}
	if (r < 50) {
		return Act::Skill1;
	}
	if (r < 60) {
		return Act::Skill3;
	}
	return r < 80 && melee ? Act::Swing : Act::Walk;
}

// PD2 0x1037d860: the point `step` subtiles from (bx, by) towards (cx, cy), truncated; the boss's own spot at length 0.
inline auto StepTowards(int32_t bx, int32_t by, int32_t cx, int32_t cy, int32_t step, int32_t* x, int32_t* y) noexcept -> void {
	const double length = std::sqrt(static_cast<double>(cx - bx) * (cx - bx) + static_cast<double>(cy - by) * (cy - by));
	*x = length != 0 ? static_cast<int32_t>((cx - bx) * static_cast<double>(step) / length + bx) : bx;
	*y = length != 0 ? static_cast<int32_t>((cy - by) * static_cast<double>(step) / length + by) : by;
}

}  // namespace pd2::warlord

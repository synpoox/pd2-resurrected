// Host self-check of plugin/common/warlord_rules.h (#2295): PD2 0x1035a930's phase order, combat rolls and return step.
//   cmake -S plugin -B plugin/build-checks -A x64 && cmake --build plugin/build-checks --config Release --target warlord_rules_check
#include "warlord_rules.h"

#include <climits>
#include <cstdio>
#include <initializer_list>

namespace pw = pd2::warlord;
using pw::Act;
using pw::Phase;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

// Plays the given rolls in order and reports whether all of them, and no more, were drawn.
static auto Combat(int32_t distance, bool melee, std::initializer_list<int32_t> rolls, Act want) -> bool {
	const int32_t* next = rolls.begin();
	bool over = false;
	const Act got = pw::CombatAct(distance, melee, [&] {
		if (next == rolls.end()) {
			over = true;
			return 0;
		}
		return *next++;
	});
	return got == want && !over && next == rolls.end();
}

int main() {
	CHECK("four blinks return first, even in phase 1", pw::PhaseOf(4, 1, 100, 100) == Phase::Return);
	CHECK("three blinks do not return", pw::PhaseOf(3, 0, 100, 100) == Phase::Combat);
	CHECK("no player (INT_MAX) in phase 0 enters the arena", pw::PhaseOf(0, 0, INT_MAX, 0) == Phase::EnterArena);
	CHECK("target past 700 in phase 0 enters the arena", pw::PhaseOf(0, 0, 701, 0) == Phase::EnterArena);
	CHECK("target at 700 does not", pw::PhaseOf(0, 0, 700, 0) == Phase::Combat);
	CHECK("phase 0, boss past 650: blink", pw::PhaseOf(0, 0, 0, 651) == Phase::Blink);
	CHECK("phase 0, boss at 650: combat", pw::PhaseOf(0, 0, 0, 650) == Phase::Combat);
	CHECK("phase 1, boss past 400: blink", pw::PhaseOf(0, 1, INT_MAX, 401) == Phase::Blink);
	CHECK("phase 1, boss within 400: hold", pw::PhaseOf(0, 1, INT_MAX, 400) == Phase::Hold);
	CHECK("phase 1 never enters combat", pw::PhaseOf(0, 1, 0, 0) == Phase::Hold);
	CHECK("other phase values fight", pw::PhaseOf(0, 2, 0, 0) == Phase::Combat);

	CHECK("past 600: r 49 charges", Combat(601, false, {49}, Act::Skill1));
	CHECK("past 600: r 79 blinks", Combat(601, false, {79}, Act::Skill5));
	CHECK("past 600: r 80 rolls again, r 39 charges", Combat(601, false, {80, 39}, Act::Skill1));
	CHECK("past 600: r 80, r 79 whirlwinds", Combat(601, false, {80, 79}, Act::Skill2));
	CHECK("past 600: r 80, r 80, then the last roll", Combat(601, true, {80, 80, 19}, Act::Skill4));
	CHECK("at 600 the 400 band rolls first", Combat(600, false, {39}, Act::Skill1));
	CHECK("at 400 only the last roll", Combat(400, false, {39}, Act::Skill2));
	CHECK("r 19 out of melee whirlwinds", Combat(0, false, {19}, Act::Skill2));
	CHECK("r 44 whirlwinds", Combat(0, true, {44}, Act::Skill2));
	CHECK("r 45-49 charges", Combat(0, true, {45}, Act::Skill1) && Combat(0, true, {49}, Act::Skill1));
	CHECK("r 50-59 casts Blaze", Combat(0, true, {50}, Act::Skill3) && Combat(0, false, {59}, Act::Skill3));
	CHECK("r 60-79 swings in melee", Combat(0, true, {60}, Act::Swing) && Combat(0, true, {79}, Act::Swing));
	CHECK("r 60 out of melee walks", Combat(0, false, {60}, Act::Walk));
	CHECK("r 80 walks even in melee", Combat(0, true, {80}, Act::Walk));
	CHECK("no player (INT_MAX) uses the 600 band", Combat(INT_MAX, false, {0}, Act::Skill1));

	int32_t x = 0, y = 0;
	pw::StepTowards(0, 0, 30, 40, 20, &x, &y);
	CHECK("20 along a 3-4-5 line", x == 12 && y == 16);
	pw::StepTowards(100, 50, 0, 50, 20, &x, &y);
	CHECK("towards smaller coords", x == 80 && y == 50);
	pw::StepTowards(0, 0, 10, 10, 20, &x, &y);
	CHECK("truncates 14.14", x == 14 && y == 14);
	pw::StepTowards(10, 10, 0, 0, 20, &x, &y);
	CHECK("truncates towards zero, past the target", x == -4 && y == -4);

	std::printf("\n%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

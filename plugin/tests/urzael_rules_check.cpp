// Host self-check of plugin/common/urzael_rules.h (#3080): PD2 0x10358110's Urzael branch.
//   cmake -S plugin -B plugin/build-checks -A x64 && cmake --build plugin/build-checks --config Release --target urzael_rules_check
#include "urzael_rules.h"

#include <cstdio>

namespace pu = pd2::urzael;
using pu::Act;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

// Urzael's Hell aip6 and aip7 (monstats westmarchMapBoss)
constexpr int32_t Aip6 = 35, Aip7 = 35;

// One think with a fixed roll; `rolled` tells whether PD2 would have rolled.
static auto Run(int32_t life, int32_t cd, bool target, bool melee, int32_t distance, int32_t r, bool* rolled = nullptr) -> pu::Step {
	bool drew = false;
	const pu::Step s = pu::Decide(life, cd, target, melee, distance, Aip6, Aip7, [&] {
		drew = true;
		return r;
	});
	if (rolled != nullptr) {
		*rolled = drew;
	}
	return s;
}

static auto Is(const pu::Step& s, Act act, int32_t cd, bool delay = false) -> bool {
	return s.act == act && s.cooldown == cd && s.delay == delay;
}

int main() {
	bool rolled = true;
	CHECK("full life, in range, r 0: FireSlam", Is(Run(100, 0, true, true, 5, 0), Act::Skill1, 0));
	CHECK("r = aip6: FireSlam", Is(Run(100, 0, true, false, 5, 35), Act::Skill1, 0));
	CHECK("r = aip6 + 1: MoltenBoulder", Is(Run(100, 0, true, false, 5, 36), Act::Skill2, 0));
	CHECK("r = aip6 + aip7: MoltenBoulder", Is(Run(100, 0, true, false, 5, 70), Act::Skill2, 0));
	CHECK("r past aip6 + aip7: approach", Is(Run(100, 0, true, true, 5, 71), Act::Approach, 0));
	CHECK("distance 34 still rolls", Is(Run(100, 0, true, false, 34, 0), Act::Skill1, 0));
	CHECK("distance 35: approach without a roll", Is(Run(100, 0, true, false, 35, 0, &rolled), Act::Approach, 0) && !rolled);
	CHECK("life 76: no Vigor", Is(Run(76, 0, true, true, 5, 99), Act::Approach, 0));
	CHECK("life 75, cooldown 0: Vigor, cooldown 1, no roll", Is(Run(75, 0, true, true, 50, 0, &rolled), Act::Skill3, 1) && !rolled);
	CHECK("Vigor even without a target", Is(Run(10, 0, false, false, 0, 0), Act::Skill3, 1));
	CHECK("cooldown 1 in melee: ShockWave, cooldown 10, aidel", Is(Run(50, 1, true, true, 2, 0, &rolled), Act::Skill4, 10, true) && !rolled);
	CHECK("cooldown 1 out of melee: approach, cooldown 2", Is(Run(50, 1, true, false, 2, 0), Act::Approach, 2));
	CHECK("cooldown 9 out of melee: approach, cooldown 10", Is(Run(50, 9, true, false, 2, 0), Act::Approach, 10));
	CHECK("no target counts the window down too", Is(Run(50, 3, false, true, 2, 0), Act::Approach, 4));
	CHECK("cooldown 10: the rolls again", Is(Run(50, 10, true, true, 5, 40), Act::Skill2, 10));
	CHECK("cooldown 10, far: approach", Is(Run(50, 10, true, true, 40, 0), Act::Approach, 10));
	CHECK("full life keeps a spent cooldown", Is(Run(100, 10, true, true, 5, 0), Act::Skill1, 10));
	std::printf("%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

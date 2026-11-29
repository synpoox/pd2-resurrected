// Host self-check of core-events/maps/native_area.h (#2363): the boss swap, the multi-level table and PD2's scaling.
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target native_area_check
#include "maps/native_area.h"

#include <cstdio>

using namespace native_area;

namespace native_map {
constexpr auto IsNativeMapLevel(int32_t level) noexcept -> bool {
	return level >= 171 && level <= 223;  // native_map.h's block (it has engine types)
}
}  // namespace native_map

int main() {
	int fail = 0;
	const auto check = [&](const char* name, bool ok) { std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name); fail += ok ? 0 : 1; };

	check("the Cistern's placeholder is lernaeanhydra2", SwapOf(Swaps, 171, PlaceholderA) == 1043);
	check("River of Blood's second placeholder is griswoldmap", SwapOf(Swaps, 176, PlaceholderB) == 770);
	check("Fallen Gardens drops dcloneskmage_pois", SwapOf(Swaps, 204, 908) == Drop);
	check("a placeholder elsewhere stays", SwapOf(Swaps, 109, PlaceholderA) == 0);
	check("the Imperial Boss Map's monhydra1", SwapOf(ImperialSwaps, ImperialBossRoom, PlaceholderMon) == 1181);
	check("the Cistern's Hydra is an extra boss", IsExtraBoss(1043) && IsMapBoss(1043));
	check("lernaeanhydra1 is an extra boss only", IsExtraBoss(LernaeanHydra1) && !IsMapBoss(LernaeanHydra1));
	check("Zhar's Sanctum has three more levels", OtherLevels(197) != nullptr && OtherLevels(197)[2] == 200);
	check("a one-level map has none", OtherLevels(171) == nullptr);
	check("density +50%", Scaled(1000, Plus(50)) == 1500);
	check("unique packs +100% truncate", Scaled(5, Plus(100)) == 10 && Scaled(5, Plus(30)) == 6);
	check("fortify 50% of the density", Scaled(1000, 50 / 100.0f) == 500);

	bool inBlock = true;
	for (const Swap& s : Swaps) {
		inBlock = inBlock && native_map::IsNativeMapLevel(s.level);
	}
	for (const MultiLevel& m : MultiLevels) {
		inBlock = inBlock && native_map::IsNativeMapLevel(m.entry);
		for (const int16_t l : m.more) {
			inBlock = inBlock && (l == 0 || native_map::IsNativeMapLevel(l));
		}
	}
	for (const int16_t l : ExtraDropLevels) {
		inBlock = inBlock && native_map::IsNativeMapLevel(l);
	}
	check("every level is in the native block", inBlock);

	std::printf("%s\n", fail == 0 ? "native_area_check: all passed" : "native_area_check: FAILED");
	return fail == 0 ? 0 : 1;
}

#include "../item_rules.h"
#include "../lan_progress.h"
#include "registry.h"

#include <cstdio>

namespace {
bool g_monsters = false;
bool g_deaths = false;
uint64_t g_nativeDeath = 0;

void PlayerDeath(d2r::Game* game, d2r::Unit* player, d2r::Unit* killer) noexcept {
	pd2::lan::RecordPlayerDeath(game, player);
	reinterpret_cast<void (*)(d2r::Game*, d2r::Unit*, d2r::Unit*) noexcept>(g_nativeDeath)(game, player, killer);
}

auto InstallCombatStatistics(const D2RL::PluginContext* context, char* report, size_t size) noexcept -> bool {
	using namespace d2r::sig;
	const auto ok = sigscan::State::Ok;
	if (FindUnit.state == ok && GameKey.state == ok && GameById.state == ok) {
		if (MissileOwner.state == ok && GameCounter.state == ok && UnitStat.state == ok)
			g_monsters = pd2::lan::RegisterMonsterKills(context);
		// 93847 PlrModes commits real deaths after form-specific checks here. SDK resurrection omits hardcore deaths.
		g_deaths = RedirectCall(context, "4C 8B C5 48 8B D7 48 8B CE E8 ?? ?? ?? ?? 45 33 C0 48 8B D7 48 8B CE E8 ?? ?? ?? ?? 48 8B CF E8 ?? ?? ?? ?? BA 08 00 00 00",
		                        9, reinterpret_cast<uint64_t>(&PlayerDeath), &g_nativeDeath);
	}
	std::snprintf(report, size, "monster kills %s, player deaths %s", g_monsters ? "on" : "off", g_deaths ? "on" : "off");
	return g_monsters && g_deaths;
}
}  // namespace

namespace pd2::lan {
auto MonsterKillsAvailable() noexcept -> bool { return g_monsters; }
auto PlayerDeathsAvailable() noexcept -> bool { return g_deaths; }
}

PD2R_RULE(InstallCombatStatistics, 500)

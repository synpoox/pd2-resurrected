// S14 ProjectDiablo.dll 0x10373210 gates the player kill award on PlayerData+0x264.
// Its xp save section writes this byte at 0x1039dedc. Use a character-saved base
// stat so Loader carries it with the same character through SP and TCP/IP saves.
#include "chat_commands.h"
#include "item_rules.h"

#include <D2RLPlugin/stats.h>

namespace {

constexpr uint32_t NoExpStat = 654;
const D2RL::PluginContext* g_context = nullptr;
const D2RL::StatService* g_stats = nullptr;
uint64_t g_type = 0;
bool g_available = false;

auto Read(d2r::Unit* player, int32_t& value) noexcept -> bool {
	return g_stats->readUnitStat(g_context, player, NoExpStat, 0, D2RL::Stats::ValueKind::Base, &value) ==
		   D2RL::Stats::Result::Success;
}

// No SDK pre-award callback exists. The shared 95032 kill-XP award rejects
// nonplayers before changing last XP, total XP or level. Preserve its native
// type decision and use the same exit for a player who disabled XP.
auto AwardType(d2r::Unit* player) noexcept -> int32_t {
	const auto type = reinterpret_cast<int32_t (*)(d2r::Unit*) noexcept>(g_type)(player);
	int32_t disabled = 0;
	return type == 0 && Read(player, disabled) && disabled ? 1 : type;
}

}  // namespace

auto InstallNoExp(const D2RL::PluginContext* context) noexcept -> bool {
	if (context->QueryService(&g_stats) != D2RL::ServiceQueryResult::Success ||
		!D2RL::HasStatServiceField(g_stats, D2RL::StatServiceRequiredSize)) return false;
	g_context = context;
	g_available = RedirectCall(context,
		"4c 8b f1 41 8b f9 48 8b ca 45 8b f8 48 8b ea e8 ?? ?? ?? ?? 85 c0 0f 85 ?? ?? ?? ?? 48 89 9c 24 a0 00 00 00 8d 50 0d",
		15, reinterpret_cast<uint64_t>(&AwardType), &g_type);
	return g_available;
}

auto ToggleNoExp(d2r::Unit* player) noexcept -> const char* {
	int32_t disabled = 0;
	if (!g_available || !Read(player, disabled) ||
		g_stats->setUnitStat(g_context, player, NoExpStat, 0, disabled ? 0 : 1) != D2RL::Stats::Result::Success)
		return "Experience toggle is unavailable.";
	return disabled ? "Your character gains experience again." : "Your character no longer gains experience.";
}

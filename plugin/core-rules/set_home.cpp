// The SDK's LocalPlayerReady arrives after initial town placement. Keep the existing
// save-read hook for placement only. Commands resolve the current game independently.
#include "chat_commands.h"

#include "pd2_engine.h"
#include "player_persistence.h"
#include "set_home.h"
#include "sig_hook.h"

#include <cstdio>
#include <cstring>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;
namespace home = pd2::sethome;
namespace store = pd2::persistence;

auto ReachedAct(Game* game, Unit* player, int act) noexcept -> bool {
	using namespace d2r::rva;
	const int quest = home::ReachedQuest(act - 1);
	if (quest == -1) {
		return true;
	}
	if (d2r::sig::UnitPlayerData.state != sigscan::State::Ok || d2r::sig::QuestFlag.state != sigscan::State::Ok) {
		return false;
	}
	const uint8_t difficulty = At<uint8_t>(game, GameDifficulty);
	const uint8_t* data = d2r::Engine<const uint8_t* (*)(Unit*) noexcept>(d2r::sig::UnitPlayerData)(player);
	void* quests = quest >= 0 && difficulty < 3 && data != nullptr ? At<void*>(data, PlayerQuests + difficulty * 8) : nullptr;
	return quests != nullptr && d2r::Engine<int32_t (*)(void*, int32_t, int32_t) noexcept>(d2r::sig::QuestFlag)(quests, quest, 0) != 0;
}

// In a player-hosted game, the host loads before any guests can join. A loaded
// peer in this list means the incoming save belongs to a guest.
auto FirstPlayer(Game* game, void* joining) noexcept -> bool {
	using namespace d2r::rva;
	const auto clientUnit = d2r::Engine<Unit* (*)(void*, int32_t) noexcept>(d2r::sig::ClientUnit);
	for (auto* client = At<void*>(game, GameClients); client != nullptr; client = At<void*>(client, ClientNext)) {
		if (client != joining && clientUnit(client, 0) != nullptr) {
			return false;
		}
	}
	return true;
}

// 93847 0x41df40 (game, client, name, player out): reads the joining character's save and sets the client's act from it.
using SaveReadFn = uint64_t (*)(Game*, void*, void*, Unit**) noexcept;
SaveReadFn g_saveRead = nullptr;

auto SaveRead(Game* game, void* client, void* a3, Unit** player) noexcept -> uint64_t {
	const uint64_t result = g_saveRead(game, client, a3, player);
	if (static_cast<uint32_t>(result) == 0 && client != nullptr && player != nullptr && *player != nullptr) {
		char name[16] {};
		std::memcpy(name, static_cast<const char*>(client) + d2r::rva::ClientName, sizeof(name) - 1);
		store::HomeIdentity identity {};
		const int act = store::ResolveHomeIdentity(name, FirstPlayer(game, client), identity) ? store::ReadHome(identity) : 0;
		if (act > 0 && ReachedAct(game, *player, act)) {
			auto* c = static_cast<uint8_t*>(client);
			c[d2r::rva::ClientPrevAct] = c[d2r::rva::ClientAct];  // as SetAct 0x4860c0
			c[d2r::rva::ClientAct] = static_cast<uint8_t>(act - 1);
		}
	}
	return result;
}

}  // namespace

sigscan::Entry* const SetHomePlacementUses[3] = {
    &d2r::sig::ClientUnit, &d2r::sig::QuestFlag, &d2r::sig::UnitPlayerData};

auto ValidateHomeCommand(Game* game, Unit* player, int act) noexcept -> const char* {
	if (act == home::Invalid) {
		return home::BadArgument;
	}
	return act > 0 && !ReachedAct(game, player, act) ? home::NoAccess : nullptr;
}

void InstallSetHomePlacement(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept {
	// mov rax,rsp / mov [rax+8],rbx / mov [rax+0x10],rbp / push rsi / push rdi / push r14
	static constexpr uint8_t SaveReadEntry[] = {0x48, 0x8b, 0xc4, 0x48, 0x89, 0x58, 0x08, 0x48,
	                                            0x89, 0x68, 0x10, 0x56, 0x57, 0x41, 0x56};
	const bool installed = sigscan::HookBySignature(context, "SaveRead",
	                                "48 8b c4 48 89 58 08 48 89 68 10 56 57 41 56 48 83 ec 50 49 8b f9 48 8b f2 48 8b e9 4d 85 c9 75 12 48 8d 48 20 44 88 48 20 e8",
	                                0, SaveReadEntry, sizeof(SaveReadEntry), SaveRead, &g_saveRead);
	std::snprintf(report, reportSize, "home placement %s", installed ? "on" : "OFF");
}

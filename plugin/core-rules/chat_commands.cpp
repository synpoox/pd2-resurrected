#include "chat_commands.h"

#include "pd2_engine.h"
#include "player_persistence.h"
#include "set_home.h"
#include "socket_rules.h"

#include <D2RLPlugin/chat_commands.h>
#include <D2RLPlugin/lifecycle.h>
#include <D2RLPlugin/threads.h>

#include <algorithm>
#include <array>
#include <cstdio>
#include <cstring>
#include <mutex>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;
namespace store = pd2::persistence;
namespace home = pd2::sethome;

constexpr size_t MaxText = 256;
constexpr uint32_t InvalidUnit = 0xffffffffu;
const D2RL::ChatCommandService* g_chat = nullptr;
const D2RL::ThreadService* g_threads = nullptr;
const D2RL::PluginContext* g_context = nullptr;

struct Pending {
	uint32_t unitId;
	bool local;
	char text[MaxText];
};

struct Completion {
	store::HomeWrite write;
	bool committed;
};

std::mutex g_mail;
std::array<Pending, 8> g_pending;
std::array<Completion, 32> g_completed;
size_t g_pendingCount = 0;
size_t g_completedCount = 0;
uint64_t g_generation = 0;
uint32_t g_localUnit = InvalidUnit;

auto GameKey(uint16_t id) noexcept -> uint64_t {
	return d2r::Engine<uint64_t (*)(uint16_t) noexcept>(d2r::sig::GameKey)(id);
}

auto GameByKey(uint64_t key) noexcept -> Game* {
	return key != 0 ? d2r::Engine<Game* (*)(uint64_t) noexcept>(d2r::sig::GameById)(key) : nullptr;
}

// As in inventory_lock.cpp, a mod running in the player process has at most one authoritative game.
auto HostGame() noexcept -> Game* {
	static uint16_t lastId = 0;  // game thread only
	if (Game* game = GameByKey(GameKey(lastId))) {
		return game;
	}
	for (uint16_t id = 1; id <= 0x400; ++id) {
		if (Game* game = GameByKey(GameKey(id))) {
			lastId = id;
			return game;
		}
	}
	return nullptr;
}

auto FindClient(Game* game, uint32_t unitId, Unit*& player) noexcept -> void* {
	using namespace d2r::rva;
	const auto clientUnit = d2r::Engine<Unit* (*)(void*, int32_t) noexcept>(d2r::sig::ClientUnit);
	for (auto* client = At<void*>(game, GameClients); client != nullptr; client = At<void*>(client, ClientNext)) {
		player = clientUnit(client, 0);
		if (player != nullptr && At<uint32_t>(player, UnitIdField) == unitId) {
			return client;
		}
	}
	return nullptr;
}

void Say(void* client, const char* text) noexcept {
	uint8_t packet[0x147] {};
	packet[0] = 0x26;
	packet[1] = 4;
	std::snprintf(reinterpret_cast<char*>(packet + 0x47), 0xff, "%s", text);
	d2r::Engine<void (*)(void*, uint8_t*) noexcept>(d2r::sig::SendChat)(client, packet);
}

void RunPending(const D2RL::PluginContext*, void*) noexcept {
	decltype(g_pending) pending;
	decltype(g_completed) completed;
	size_t pendingCount, completedCount;
	uint64_t generation;
	uint32_t localUnit;
	{
		std::lock_guard lock(g_mail);
		pendingCount = g_pendingCount;
		completedCount = g_completedCount;
		std::copy_n(g_pending.begin(), pendingCount, pending.begin());
		std::copy_n(g_completed.begin(), completedCount, completed.begin());
		g_pendingCount = g_completedCount = 0;
		generation = g_generation;
		localUnit = g_localUnit;
	}
	Game* game = HostGame();
	if (game == nullptr || localUnit == InvalidUnit) {
		return;
	}
	const auto gameId = At<uint16_t>(game, d2r::rva::GameIdField);
	const auto gameKey = GameKey(gameId);
	for (size_t i = 0; i < completedCount; ++i) {
		const auto& [write, committed] = completed[i];
		if (write.generation != generation || write.gameKey != gameKey || write.gameId != gameId) {
			continue;
		}
		Unit* player = nullptr;
		void* client = FindClient(game, write.unitId, player);
		if (client == nullptr) {
			continue;
		}
		if (!committed) {
			Say(client, "Could not save the home town.");
		} else if (write.act == 0) {
			Say(client, home::Cleared);
		} else {
			char reply[64];
			std::snprintf(reply, sizeof(reply), "Set Act %d as home town.", write.act);
			Say(client, reply);
		}
	}
	for (size_t i = 0; i < pendingCount; ++i) {
		auto& command = pending[i];
		const uint32_t unitId = command.local ? localUnit : command.unitId;
		if (!command.local && unitId == localUnit) {
			continue;  // Network claims cannot select the authoritative process's local save.
		}
		Unit* player = nullptr;
		void* client = FindClient(game, unitId, player);
		constexpr char Prefix[] = "set-home ";
		if (client == nullptr || _strnicmp(command.text, Prefix, sizeof(Prefix) - 1) != 0) {
			continue;
		}
		const int act = home::ParseAct(command.text + sizeof(Prefix) - 1);
		if (const char* error = ValidateHomeCommand(game, player, act)) {
			Say(client, error);
			continue;
		}
		char name[16] {};
		std::memcpy(name, static_cast<const char*>(client) + d2r::rva::ClientName, sizeof(name) - 1);
		store::HomeWrite write {{}, generation, gameKey, gameId, unitId, act};
		if (!store::ResolveHomeIdentity(name, command.local, write.identity) || !store::QueueHomeWrite(write)) {
			Say(client, "Could not save the home town.");
		}
	}
}

void OnWritten(const store::HomeWrite& write, bool committed) noexcept {
	std::lock_guard lock(g_mail);
	if (g_context != nullptr && write.generation == g_generation && g_completedCount < g_completed.size()) {
		g_completed[g_completedCount++] = {write, committed};
		g_threads->runOnGameThread(g_context, RunPending, nullptr);
	}
}

void OnSession(const D2RL::PluginContext*, const D2RL::Lifecycle::GameplayEvent* event, void*) noexcept {
	const bool ready = event->kind == D2RL::Lifecycle::GameplayEventKind::LocalPlayerReady;
	{
		std::lock_guard lock(g_mail);
		++g_generation;
		g_pendingCount = g_completedCount = 0;
		g_localUnit = ready ? event->playerId : InvalidUnit;
	}
	if (!ready) {
		store::CheckpointPlayerPersistence();
	}
}

auto Queue(const D2RL::PluginContext* context, uint32_t unitId, bool local, const char* text,
           uint32_t size) noexcept -> D2RL::Threads::Result {
	std::lock_guard lock(g_mail);
	if (g_context == nullptr || g_localUnit == InvalidUnit) {
		return D2RL::Threads::Result::Unavailable;
	}
	if (g_pendingCount == g_pending.size()) {
		return D2RL::Threads::Result::Busy;
	}
	const auto scheduled = g_threads->runOnGameThread(context, RunPending, nullptr);
	if (scheduled == D2RL::Threads::Result::Success) {
		Pending& pending = g_pending[g_pendingCount++];
		pending.local = local;
		pending.unitId = unitId;
		std::memcpy(pending.text, text, size);
	}
	return scheduled;
}

void OnCommand(const D2RL::PluginContext* context, const char* args, void*) noexcept {
	char text[MaxText];
	const int n = std::snprintf(text, sizeof(text), "set-home %s", args != nullptr ? args : "");
	if (n <= 0 || static_cast<size_t>(n) >= sizeof(text)) {
		g_chat->reply(context, "That command is too long.");
		return;
	}
	const auto size = static_cast<uint32_t>(n) + 1;
	const auto scheduled = Queue(context, InvalidUnit, true, text, size);
	if (scheduled == D2RL::Threads::Result::Busy) {
		g_chat->reply(context, "Could not save the home town.");
	} else if (scheduled != D2RL::Threads::Result::Success && !SendChatCommandToHost(context, text, size)) {
		g_chat->reply(context, "The host did not answer: PD2 Resurrected's core rules are not connected.");
	}
}

auto InstallHostDispatch(const D2RL::PluginContext* context) noexcept -> bool {
	const D2RL::LifecycleService* lifecycle = nullptr;
	if (context->QueryService(&g_threads) != D2RL::ServiceQueryResult::Success ||
	    !D2RL::HasThreadServiceField(g_threads, D2RL::ThreadServiceRequiredSize) ||
	    context->QueryService(&lifecycle) != D2RL::ServiceQueryResult::Success ||
	    !D2RL::HasLifecycleServiceField(lifecycle, D2RL::LifecycleServiceRequiredSize)) {
		return false;
	}
	for (const auto kind : {D2RL::Lifecycle::GameplayEventKind::LocalPlayerReady,
	                        D2RL::Lifecycle::GameplayEventKind::GameLeft}) {
		const D2RL::Lifecycle::GameplayEventListener listener {
		    .structSize = D2RL::Lifecycle::GameplayEventListenerSize, .kind = kind, .callback = OnSession};
		D2RL::Lifecycle::ListenerHandle handle = D2RL::Lifecycle::InvalidHandle;
		if (lifecycle->registerGameplayEventListener(context, &listener, &handle) != D2RL::Lifecycle::Result::Success) {
			return false;
		}
	}
	g_context = context;
	return true;
}

}  // namespace

sigscan::Entry* const ChatCommandUses[4] = {
    &d2r::sig::ClientUnit, &d2r::sig::SendChat, &d2r::sig::GameKey, &d2r::sig::GameById};

void QueueHostChatCommand(const D2RL::PluginContext* context, uint32_t unitId, const char* text, uint32_t size) noexcept {
	if (unitId != InvalidUnit && text != nullptr && size > 0 && size <= MaxText && text[size - 1] == '\0') {
		Queue(context, unitId, false, text, size);
	}
}

auto InstallChatCommands(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int {
	const bool host = InstallHostDispatch(context);
	const bool writable = host && store::StartPlayerPersistence(context, OnWritten);
	const bool registered = context->QueryService(&g_chat) == D2RL::ServiceQueryResult::Success &&
	                        D2RL::HasChatCommandServiceField(g_chat, D2RL::ChatCommandServiceRequiredSize) &&
	                        g_chat->registerCommand(context, "set-home", OnCommand, nullptr) ==
	                            D2RL::ChatCommands::Result::Success;
	std::snprintf(report, reportSize, "/set-home: registration %s, host dispatch %s, persistence %s",
	              registered ? "on" : "OFF", host ? "on" : "OFF", writable ? "on" : "OFF");
	return registered && host && writable ? 1 : 0;
}

void StopChatCommands() noexcept {
	{
		std::lock_guard lock(g_mail);
		g_context = nullptr;
		g_localUnit = InvalidUnit;
		g_pendingCount = g_completedCount = 0;
		++g_generation;
	}
	store::StopPlayerPersistence();
}

#include "chat_commands.h"

#include "character_time.h"
#include "character_time_reply.h"

#include "host_game.h"
#include "lan_identity.h"
#include "player_persistence.h"
#include "set_home.h"
#include "socket_rules.h"

#include <D2RLPlugin/chat_commands.h>
#include <D2RLPlugin/lifecycle.h>
#include <D2RLPlugin/threads.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <thread>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;
namespace store = pd2::persistence;
namespace home = pd2::sethome;
namespace lan = pd2::lan;
namespace characterTime = pd2::playtime;

constexpr size_t MaxText = 256;
constexpr uint32_t InvalidUnit = 0xffffffffu;
constexpr char Played[] = "played";
constexpr char Age[] = "age";
constexpr char TimeUnavailable[] = "Character time is unavailable.";
constexpr char PlayedUsage[] = "Usage: /played";
constexpr char AgeUsage[] = "Usage: /age";

using characterTime::GuestTimeReply;
const D2RL::ChatCommandService* g_chat = nullptr;
const D2RL::ThreadService* g_threads = nullptr;
const D2RL::PluginContext* g_context = nullptr;
bool g_writable = false;
bool g_timeAvailable = false;

struct Pending {
	uint32_t unitId;
	bool local;
	uint32_t clientId;
	lan::Ticket ticket;
	store::HomeIdentity identity;
	char text[MaxText];
};

struct Completion {
	store::HomeWrite write;
	bool committed;
};

struct TimeRequest {
	store::HomeWrite target;
	bool played;
};
struct TimeReply {
	store::HomeWrite target;
	char text[96];
};

std::mutex g_mail;
std::array<TimeRequest, 8> g_timeRequests;
std::array<TimeReply, 8> g_timeReplies;
size_t g_timeRequestCount = 0;
size_t g_timeReplyCount = 0;
std::array<Pending, 8> g_pending;
std::array<Completion, 32> g_completed;
size_t g_pendingCount = 0;
size_t g_completedCount = 0;
uint64_t g_generation = 0;
uint32_t g_localUnit = InvalidUnit;
Game* g_localGame = nullptr;
Unit* g_localPlayer = nullptr;
store::HomeIdentity g_localIdentity {};

auto FindClient(Game* game, uint32_t unitId, uint32_t clientId, Unit*& player) noexcept -> void* {
	using namespace d2r::rva;
	const auto clientUnit = d2r::Engine<Unit* (*)(void*, int32_t) noexcept>(d2r::sig::ClientUnit);
	auto* client = At<void*>(game, GameClients);
	for (unsigned i = 0; client != nullptr && i < 16; ++i, client = At<void*>(client, ClientNext)) {
		if (At<uint32_t>(client, 0) != clientId) continue;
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

auto SendGuestTimeReply(const D2RL::PluginContext* context, GuestTimeReply kind, int64_t value = 0) noexcept -> bool {
	char command[64];
	const int size = std::snprintf(command, sizeof(command), "%s%u %lld", lan::TimeDisplayPrefix,
	                               static_cast<unsigned>(kind), static_cast<long long>(value));
	return size > 0 && static_cast<size_t>(size) < sizeof(command) &&
	       SendChatCommandToHost(context, command, static_cast<uint32_t>(size) + 1);
}

void SayGuestTime(void* client, std::string_view argument) noexcept {
	// These are guest-local values for its own reply only. No progress or preference writes use this path.
	const auto parsed = characterTime::ParseGuestTimeReply(argument);
	if (!parsed) return;
	const auto [kind, value] = *parsed;
	char reply[96];
	switch (kind) {
	case GuestTimeReply::Played:
		characterTime::FormatPlayed(value, reply, sizeof(reply));
		break;
	case GuestTimeReply::Age:
		characterTime::FormatAge(value > 0 ? std::optional(value) : std::nullopt, reply, sizeof(reply));
		break;
	case GuestTimeReply::PlayedUsage:
		Say(client, PlayedUsage);
		return;
	case GuestTimeReply::AgeUsage:
		Say(client, AgeUsage);
		return;
	case GuestTimeReply::Unavailable:
		Say(client, TimeUnavailable);
		return;
	default:
		return;
	}
	Say(client, reply);
}

void RunPending(const D2RL::PluginContext*, void*) noexcept {
	decltype(g_pending) pending;
	decltype(g_completed) completed;
	decltype(g_timeReplies) timeReplies;
	size_t timeCount;
	size_t pendingCount, completedCount;
	uint64_t generation;
	uint32_t localUnit;
	{
		std::lock_guard lock(g_mail);
		pendingCount = g_pendingCount;
		completedCount = g_completedCount;
		timeCount = g_timeReplyCount;
		std::copy_n(g_timeReplies.begin(), timeCount, timeReplies.begin());
		g_timeReplyCount = 0;
		std::copy_n(g_pending.begin(), pendingCount, pending.begin());
		std::copy_n(g_completed.begin(), completedCount, completed.begin());
		g_pendingCount = g_completedCount = 0;
		generation = g_generation;
		localUnit = g_localUnit;
	}
	const auto [game, gameId, gameKey] = d2r::FindHostGame();
	if (game == nullptr || localUnit == InvalidUnit) {
		return;
	}
	for (size_t i = 0; i < timeCount; ++i) {
		const auto& [target, text] = timeReplies[i];
		if (target.generation != generation || target.gameKey != gameKey || target.gameId != gameId) continue;
		Unit* player = nullptr;
		void* client = FindClient(game, target.unitId, target.clientId, player);
		if (client && (target.clientId == 0 || lan::StillBound(game, client, player, target.ticket))) Say(client, text);
	}
	for (size_t i = 0; i < completedCount; ++i) {
		const auto& [write, committed] = completed[i];
		if (write.generation != generation || write.gameKey != gameKey || write.gameId != gameId) {
			continue;
		}
		Unit* player = nullptr;
		void* client = FindClient(game, write.unitId, write.clientId, player);
		if (client == nullptr || (write.clientId != 0 && !lan::StillBound(game, client, player, write.ticket))) {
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
		void* client = FindClient(game, unitId, command.clientId, player);
		if (client == nullptr || (!command.local && !lan::StillBound(game, client, player, command.ticket))) {
			continue;
		}
		if (_stricmp(command.text, "noexp") == 0) {
			Say(client, ToggleNoExp(player));
			continue;
		}
		if (!command.local) {
			const std::string_view text(command.text);
			if (text.starts_with(lan::TimeDisplayPrefix)) {
				SayGuestTime(client, text.substr(sizeof(lan::TimeDisplayPrefix) - 1));
				continue;
			}
		}
		const bool played = _stricmp(command.text, Played) == 0;
		if (played || _stricmp(command.text, Age) == 0) {
			store::LanWrite clock {};
			if (!g_timeAvailable || !command.local || !characterTime::ResolveLocalProgress(game, unitId, clock)) {
				Say(client, TimeUnavailable);
				continue;
			}
			bool queued = false;
			{
				std::lock_guard lock(g_mail);
				if (g_timeRequestCount < g_timeRequests.size()) {
					g_timeRequests[g_timeRequestCount++] = {{clock.identity, generation, gameKey, gameId, unitId, 0,
					                                        command.clientId, command.ticket}, played};
					queued = true;
				}
			}
			if (!queued) Say(client, TimeUnavailable);
			continue;
		}
		constexpr char Prefix[] = "set-home ";
		if (_strnicmp(command.text, Prefix, sizeof(Prefix) - 1) != 0) continue;
		const int act = home::ParseAct(command.text + sizeof(Prefix) - 1);
		if (const char* error = ValidateHomeCommand(game, player, act)) {
			Say(client, error);
			continue;
		}
		if (command.local) {
			if (HomePlacementAvailable()) {
				std::lock_guard lock(g_mail);
				if (g_localGame == game && g_localPlayer == player) command.identity = g_localIdentity;
			} else {
				char name[16] {};
				std::memcpy(name, static_cast<const char*>(client) + d2r::rva::ClientName, sizeof(name) - 1);
				store::ResolveHomeIdentity(name, nullptr, command.identity);
			}
		}
		const store::HomeWrite write {command.identity, generation, gameKey, gameId, unitId, act,
		                              command.clientId, command.ticket};
		if (!write.identity.key[0] || !store::QueueHomeWrite(write)) {
			Say(client, "Could not save the home town.");
		}
	}
}

void ReadTimeRequests(const D2RL::PluginContext* context) noexcept {
	decltype(g_timeRequests) requests;
	size_t count = 0;
	{
		std::lock_guard lock(g_mail);
		if (!g_context) return;
		count = (std::min)(g_timeRequestCount, g_timeReplies.size() - g_timeReplyCount);
		std::copy_n(g_timeRequests.begin(), count, requests.begin());
		std::move(g_timeRequests.begin() + count, g_timeRequests.begin() + g_timeRequestCount, g_timeRequests.begin());
		g_timeRequestCount -= count;
	}
	for (size_t i = 0; i < count; ++i) {
		const auto& [target, played] = requests[i];
		TimeReply reply {target, {}};
		const auto times = characterTime::ReadCharacterTimes(target.identity.View());
		if (!times) std::snprintf(reply.text, sizeof(reply.text), "%s", TimeUnavailable);
		else if (played) characterTime::FormatPlayed(times->playedSeconds, reply.text, sizeof(reply.text));
		else characterTime::FormatAge(times->createdUnixSeconds, reply.text, sizeof(reply.text));
		std::lock_guard lock(g_mail);
		if (g_context && target.generation == g_generation) g_timeReplies[g_timeReplyCount++] = reply;
	}
	std::lock_guard lock(g_mail);
	if (g_context && g_timeReplyCount) g_threads->runOnGameThread(context, RunPending, nullptr);
}

void OnWritten(const store::HomeWrite& write, bool committed) noexcept {
	bool queued = false;
	for (;;) {
		{
			std::lock_guard lock(g_mail);
			if (g_context == nullptr || write.generation != g_generation) {
				return;
			}
			if (!queued && g_completedCount < g_completed.size()) {
				g_completed[g_completedCount++] = {write, committed};
				queued = true;
			}
			const auto result = g_threads->runOnGameThread(g_context, RunPending, nullptr);
			if (queued && result != D2RL::Threads::Result::Busy) {
				return;
			}
		}
		// Only the writer waits while a full scheduler drains. GameLeft or unload ends the retry.
		std::this_thread::sleep_for(std::chrono::milliseconds(10));
	}
}

void OnSession(const D2RL::PluginContext*, const D2RL::Lifecycle::GameplayEvent* event, void*) noexcept {
	const bool ready = event->kind == D2RL::Lifecycle::GameplayEventKind::LocalPlayerReady;
	{
		std::lock_guard lock(g_mail);
		++g_generation;
		g_pendingCount = g_completedCount = g_timeRequestCount = g_timeReplyCount = 0;
		g_localUnit = ready ? event->playerId : InvalidUnit;
		if (!ready) {
			g_localGame = nullptr;
			g_localPlayer = nullptr;
			g_localIdentity = {};
		}
	}
	if (ready) {
		characterTime::LocalReady(event->playerId);
	} else {
		characterTime::GameLeft();
		lan::GameLeft();
		store::CheckpointPlayerPersistence();
	}
}

auto Queue(const D2RL::PluginContext* context, uint32_t unitId, bool local, const char* text,
           uint32_t size, uint32_t clientId = 0, const lan::Ticket& ticket = {},
           const store::HomeIdentity& identity = {}) noexcept -> D2RL::Threads::Result {
	std::lock_guard lock(g_mail);
	if (g_context == nullptr || g_localUnit == InvalidUnit || (g_localGame == nullptr && HomePlacementAvailable())) {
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
		pending.clientId = clientId;
		pending.ticket = ticket;
		pending.identity = identity;
		std::memcpy(pending.text, text, size);
	}
	return scheduled;
}

void OnCommand(const D2RL::PluginContext* context, const char* args, void* userData) noexcept {
	const bool noExp = userData != nullptr;
	if (noExp && args && *args) {
		g_chat->reply(context, "Use /noexp without arguments.");
		return;
	}
	char text[MaxText];
	const int n = noExp ? std::snprintf(text, sizeof(text), "noexp") :
	                      std::snprintf(text, sizeof(text), "set-home %s", args ? args : "");
	if (n <= 0 || static_cast<size_t>(n) >= sizeof(text)) {
		g_chat->reply(context, "That command is too long.");
		return;
	}
	const auto size = static_cast<uint32_t>(n) + 1;
	const auto scheduled = Queue(context, InvalidUnit, true, text, size);
	if (scheduled == D2RL::Threads::Result::Busy) {
		g_chat->reply(context, noExp ? "Experience toggle is busy." : "Could not save the home town.");
	} else if (scheduled != D2RL::Threads::Result::Success) {
		if (SendChatCommandToHost(context, text, size)) {
			g_chat->reply(context, "Request sent. Move within eight seconds and retry if the host does not reply.");
		} else {
			g_chat->reply(context, "The host did not answer: PD2 Resurrected's core rules are not connected.");
		}
	}
}

void OnTimeCommand(const D2RL::PluginContext* context, const char* args, void* command) noexcept {
	const bool played = command != nullptr;
	const bool usage = args && *args;
	if (characterTime::IsReplicaSession()) {
		if (usage) {
			SendGuestTimeReply(context, played ? GuestTimeReply::PlayedUsage : GuestTimeReply::AgeUsage);
		} else if (const auto times = characterTime::ReadReplicaTimes()) {
			SendGuestTimeReply(context, played ? GuestTimeReply::Played : GuestTimeReply::Age,
			                   played ? times->playedSeconds : times->createdUnixSeconds.value_or(0));
		} else if (!characterTime::RequestReplicaBinding(context)) {
			SendGuestTimeReply(context, GuestTimeReply::Unavailable);
		}
		return;
	}
	if (usage) {
		g_chat->reply(context, played ? PlayedUsage : AgeUsage);
		return;
	}
	const auto* text = played ? Played : Age;
	const auto size = static_cast<uint32_t>(std::strlen(text) + 1);
	if (Queue(context, InvalidUnit, true, text, size) != D2RL::Threads::Result::Success) {
		g_chat->reply(context, TimeUnavailable);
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

void NotifyGuestTimeBinding(void* client, bool verified) noexcept {
	if (d2r::sig::SendChat.state == sigscan::State::Ok) {
		Say(client, verified ? "LAN character verified. Retry /played or /age."
		                     : "For /played or /age, enter the command, move, then retry.");
	}
}

void QueueBoundHostChat(const D2RL::PluginContext* context, uint32_t clientId, uint32_t unitId,
                        const lan::Ticket& ticket, const store::HomeIdentity& identity,
                        const char* text, uint32_t size) noexcept {
	Queue(context, unitId, false, text, size, clientId, ticket, identity);
}

void RememberLocalHome(Game* game, Unit* player, const store::HomeIdentity* identity) noexcept {
	std::lock_guard lock(g_mail);
	g_localGame = game;
	g_localPlayer = player;
	g_localIdentity = identity ? *identity : store::HomeIdentity{};
}

auto InstallChatCommands(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int {
	const bool host = InstallHostDispatch(context);
	const bool writable = host && store::StartPlayerPersistence(context, OnWritten);
	g_writable = writable;
	const bool chatAvailable = context->QueryService(&g_chat) == D2RL::ServiceQueryResult::Success &&
	                           D2RL::HasChatCommandServiceField(g_chat, D2RL::ChatCommandServiceRequiredSize);
	const bool registered = chatAvailable && g_chat->registerCommand(context, "set-home", OnCommand, nullptr) ==
	                            D2RL::ChatCommands::Result::Success;
	static char noExpCommand;
	const bool noExp = host && chatAvailable && NoExpAwardAvailable() &&
	                   g_chat->registerCommand(context, "noexp", OnCommand, &noExpCommand) == D2RL::ChatCommands::Result::Success;
	SetNoExpCommandAvailable(noExp);
	static char playedTag;
	g_timeAvailable = writable && characterTime::Start(context, g_threads, ReadTimeRequests);
	const bool played = g_timeAvailable && chatAvailable && g_chat->registerCommand(context, Played, OnTimeCommand, &playedTag) ==
	                         D2RL::ChatCommands::Result::Success;
	const bool age = g_timeAvailable && chatAvailable && g_chat->registerCommand(context, Age, OnTimeCommand, nullptr) ==
	                       D2RL::ChatCommands::Result::Success;
	std::snprintf(report, reportSize, "/noexp %s, /set-home %s, /played %s, /age %s, host dispatch %s, persistence %s, clock %s",
	              noExp ? "on" : "OFF", registered ? "on" : "OFF", played ? "on" : "OFF", age ? "on" : "OFF",
	              host ? "on" : "OFF", writable ? "on" : "OFF", g_timeAvailable ? "on" : "OFF");
	return registered && host && writable ? 1 : 0;
}

auto LanChatHostAvailable() noexcept -> bool { return g_writable; }

void StopChatCommands() noexcept {
	SetNoExpCommandAvailable(false);
	{
		std::lock_guard lock(g_mail);
		g_context = nullptr;
		g_localUnit = InvalidUnit;
		g_pendingCount = g_completedCount = g_timeRequestCount = g_timeReplyCount = 0;
		++g_generation;
	}
	characterTime::Stop();
	lan::Stop();
	store::StopPlayerPersistence();
}

// PD2's server chat commands (#1144), see chat_commands.h. PD2 ran them on its server; here the client's
// ChatCommandService callback only forwards `<name> <args>`, and the host's game thread finds the sender by the unit id
// its peer named on the sockets' channel, runs the command and answers with D2R's chat packet to that one client.
#include "chat_commands.h"

#include "log.h"
#include "pd2_engine.h"
#include "socket_rules.h"

#include <D2RLPlugin/chat_commands.h>
#include <D2RLPlugin/threads.h>

#include <cstdio>
#include <cstring>
#include <iterator>
#include <mutex>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;

struct Command {
	const char* name;
	HostChatCommandFn run;
};
constexpr Command Commands[] = {{"set-home", SetHomeCommand}};

constexpr size_t MaxText = 256;  // "<name> <args>": D2R's chat packet holds 255 characters
const D2RL::ChatCommandService* g_chat = nullptr;
const D2RL::ThreadService* g_threads = nullptr;

struct Pending {
	uint32_t unitId;
	char text[MaxText];
};
constexpr int MaxPending = 8;
Pending g_pending[MaxPending];
int g_pendingCount = 0;
std::mutex g_pendingLock;

// Client chat thread: send `/name args` to the host as "name args"
void OnCommand(const D2RL::PluginContext* context, const char* arguments, void* userData) noexcept {
	const auto* command = static_cast<const Command*>(userData);
	char text[MaxText];
	const int n = std::snprintf(text, sizeof(text), "%s %s", command->name, arguments != nullptr ? arguments : "");
	if (n <= 0 || static_cast<size_t>(n) >= sizeof(text)) {
		g_chat->reply(context, "That command is too long.");
	} else if (!SendChatCommandToHost(context, text, static_cast<uint32_t>(n) + 1)) {
		g_chat->reply(context, "The host did not answer: PD2 Resurrected's core rules are not connected.");
	}
}

// D2R's chat packet 0x26 to one client (rva::SendChat), type 4: a line with no sender, as map_events.cpp sends it
void Say(void* client, const char* text) noexcept {
	uint8_t packet[0x147] {};
	packet[0] = 0x26;
	packet[1] = 4;
	std::snprintf(reinterpret_cast<char*>(packet + 0x47), 0xff, "%s", text);
	d2r::Engine<void (*)(void*, uint8_t*) noexcept>(d2r::sig::SendChat)(client, packet);
}

// Host game thread: run each queued command for its sender, if that player is still in the game
void RunPending(const D2RL::PluginContext*, void*) noexcept {
	using namespace d2r::rva;
	Pending pending[MaxPending];
	int count = 0;
	{
		std::lock_guard<std::mutex> lock(g_pendingLock);
		std::memcpy(pending, g_pending, sizeof(Pending) * g_pendingCount);
		count = g_pendingCount;
		g_pendingCount = 0;
	}
	Game* game = SetHomeGame();
	const auto clientUnit = d2r::Engine<Unit* (*)(void*, int32_t) noexcept>(d2r::sig::ClientUnit);
	for (int i = 0; i < count && game != nullptr; ++i) {
		Pending& p = pending[i];
		void* client = At<void*>(game, GameClients);
		Unit* player = nullptr;
		for (; client != nullptr; client = At<void*>(client, ClientNext)) {
			player = clientUnit(client, 0);
			if (player != nullptr && At<uint32_t>(player, UnitIdField) == p.unitId) {
				break;
			}
		}
		char* args = std::strchr(p.text, ' ');
		if (client == nullptr || args == nullptr) {
			continue;
		}
		*args++ = '\0';
		for (const Command& command : Commands) {
			if (_stricmp(command.name, p.text) == 0) {
				char reply[MaxText] = "";
				command.run(game, client, player, args, reply, sizeof(reply));
				if (reply[0] != '\0') {
					Say(client, reply);
				}
			}
		}
	}
}

}  // namespace

sigscan::Entry* const ChatCommandUses[4] = {&d2r::sig::ClientUnit, &d2r::sig::SendChat, &d2r::sig::QuestFlag,
                                            &d2r::sig::UnitPlayerData};

void ClearHostChatCommands() noexcept {
	std::lock_guard<std::mutex> lock(g_pendingLock);
	g_pendingCount = 0;
}

// shortcut: the sender is the unit id its peer named on the sockets channel (first claim wins); the SDK gives a
// peer's player handle but no unit id, so a modified guest that claims first could set another player's home. Check
// getPeerPlayer against the found player if the SDK adds a handle -> unit id lookup.
void QueueHostChatCommand(const D2RL::PluginContext* context, uint32_t unitId, const char* text, uint32_t size) noexcept {
	// a guest's bytes: a known sender, at most MaxText, ending in its terminator
	if (g_threads == nullptr || unitId == 0xffffffffu || text == nullptr || size == 0 || size > MaxText ||
	    text[size - 1] != '\0') {
		return;
	}
	{
		std::lock_guard<std::mutex> lock(g_pendingLock);
		if (g_pendingCount == MaxPending) {
			return;
		}
		Pending& p = g_pending[g_pendingCount++];
		p.unitId = unitId;
		std::memcpy(p.text, text, size);
	}
	g_threads->runOnGameThread(context, RunPending, nullptr);
}

auto InstallChatCommands(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int {
	const bool host = context->QueryService(&g_threads) == D2RL::ServiceQueryResult::Success &&
	                  D2RL::HasThreadServiceField(g_threads, D2RL::ThreadServiceRequiredSize) && InstallSetHome(context);
	if (!host) {
		g_threads = nullptr;
	}
	int registered = 0;
	if (context->QueryService(&g_chat) == D2RL::ServiceQueryResult::Success &&
	    D2RL::HasChatCommandServiceField(g_chat, D2RL::ChatCommandServiceRequiredSize)) {
		for (const Command& command : Commands) {
			registered += g_chat->registerCommand(context, command.name, OnCommand, const_cast<Command*>(&command)) ==
			                      D2RL::ChatCommands::Result::Success
			                  ? 1
			                  : 0;
		}
	}
	std::snprintf(report, reportSize, "/set-home: %d/%zu chat commands registered, host side %s", registered,
	              std::size(Commands), host ? "on" : "OFF (no save-read hook or thread service)");
	return host && registered == static_cast<int>(std::size(Commands)) ? 1 : 0;
}

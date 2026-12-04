// PD2's server chat commands (#1144), chat_commands.cpp. The client takes `/<name> args` through the SDK's
// ChatCommandService and sends the text to the host on the sockets' channel (socket_rules.cpp); the authoritative game
// runs the command for the player who sent it and answers in that player's chat. A new command is one row in
// chat_commands.cpp's table and its handler.
#pragma once

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>

#include "sig.h"

namespace d2r {
struct Game;
struct Unit;
}  // namespace d2r

// Host game thread: runs a command for `player` (its `client`); `args` is the text after the name. Writes the answer.
using HostChatCommandFn = void (*)(d2r::Game* game, void* client, d2r::Unit* player, const char* args, char* reply,
                                   size_t replySize) noexcept;

// Registers the commands and the parts they need on the host; `report` gets one entry. Returns how many installed.
auto InstallChatCommands(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int;
// Host, any thread: a client's command text from the channel, run in a later game update.
void QueueHostChatCommand(const D2RL::PluginContext* context, uint32_t unitId, const char* text, uint32_t size) noexcept;
// Host game thread: drops queued commands (a new game started)
void ClearHostChatCommands() noexcept;
// The engine entries the commands call (the part is off when one does not resolve).
extern sigscan::Entry* const ChatCommandUses[4];

// set_home.cpp: /set-home and the save-read hook that applies it
void SetHomeCommand(d2r::Game* game, void* client, d2r::Unit* player, const char* args, char* reply, size_t replySize) noexcept;
auto InstallSetHome(const D2RL::PluginContext* context) noexcept -> bool;
auto SetHomeGame() noexcept -> d2r::Game*;  // the host's game, from its last save read

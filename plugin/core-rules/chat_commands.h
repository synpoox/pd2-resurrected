// Client registration and host dispatch for PD2's server chat commands.
#pragma once

#include <D2RLPlugin/api.h>
#include <cstddef>
#include <cstdint>

#include "sig.h"

namespace d2r {
struct Game;
struct Unit;
}

auto InstallChatCommands(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int;
void StopChatCommands() noexcept;
void QueueHostChatCommand(const D2RL::PluginContext* context, uint32_t unitId, const char* text, uint32_t size) noexcept;
extern sigscan::Entry* const ChatCommandUses[4];

// Home validation and initial town placement have independent engine dependencies.
auto ValidateHomeCommand(d2r::Game* game, d2r::Unit* player, int act) noexcept -> const char*;
void InstallSetHomePlacement(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept;
extern sigscan::Entry* const SetHomePlacementUses[3];

#pragma once

#include "player_store.h"

namespace sigscan { struct Entry; }
namespace D2RL { struct PluginContext; }
namespace d2r { struct Game; }

namespace pd2::lan {

void InstallProgress(const D2RL::PluginContext* context, char* report, size_t size) noexcept;
extern sigscan::Entry* const CombatUses[6];

// Call on the authoritative game thread with a stable, once-per-game event ID for this counter.
auto RecordProgress(d2r::Game* game, uint32_t playerId, persistence::LanCounter counter,
                    uint32_t eventId, uint32_t amount) noexcept -> bool;

}  // namespace pd2::lan

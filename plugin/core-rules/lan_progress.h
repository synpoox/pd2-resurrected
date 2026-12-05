#pragma once

#include "player_store.h"

namespace D2RL { struct PluginContext; }
namespace d2r { struct Game; }

namespace pd2::lan {

auto InstallProgress(const D2RL::PluginContext* context) noexcept -> bool;

// Call on the authoritative game thread with a stable, once-per-game event ID for this counter.
auto RecordProgress(d2r::Game* game, uint32_t playerId, persistence::LanCounter counter,
                    uint32_t eventId, uint32_t amount) noexcept -> bool;

}  // namespace pd2::lan

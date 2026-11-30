// Named spots of the uber arenas (#958, #2328): the placements of the level's encounter (plugin/placements). No spot
// means the caller refuses its fight: nothing is invented.
#pragma once

#include "placements.h"

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>

// The "arena" part: acquires nothing; writes one report line.
auto InstallArenaSpots(const D2RL::PluginContext* context, char* report, size_t size) noexcept -> int;
// The named spot of the fight on `level`, in subtiles, from its binding's placement. False, `out` untouched, when there
// is none.
auto ArenaSpotAt(int32_t level, const char* spot, placements::Spot* out) noexcept -> bool;
// ArenaSpotAt on the level bound to `encounter`.
auto ArenaSpotOf(const char* encounter, const char* spot, placements::Spot* out) noexcept -> bool;

// Named spots of Cartographer's fixed arenas (#958): cartographer.arena.v1 (d2r-tools docs/cartographer/arena-service.md)
// is acquired at first use, never at plugin load (the load order is not defined). No service, or no spot, means the
// caller refuses its fight: nothing is invented.
#pragma once

#include "placements.h"

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>

// Keeps the plugin context the service is acquired through. Acquires nothing; writes one report line.
auto InstallArenaSpots(const D2RL::PluginContext* context, char* report, size_t size) noexcept -> int;
// True when Cartographer builds `level` from its arena plan (isArena).
auto ArenaReady(int32_t level) noexcept -> bool;
// The named spot of the fight on `level`, in subtiles: Cartographer's for a Private binding, else the binding's own
// placement (a native fixed level, #2328). False, `out` untouched, when there is none.
auto ArenaSpotAt(int32_t level, const char* spot, placements::Spot* out) noexcept -> bool;
// ArenaSpotAt on the level bound to `encounter`.
auto ArenaSpotOf(const char* encounter, const char* spot, placements::Spot* out) noexcept -> bool;

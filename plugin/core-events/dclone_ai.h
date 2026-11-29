// PD2's Dclone AI for uberdiablonew and his trapped souls (dclone_ai.cpp).
#pragma once

#include "pd2_engine.h"

#include <D2RLPlugin/api.h>

#include <cstddef>

// Swaps monai row 87's think for the port's, for Dclone only, and row 99's for ubertrappedsoul1-5; `report` gets one
// entry. Returns how many of the two are on.
auto InstallDcloneAi(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int;
// Called as a room populates (map_events.cpp): on Dclone's native fixed level (170, #2328), spawns each fight unit of
// placements/dclone.cpp whose spot lies in the room, once per game. Level 145's are Cartographer's, so it acts on no other.
auto DcloneRoom(d2r::Game* game, void* room, int32_t level) noexcept -> void;
// Live counters for the status command.
auto DcloneAiCounters(char* out, size_t size) noexcept -> void;

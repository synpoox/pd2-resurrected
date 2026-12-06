// PD2's vendor buy merge (#1916): a bought orb joins a held stack of its kind, as a scroll joins a tome (buy_stacks.cpp).
#pragma once

#include "pd2_engine.h"

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>

// Redirects the buy's scroll test and tome finder; `report` gets one entry. True when both are in.
auto InstallBuyStacks(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> bool;
auto BuyStackCounters(char* out, size_t size) noexcept -> void;
// D2R's GetMaxStack (93847 0x3719e0, found by InstallBuyStacks) of `item`; 0 when it was not found
auto ItemMaxStack(d2r::Unit* item) noexcept -> int32_t;

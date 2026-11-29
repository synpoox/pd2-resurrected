// Automap rows of one level (#2346): the walls of the 2.5D test level 170 draw on its minimap, and the Pandemonium Fortress
// (103), which shares its level type, keeps D2R's.
#pragma once

#include "parts.h"

#include <D2RLPlugin/api.h>

#include <cstddef>

namespace level_automap {

// Hooks D2R's automap tile lookup (by signature) for level 170's wall keys.
void Install(const D2RL::PluginContext* context, char* report, size_t size) noexcept;

// Lookups made in level 170 and cels answered, for the status command.
void State(const parts::Part& part, char* out, size_t size) noexcept;

}  // namespace level_automap

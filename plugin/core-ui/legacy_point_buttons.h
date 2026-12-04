#pragma once

#include <D2RLPlugin/api.h>
#include <cstddef>

namespace legacy_point_buttons {
void Install(const D2RL::PluginContext* context, char* report, size_t size) noexcept;
}

// The mod's model records merged into D2RLoader's saved ones at load (lod_records.cpp, #2732).
#pragma once

#include <D2RLPlugin/api.h>

#include <cstddef>

void InstallLodRecords(const D2RL::PluginContext* context, char* report, size_t size) noexcept;

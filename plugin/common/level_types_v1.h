// pd2r.level-types.v1 (#2370): core-ui publishes it once its automap hook answers PD2's map level types (lvltypes 36+).
// Without the hook D2R's automap lookup indexes its 36-entry array past the end, so core-events refuses those levels.
#pragma once

#include <cstdint>

namespace pd2r {

inline constexpr const char* LevelTypesProvider = "core-ui";
inline constexpr const char* LevelTypesName = "pd2r.level-types.v1";
inline constexpr uint32_t LevelTypesVersion = 1;

struct LevelTypesServiceV1 {
	uint32_t serviceSize;     // sizeof(LevelTypesServiceV1)
	uint32_t serviceVersion;  // 1; being published is the whole answer
};

}  // namespace pd2r

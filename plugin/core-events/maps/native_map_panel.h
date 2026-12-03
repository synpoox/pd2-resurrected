#pragma once

#include <cstddef>
#include <cstdint>

namespace d2r {
struct Game;
}

namespace native_map_panel {

struct Stat {
	int32_t id, layer, value;
};

inline constexpr size_t MaxStats = 64;

// The item is about to be consumed. Only its rolled properties are copied.
void Open(d2r::Game* game, int32_t level, const Stat* stats, size_t count) noexcept;
void AddLevel(d2r::Game* game, int32_t level) noexcept;

}  // namespace native_map_panel

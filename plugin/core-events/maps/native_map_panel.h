#pragma once

#include "native_stats.h"

#include <cstddef>
#include <cstdint>
#include <string>
#include <string_view>

namespace d2r {
struct Game;
struct Unit;
}

namespace native_map_panel {

struct Stat {
	int32_t id, layer, value;
};

inline constexpr size_t MaxStats = 64;

inline constexpr int32_t ItemQuantity = 652;
inline constexpr int32_t MagicFind = 80, Experience = 85;

constexpr auto DisplayRoute(const Stat& stat) noexcept -> native_stats::Out {
	if (stat.id == ItemQuantity) {
		return {native_stats::Route::Player, stat.id, stat.layer, stat.value};
	}
	return native_stats::RouteOf(stat.id, stat.layer, stat.value);
}

constexpr auto ShowsRoll(native_stats::Out routed, bool identified) noexcept -> bool {
	using native_stats::Route;
	return routed.route != Route::Elsewhere && (identified ||
	       (routed.route == Route::Player && (routed.stat == MagicFind || routed.stat == Experience || routed.stat == ItemQuantity)));
}

constexpr auto SameProperty(const Stat& first, const Stat& second) noexcept -> bool {
	using native_stats::Route;
	const auto a = DisplayRoute(first);
	const auto b = DisplayRoute(second);
	if (a.route != b.route || a.layer != b.layer) {
		return false;
	}
	return a.route == Route::Player || a.route == Route::Monster ? a.stat == b.stat : first.id == second.id;
}

inline void StripHudColors(std::string& text) {
	// Game strings may carry the native color lead or one of the legacy ÿc encodings.
	constexpr std::string_view markers[] = {"\xEE\x81\xBE" "c", "\xEE\x81\xBE", "\xC3\xBF" "c", "\xFF" "c", "\xEF\xBF\xBD" "c"};
	for (const auto marker : markers) {
		for (size_t at = text.find(marker); at != std::string::npos; at = text.find(marker, at)) {
			text.erase(at, marker.size() + 1);
		}
	}
}

// The item is about to be consumed. Only its rolled properties are copied.
void Open(d2r::Game* game, int32_t level, d2r::Unit* item, const Stat* stats, size_t count) noexcept;
void AddLevel(d2r::Game* game, int32_t level) noexcept;

}  // namespace native_map_panel

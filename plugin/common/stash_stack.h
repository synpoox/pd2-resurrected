// The RotW stash tabs (Gems, Materials, Runes) with PD2's stacks (#1537), with no engine types so
// tests/stash_stack_check.cpp builds it on the host. A tab slot keeps a count byte (at most 255) that D2R raises by one per
// item put in; a PD2 stack is `quantity` items (stat 70; a single may have none), so it raises the count by that many.
#pragma once

#include <cstdint>

namespace pd2::stashstack {

// 255 is the ceiling of the saved 8-bit count. The limit in force is D2RCore's `set_materials_limit` (default 99), read from
// d2rloader.toml by stash_stacks.cpp: past it D2RCore's own add stops and loses the rest, so the plugin must refuse there (#1767).
inline constexpr int32_t TabMax = 255;
inline constexpr int32_t DefaultLimit = 99;

// The limit in force for a `set_materials_limit` read from the toml (-1: no key)
constexpr auto LimitOf(int32_t raw) noexcept -> int32_t {
	return raw < 1 ? DefaultLimit : raw > TabMax ? TabMax : raw;
}

// How many items a stack of `quantity` is
constexpr auto Units(int32_t quantity) noexcept -> int32_t {
	return quantity < 1 ? 1 : quantity;
}

// How many of a stack of `quantity` a slot holding `count` takes under `limit` (the toml's set_materials_limit), and what is left (#1816)
struct TopUp {
	int32_t added;
	int32_t left;
};
constexpr auto TopUpOf(uint8_t count, int32_t quantity, int32_t limit) noexcept -> TopUp {
	const int32_t cap = limit > TabMax ? TabMax : limit;
	const int32_t room = cap > count ? cap - count : 0;
	const int32_t units = Units(quantity);
	const int32_t added = units < room ? units : room;
	return {added, units - added};
}

// Whether a deposit is taken at all: the local player's tops up (anything that fits), another player's only when the whole stack fits,
// maintaining the joined-player deposit policy (#1816)
constexpr auto Takes(uint8_t count, int32_t quantity, int32_t limit, bool local) noexcept -> bool {
	const TopUp t = TopUpOf(count, quantity, limit);
	return t.added > 0 && (local || t.left == 0);
}

// Whether a deposit into a cell may go ahead: an empty cell adopts the source item with its whole count, so it takes only
// a stack within the limit; an occupied one tops up and the native put-back returns the rest on the source (#2616).
constexpr auto EmptyCellTakes(bool occupied, int32_t units, int32_t limit) noexcept -> bool {
	return occupied || units <= (limit > TabMax ? TabMax : limit);
}

// The first native add has already succeeded. The caller publishes the last increment when we return success.
template <typename AddOne, typename Publish, typename KeepSource>
auto FinishTopUp(int32_t wanted, int32_t planned, AddOne addOne, Publish publish, KeepSource keepSource) noexcept -> bool {
	int32_t added = 1;
	for (; added < planned; ++added) {
		publish();
		if (!addOne()) {
			keepSource(wanted - added);
			return false;
		}
	}
	if (added == wanted) {
		return true;
	}
	publish();
	keepSource(wanted - added);
	return false;
}

}  // namespace pd2::stashstack

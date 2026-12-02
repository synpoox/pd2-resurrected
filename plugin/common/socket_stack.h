// A stack split in two before a native move that would take it whole (#2119, #2616), with no engine types so
// tests/socket_stack_check.cpp builds it on the host. D2R's socket insert takes the whole cursor unit, and a stash tab
// takes only what fits; a rest made again later is lost if that deferred work is discarded (a session change, a
// disconnect), and a stash deposit that stops short loses its detached source. So the hooks refuse before anything is
// consumed, and a later game update splits the stack: the rest is made in the inventory first, then the source is cut to
// what the next click may move. That click then moves the packet's own item through D2R's own path (runewords included).
#pragma once

#include <cstdint>

namespace pd2::socketstack {

// Whether the insert hook refuses this filler: a stack held on the cursor
constexpr auto Refuses(int32_t quantity, bool onCursor) noexcept -> bool {
	return onCursor && quantity > 1;
}

enum class Outcome : uint8_t {
	Split,   // `keep` left on the source, the rest a new stack in the inventory
	NoRest,  // the rest could not be made (a full inventory, nothing to split): nothing changed
	NoCut,   // the source could not be cut to `keep`: the rest was taken back
};

// Each failure undoes the step before it, so the source and the rest always add up to `quantity`. An undo that fails keeps
// both (never fewer units).
template <typename MakeRest, typename Cut, typename DropRest>
auto SplitOff(int32_t quantity, int32_t keep, MakeRest makeRest, Cut cut, DropRest dropRest) noexcept -> Outcome {
	if (keep < 1 || quantity <= keep || !makeRest(quantity - keep)) {
		return Outcome::NoRest;
	}
	if (!cut(keep)) {
		dropRest();
		return Outcome::NoCut;
	}
	return Outcome::Split;
}

}  // namespace pd2::socketstack

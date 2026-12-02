// A stacked gem or rune into a socket (#2119, #2616), with no engine types so tests/socket_stack_check.cpp builds it on the host.
// D2R's insert would take the whole cursor unit, and the rest made again later is lost if that deferred work is discarded
// (a session change, a disconnect). So the hook refuses a stack before anything is consumed: D2R's put-back stores it again.
// A later game update splits one off onto the free cursor (the SDK's atomic splitStack, the stack keeps its identity), and the
// player's next click inserts that single through D2R's own path (runewords included).
#pragma once

#include <cstdint>

namespace pd2::socketstack {

// Whether the insert hook refuses this filler: a stack held on the cursor
constexpr auto Refuses(int32_t quantity, bool onCursor) noexcept -> bool {
	return onCursor && quantity > 1;
}

// What the deferred split asks for: one onto the cursor, and how many the stored stack keeps (0: no split, it stays whole)
struct Split {
	uint32_t toCursor;
	int32_t kept;
};
constexpr auto SplitOf(int32_t quantity, bool stored, bool cursorFree) noexcept -> Split {
	return stored && cursorFree && quantity > 1 ? Split {1, quantity - 1} : Split {0, 0};
}

}  // namespace pd2::socketstack

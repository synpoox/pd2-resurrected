// Host checks for socket_stack.h (#2616): a stacked filler is never consumed before it is split, and every outcome keeps
// cursor + socket + stored equal to the stack. The world below models D2R's put-back and the SDK's atomic splitStack.
#include "socket_stack.h"

#include <cstdio>
#include <initializer_list>

using namespace pd2::socketstack;

namespace {

int fail = 0;

void check(const char* name, bool ok) {
	std::printf("%s %s\n", ok ? "ok  " : "FAIL", name);
	fail += ok ? 0 : 1;
}

// stored: what the original stack holds after the put-back; cursor: the single split off; socket: inserted.
struct World {
	int32_t stack, stored, cursor, socket;
};

// One click on a socket with a stack held, then the deferred split (ran: it was not discarded), then a second click.
auto Run(int32_t stack, bool putBackStores, bool ran, bool cursorFree, bool splitFails) -> World {
	World w {stack, 0, stack, 0};
	if (!Refuses(w.cursor, true)) {
		w.socket = w.cursor;  // a single goes in natively
		w.cursor = 0;
		return w;
	}
	if (putBackStores) {  // D2R's put-back stores the refused stack again, untouched
		w.stored = w.cursor;
		w.cursor = 0;
	}
	const Split split = SplitOf(w.stored, w.stored > 0, cursorFree && w.cursor == 0);
	if (ran && split.toCursor > 0 && !splitFails) {  // splitStack is atomic: all of it or nothing
		w.stored = split.kept;
		w.cursor = static_cast<int32_t>(split.toCursor);
	}
	if (w.cursor == 1) {  // the second click inserts the single natively
		w.socket = 1;
		w.cursor = 0;
	}
	return w;
}

}  // namespace

int main() {
	check("a single goes straight in", !Refuses(1, true) && !Refuses(0, true));
	check("a stack on the cursor is refused before the insert", Refuses(5, true));
	check("a socketed child loaded from a save is never refused", !Refuses(5, false));
	const World placed = Run(5, true, true, true, false);
	check("split then second click: one in the socket, four kept on the original stack",
	      placed.socket == 1 && placed.stored == 4 && placed.cursor == 0);
	const World discarded = Run(5, true, false, true, false);
	check("discarded deferred work (session change, disconnect) leaves the stack whole",
	      discarded.stored == 5 && discarded.socket == 0 && discarded.cursor == 0);
	const World splitFails = Run(5, true, true, true, true);
	check("a failed split leaves the stack whole", splitFails.stored == 5 && splitFails.socket == 0);
	const World taken = Run(5, true, true, false, false);
	check("no split onto a taken cursor", taken.stored == 5 && taken.cursor == 0 && taken.socket == 0);
	const World heldBack = Run(5, false, true, true, false);
	check("a stack the put-back left on the cursor is not split", heldBack.cursor == 5 && heldBack.stored == 0 && heldBack.socket == 0);
	const World two = Run(2, true, true, true, false);
	check("a stack of two keeps one stored", two.socket == 1 && two.stored == 1);
	check("no split request for a single or an unstored stack",
	      SplitOf(1, true, true).toCursor == 0 && SplitOf(5, false, true).toCursor == 0 && SplitOf(5, true, false).toCursor == 0);
	for (const World& w : {placed, discarded, splitFails, taken, heldBack, two}) {
		check("stored + cursor + socket equals the stack", w.stored + w.cursor + w.socket == w.stack);
	}
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

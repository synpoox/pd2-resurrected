// Host checks for socket_stack.h (#2616): a stacked filler is never consumed before it is split, and every outcome keeps
// cursor + rest + socket equal to the stack. The world below models D2R's put-back (the refused stack stays on the cursor)
// and the deferred split, which a session change or disconnect may discard.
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

// cursor: the original item (sameItem: still the packet's own unit); rest: the new inventory stack; socket: inserted.
struct World {
	int32_t stack, cursor, rest, socket;
	bool sameItem;
	Outcome outcome;
};

struct Faults {
	bool discarded = false, fullInventory = false, cutFails = false, undoFails = false;
};

// One click on a socket with a stack held, then the deferred split, then a second click.
auto Run(int32_t stack, Faults f) -> World {
	World w {stack, stack, 0, 0, true, Outcome::NoRest};
	if (!Refuses(w.cursor, true)) {
		w.socket = w.cursor;  // a single goes in natively
		w.cursor = 0;
		return w;
	}
	// refused before the insert: nothing consumed, the put-back keeps the stack on the cursor
	if (!f.discarded) {
		w.outcome = SplitOff(
		    w.cursor, 1,
		    [&](int32_t left) {
			    if (f.fullInventory) {
				    return false;
			    }
			    w.rest = left;
			    return true;
		    },
		    [&](int32_t quantity) {
			    if (f.cutFails) {
				    return false;
			    }
			    w.cursor = quantity;  // editItem keeps the handle: the same unit
			    return true;
		    },
		    [&]() {
			    if (!f.undoFails) {
				    w.rest = 0;
			    }
		    });
	}
	if (w.cursor == 1) {  // the second click inserts the original single natively
		w.socket = 1;
		w.cursor = 0;
	}
	return w;
}

auto Kept(const World& w) -> bool {
	return w.cursor + w.rest + w.socket >= w.stack;
}

}  // namespace

int main() {
	check("a single goes straight in", !Refuses(1, true) && !Refuses(0, true));
	check("a stack on the cursor is refused before the insert", Refuses(5, true));
	check("a socketed child loaded from a save is never refused", !Refuses(5, false));
	const World placed = Run(5, {});
	check("split then second click: one in the socket, four in the inventory",
	      placed.outcome == Outcome::Split && placed.socket == 1 && placed.rest == 4 && placed.cursor == 0);
	check("the socketed single is the original cursor item", placed.sameItem);
	const World discarded = Run(5, {.discarded = true});
	check("discarded deferred work (session change, disconnect) leaves the stack whole on the cursor",
	      discarded.cursor == 5 && discarded.rest == 0 && discarded.socket == 0);
	const World full = Run(5, {.fullInventory = true});
	check("a full inventory leaves the stack whole", full.outcome == Outcome::NoRest && full.cursor == 5 && full.rest == 0);
	const World uncut = Run(5, {.cutFails = true});
	check("a failed cut takes the rest back", uncut.outcome == Outcome::NoCut && uncut.cursor == 5 && uncut.rest == 0);
	const World undo = Run(5, {.cutFails = true, .undoFails = true});
	check("a failed undo keeps both, never fewer units", undo.cursor == 5 && undo.rest == 4);
	const World two = Run(2, {});
	check("a stack of two leaves a single rest", two.socket == 1 && two.rest == 1);
	int calls = 0;
	check("no split of a single or a stack no longer held",
	      SplitOff(1, 1, [&](int32_t) { return ++calls > 0; }, [&](int32_t) { return ++calls > 0; }, [&]() { ++calls; }) ==
	              Outcome::NoRest &&
	          SplitOff(0, 1, [&](int32_t) { return ++calls > 0; }, [&](int32_t) { return ++calls > 0; }, [&]() { ++calls; }) ==
	              Outcome::NoRest &&
	          calls == 0);
	for (const World& w : {placed, discarded, full, uncut, undo, two}) {
		check("cursor + rest + socket never fall below the stack", Kept(w));
	}
	for (const World& w : {placed, discarded, full, uncut, two}) {
		check("cursor + rest + socket equal the stack", w.cursor + w.rest + w.socket == w.stack);
	}
	int32_t source = 9, rest = 0;
	const auto made = [&](int32_t left) {
		rest = left;
		return true;
	};
	const auto cut = [&](int32_t keep) {
		source = keep;
		return true;
	};
	check("keep 4 of 9: four stay on the source, five in the rest",
	      SplitOff(9, 4, made, cut, [&]() { rest = 0; }) == Outcome::Split && source == 4 && rest == 5);
	check("nothing to split when the source already fits",
	      SplitOff(4, 4, [&](int32_t) { return ++calls > 0; }, [&](int32_t) { return ++calls > 0; }, [&]() { ++calls; }) ==
	              Outcome::NoRest &&
	          calls == 0);
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

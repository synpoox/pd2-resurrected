// Host self-check of common/stash_stack.h (#1537, #2616).
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target stash_stack_check
#include "socket_stack.h"
#include "stash_stack.h"

#include <cstdio>

int main() {
	using namespace pd2::stashstack;
	int fail = 0;
	const auto check = [&](const char* name, bool ok) { std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name); fail += ok ? 0 : 1; };
	check("a single with no quantity stat is one item", Units(0) == 1);
	check("a stack of 12 is 12 items", Units(12) == 12);
	const auto is = [](TopUp t, int32_t added, int32_t left) { return t.added == added && t.left == left; };
	check("50 onto 250 adds 5, leaves 45", is(TopUpOf(250, 50, 255), 5, 45));
	check("10 onto 255 is refused (0 added)", is(TopUpOf(255, 10, 255), 0, 10));
	check("5 onto 250 adds 5, leaves 0", is(TopUpOf(250, 5, 255), 5, 0));
	check("50 onto 50 fits whole under 255", is(TopUpOf(50, 50, 255), 50, 0));
	check("50 onto 50 under 99 adds 49, leaves 1", is(TopUpOf(50, 50, 99), 49, 1));
	check("a single onto 254 fits", is(TopUpOf(254, 1, 255), 1, 0));
	check("a single onto 255 is refused", is(TopUpOf(255, 1, 255), 0, 1));
	check("a limit past 255 is clamped", is(TopUpOf(250, 50, 999), 5, 45));
	check("50 onto 250 is refused (it does not fit whole)", !Takes(250, 50, 255));
	check("5 onto 250 is taken", Takes(250, 5, 255));
	check("10 onto 255 is refused", !Takes(255, 10, 255));
	check("an empty cell takes a stack within the limit", Takes(0, 99, 99) && !Takes(0, 100, 99));
	check("no limit key is 99", LimitOf(-1) == 99);
	check("a limit of 300 is 255", LimitOf(300) == 255);
	check("a limit of 120 stays", LimitOf(120) == 120);
	// One click, the deferred split (ran: it was not discarded), then a second click. D2R detaches the source before its
	// add and a short add loses it (game check), so the plugin only lets a whole fit reach the add.
	struct World {
		int32_t slot, source, rest, updates;
	};
	struct Faults {
		bool discarded = false, fullInventory = false, addFails = false;
	};
	const auto click = [](World& w, int32_t limit, Faults f) {
		const TopUp t = TopUpOf(static_cast<uint8_t>(w.slot), w.source, limit);
		if (!Takes(static_cast<uint8_t>(w.slot), w.source, limit)) {  // refused before the source moves
			if (!f.discarded && t.added > 0) {
				pd2::socketstack::SplitOff(
				    w.source, t.added,
				    [&](int32_t left) {
					    if (f.fullInventory) {
						    return false;
					    }
					    w.rest += left;
					    return true;
				    },
				    [&](int32_t keep) {
					    w.source = keep;
					    return true;
				    },
				    [&]() {});
			}
			return false;
		}
		if (f.addFails) {  // the first native add failing leaves the source where it was (nothing detached yet)
			return false;
		}
		int32_t added = 0;
		const bool done = FinishTopUp(
		    w.source, w.source,
		    [&]() {
			    ++added;
			    return true;
		    },
		    [&]() { ++w.updates; }, [&](int32_t) {});
		w.slot += added + 1;
		w.updates += 1;
		w.source = done ? 0 : w.source;
		return done;
	};
	const auto run = [&](int32_t slot, int32_t source, int32_t limit, Faults f, bool again = true) {
		World w {slot, source, 0, 0};
		if (!click(w, limit, f) && again) {
			click(w, limit, {});  // the second click
		}
		return w;
	};
	const auto whole = run(250, 5, 255, {});
	check("a whole fit lands in one click with one update per unit", whole.slot == 255 && whole.source == 0 && whole.updates == 5);
	const auto split = run(250, 50, 255, {});
	check("a stack that does not fit is split: five into the tab, 45 back in the inventory",
	      split.slot == 255 && split.source == 0 && split.rest == 45);
	const auto review = run(4, 3, 5, {});
	check("limit 5: four in the tab plus three gives five and two back", review.slot == 5 && review.rest == 2 && review.source == 0);
	const auto discarded = run(250, 50, 255, {.discarded = true}, false);
	check("discarded split work (session change, disconnect) leaves the stack whole",
	      discarded.slot == 250 && discarded.source == 50 && discarded.rest == 0);
	const auto full = run(250, 50, 255, {.fullInventory = true}, false);
	check("no room for the rest leaves the stack whole", full.slot == 250 && full.source == 50 && full.rest == 0);
	const auto failed = run(250, 5, 255, {.addFails = true});
	check("a failed first add leaves the source whole, so the next click deposits all of it", failed.slot == 255 && failed.source == 0);
	const auto emptyOversized = run(0, 120, 99, {});
	check("an empty cell takes 99 of 120 after the split, 21 back", emptyOversized.slot == 99 && emptyOversized.rest == 21);
	const auto atLimit = run(255, 10, 255, {});
	check("a full slot refuses with no split", atLimit.slot == 255 && atLimit.source == 10 && atLimit.rest == 0);
	const auto kept = [](const World& w, int32_t slot, int32_t source) { return w.slot - slot + w.source + w.rest == source; };
	check("every unit is in the tab, on the source or in the rest",
	      kept(whole, 250, 5) && kept(split, 250, 50) && kept(review, 4, 3) && kept(discarded, 250, 50) && kept(full, 250, 50) &&
	          kept(failed, 250, 5) && kept(emptyOversized, 0, 120) && kept(atLimit, 255, 10));
	// FinishTopUp's short add: unit k of 10 fails; the source keeps the units not added and each added unit was published
	int32_t adds = 0, published = 0, keptBack = -1;
	const bool shortDone = FinishTopUp(
	    10, 10, [&]() { return ++adds < 4; }, [&]() { ++published; }, [&](int32_t left) { keptBack = left; });
	check("a short add at unit 5 of 10 keeps 6 on the source", !shortDone && keptBack == 6 && published == 4 && adds == 4);
	keptBack = -1;
	published = 0;
	const bool plannedShort = FinishTopUp(10, 7, [&]() { return true; }, [&]() { ++published; }, [&](int32_t left) { keptBack = left; });
	check("a plan of 7 of 10 publishes the last unit and keeps 3", !plannedShort && keptBack == 3 && published == 7);
	keptBack = -1;
	check("a full plan keeps nothing back", FinishTopUp(4, 4, [&]() { return true; }, [&]() {}, [&](int32_t left) { keptBack = left; }) &&
	                                            keptBack == -1);
	// #2656: D2RCore's add stops at its own cap (5) below the limit the fit check used (10). 6 onto 3 passed Takes, so the
	// top-up must still land all 6 and keep nothing back on the detached source, which the put-back would lose.
	uint8_t cell = 3;
	const auto coreAdd = [&]() { return cell < 5 ? (++cell, true) : false; };
	keptBack = -1;
	published = 0;
	const bool mismatched = Takes(cell, 6, 10) && coreAdd() &&
	                        FinishTopUp(6, TopUpOf(static_cast<uint8_t>(cell - 1), 6, 10).added, [&]() { return AddUnit(&cell, 10, coreAdd); },
	                                    [&]() { ++published; }, [&](int32_t left) { keptBack = left; });
	check("D2RCore's add capped below the limit still tops 3 up to 9 with nothing lost", mismatched && cell == 9 && keptBack == -1 &&
	                                                                                        published == 5);
	cell = 10;
	check("the plugin's own limit still stops the byte", !AddUnit(&cell, 10, [] { return false; }) && cell == 10);
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

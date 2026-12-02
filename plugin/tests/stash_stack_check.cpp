// Host self-check of common/stash_stack.h (#1537, #2616, #2656).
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
		int32_t coreCap = 255;  // where D2RCore's add refuses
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
			    if (w.slot + added + 1 >= f.coreCap) {
				    return false;
			    }
			    ++added;
			    return true;
		    },
		    [&]() { ++w.updates; }, [&](int32_t) {});
		w.slot += added + 1;
		w.updates += 1;
		w.source = 0;  // the caller destroys the source, and a short add's put-back loses it (game check, #2616)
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
	// #2656: D2RCore's own limit. The bytes of its count getter (0x3a0f20) and add (0x8262db) in D2RCore 0x6ab37824
	const uint8_t getter[] = {0x55, 0x56, 0x48, 0x83, 0xec, 0x28, 0x48, 0x8d, 0x6c, 0x24, 0x20, 0x48, 0xc7, 0x45, 0x00, 0xfe, 0xff, 0xff,
	                          0xff, 0x40, 0xb6, 0x63, 0x48, 0x85, 0xc9, 0x74, 0x22, 0xff, 0x15, 0xcf, 0xf6, 0x35, 0x00, 0x90, 0x48, 0x85,
	                          0xc0, 0x74, 0x16, 0x8b, 0x0d, 0xd3, 0xca, 0x35, 0x00, 0x31, 0xd2, 0x39, 0x88, 0x9c, 0x00, 0x00, 0x00, 0xbe,
	                          0x63, 0x00, 0x00, 0x00, 0x0f, 0x42, 0xf2, 0x89, 0xf0, 0x48, 0x83, 0xc4, 0x28, 0x5e, 0x5d, 0xc3};
	const uint8_t add[] = {0x8b, 0x15, 0x3f, 0x77, 0xed, 0xff, 0x8b, 0x88, 0x9c, 0x00, 0x00, 0x00, 0x39, 0xd1, 0x73, 0x1d, 0xff, 0xc1};
	const uint64_t dword = RipTarget(getter, sizeof getter, 0x3a0f20, CoreCountLimit);
	check("the getter and the add load the same D2RCore dword", dword == 0x6fda20 && RipTarget(add, sizeof add, 0x8262db, CoreAddLimit) == dword);
	uint8_t changed[sizeof getter];
	for (size_t i = 0; i < sizeof getter; ++i) {
		changed[i] = getter[i];
	}
	changed[47] = 0x3b;  // cmp ecx,[rax+0x9c]: another compare is not D2RCore's limit
	check("a changed getter gives no limit", RipTarget(changed, sizeof changed, 0x3a0f20, CoreCountLimit) == 0);
	check("D2RCore's limit is at most the saved 255", CoreLimit(300) == 255 && CoreLimit(30) == 30);
	// The toml says 255 but D2RCore resolved 30: 20 onto 20 is refused before the source moves, then split to 10 for the next
	// click. With the toml's 255 the fit check took it and D2RCore's add stopped at 30, losing the other 10.
	const uint32_t coreDword = 30;  // the value at `dword`
	const auto capped = run(20, 20, CoreLimit(coreDword), {.coreCap = 30});
	check("D2RCore at 30: 20 onto 20 fills to 30 and keeps 10", capped.slot == 30 && capped.rest == 10 && kept(capped, 20, 20));
	const auto tomlLimit = run(20, 20, 255, {.coreCap = 30}, false);
	check("the toml's 255 against D2RCore's 30 would lose 10 (the bug)", tomlLimit.slot == 30 && !kept(tomlLimit, 20, 20));
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

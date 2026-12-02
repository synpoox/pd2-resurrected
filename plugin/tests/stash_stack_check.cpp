// Host self-check of common/stash_stack.h (#1537).
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target stash_stack_check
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
	check("local: 50 onto 250 is taken", Takes(250, 50, 255, true));
	check("not local: 50 onto 250 is refused", !Takes(250, 50, 255, false));
	check("not local: 5 onto 250 is taken", Takes(250, 5, 255, false));
	check("local: 10 onto 255 is refused", !Takes(255, 10, 255, true));
	check("no limit key is 99", LimitOf(-1) == 99);
	check("a limit of 300 is 255", LimitOf(300) == 255);
	check("a limit of 120 stays", LimitOf(120) == 120);
	// Match the native caller: after detaching the source, an add returning null puts it back.
	// The placement does not depend on deferred SDK work.
	const auto deposit = [](int32_t slot, int32_t source, int32_t limit, bool local, int32_t failAt) {
		// slot 0 is an empty cell, which skips the count check and adopts the source item itself
		struct Result { int32_t slot, source, updates; bool putBack, adopted; };
		Result result {slot, source, 0, false, false};
		if (slot == 0) {
			if (!EmptyCellTakes(false, source, limit)) {
				result.putBack = true;
				return result;
			}
			if (failAt == 1) {
				result.putBack = true;
				return result;
			}
			result = {source, 0, 1, false, true};  // the first update carries the whole count
			return result;
		}
		if (!Takes(static_cast<uint8_t>(slot), source, limit, local)) {
			return result;
		}
		const int32_t planned = TopUpOf(static_cast<uint8_t>(slot), source, limit).added;
		const auto addOne = [&]() {
			if (result.slot - slot + 1 == failAt) {
				return false;
			}
			++result.slot;
			return true;
		};
		if (!addOne()) {
			result.putBack = true;
			return result;
		}
		const auto publish = [&]() { ++result.updates; };
		const bool done = FinishTopUp(source, planned, addOne, publish, [&](int32_t left) { result.source = left; });
		if (done) {
			result.source = 0;
			publish();
		}
		result.putBack = !done;
		return result;
	};
	const auto firstAddFails = deposit(250, 5, 255, true, 1);
	check("first add failure leaves the source whole",
	      firstAddFails.slot == 250 && firstAddFails.source == 5 && firstAddFails.updates == 0 && firstAddFails.putBack);
	const auto shortAdd = deposit(250, 50, 255, true, 3);
	check("short add returns each unadded unit through native put-back",
	      shortAdd.slot == 252 && shortAdd.source == 48 && shortAdd.updates == 2 && shortAdd.putBack);
	const auto remoteShortAdd = deposit(250, 5, 255, false, 2);
	check("joined player's short add returns the original remainder to that player",
	      remoteShortAdd.slot == 251 && remoteShortAdd.source == 4 && remoteShortAdd.updates == 1 && remoteShortAdd.putBack);
	const auto capped = deposit(250, 50, 255, true, 0);
	check("local top-up fills the slot and returns the original remainder",
	      capped.slot == 255 && capped.source == 45 && capped.updates == 5 && capped.putBack);
	const auto whole = deposit(250, 5, 255, false, 0);
	check("a whole deposit publishes every increment and consumes the source",
	      whole.slot == 255 && whole.source == 0 && whole.updates == 5 && !whole.putBack);
	const auto remotePartial = deposit(250, 50, 255, false, 0);
	check("joined player's planned partial deposit is refused before the source moves",
	      remotePartial.slot == 250 && remotePartial.source == 50 && remotePartial.updates == 0 && !remotePartial.putBack);
	const auto emptyCell = deposit(0, 12, 99, true, 0);
	check("an empty cell adopts the source item with its count and one update",
	      emptyCell.adopted && emptyCell.slot == 12 && emptyCell.source == 0 && emptyCell.updates == 1);
	const auto emptyFails = deposit(0, 12, 99, true, 1);
	check("an empty cell whose add fails leaves the source whole",
	      !emptyFails.adopted && emptyFails.slot == 0 && emptyFails.source == 12 && emptyFails.putBack);
	const auto emptyOversized = deposit(0, 120, 99, true, 0);
	check("an empty cell refuses a stack past the limit before anything moves",
	      !emptyOversized.adopted && emptyOversized.slot == 0 && emptyOversized.source == 120 && emptyOversized.updates == 0);
	const auto occupiedOversized = deposit(4, 120, 99, true, 0);
	check("an occupied slot tops up a stack past the limit and puts the rest back on the source",
	      occupiedOversized.slot == 99 && occupiedOversized.source == 25 && occupiedOversized.updates == 95 && occupiedOversized.putBack);
	// the review's fixture: limit 5, four El in Runes, three on the source
	const auto reviewFixture = deposit(4, 3, 5, true, 0);
	check("limit 5: four in the tab plus three gives five and two back on the source",
	      reviewFixture.slot == 5 && reviewFixture.source == 2 && reviewFixture.putBack);
	const auto joinedRefused = deposit(4, 3, 5, false, 0);
	check("limit 5: a joined player's three onto four is refused whole",
	      joinedRefused.slot == 4 && joinedRefused.source == 3 && joinedRefused.updates == 0 && !joinedRefused.putBack);
	const auto joinedFits = deposit(4, 1, 5, false, 0);
	check("limit 5: a joined player's single that fits is taken", joinedFits.slot == 5 && joinedFits.source == 0);
	// conservation: what the tab gained plus what stayed on the source is the whole source
	const auto kept = [](const auto& r, int32_t slot, int32_t source) { return r.slot - slot + r.source == source; };
	check("every unit is in the tab or on the source",
	      kept(firstAddFails, 250, 5) && kept(shortAdd, 250, 50) && kept(remoteShortAdd, 250, 5) && kept(capped, 250, 50) &&
	          kept(whole, 250, 5) && kept(remotePartial, 250, 50) && kept(emptyCell, 0, 12) && kept(emptyFails, 0, 12) &&
	          kept(emptyOversized, 0, 120) && kept(occupiedOversized, 4, 120) && kept(reviewFixture, 4, 3) &&
	          kept(joinedRefused, 4, 3) && kept(joinedFits, 4, 1));
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

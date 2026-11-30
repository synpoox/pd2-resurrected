// Host self-check of plugin/common/event_link.h (#944).
//   cmake -S plugin -B plugin/build-checks && cmake --build plugin/build-checks --target event_link_check
#include "event_link.h"

#include <cstdio>
#include <cstdlib>

namespace el = pd2::event_link;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

struct Source {  // the source map's state the refusal must leave alone
	int items = 1;
	el::AreaId area{101, 1};
	el::Progress progress{};
};

int main() {
	// --- missing-capability refusal consumes nothing, source state stays stable
	el::AreaTracker tracker;
	Source src;
	tracker.Entered(src.area);
	tracker.MonsterDied(src.area);
	const el::Progress before = tracker.Get(src.area);
	const uint32_t need = el::Activation | el::AreaIdentity | el::MonsterSetup;
	{
		int consumed = 0;
		uint32_t missing = 0;
		CHECK("no provider: verdict NoProvider", el::Check(nullptr, need, &missing) == el::Verdict::NoProvider && missing == need);
		CHECK("no provider: refused, item not consumed", el::Activate(nullptr, need, [&] { ++consumed; src.items = 0; }) == el::Verdict::NoProvider && consumed == 0 && src.items == 1);
		const el::Provided partial{1, el::Activation};
		CHECK("partial provider: names the missing caps", el::Check(&partial, need, &missing) == el::Verdict::MissingCaps && missing == (el::AreaIdentity | el::MonsterSetup));
		CHECK("partial provider: refused, item not consumed", el::Activate(&partial, need, [&] { ++consumed; }) == el::Verdict::MissingCaps && consumed == 0);
		const el::Provided old{0, need};
		CHECK("old contract version: refused", el::Activate(&old, need, [&] { ++consumed; }) == el::Verdict::OldVersion && consumed == 0);
		CHECK("source state stable after every refusal", tracker.Get(src.area) == before && src.items == 1);
		const el::Provided full{el::ContractVersion + 1, need | el::Teardown};
		CHECK("newer provider supports the caller: accepted, consumed once", el::Activate(&full, need, [&] { ++consumed; }) == el::Verdict::Ok && consumed == 1);
	}
	// --- a second area is independent of the source
	{
		const el::AreaId dest{102, 1}, reused{101, 2};
		tracker.Entered(dest);
		tracker.MonsterDied(dest);
		tracker.MonsterDied(dest);
		tracker.Closed(dest);
		tracker.MonsterDied(dest);  // closed: ignored
		CHECK("destination progress counts and closes on its own", tracker.Get(dest).monstersKilled == 2 && tracker.Get(dest).closed);
		CHECK("source progress unchanged by the destination", tracker.Get(src.area) == before);
		tracker.Entered(reused);
		CHECK("same level id in a new session is a different area", tracker.Get(reused).monstersKilled == 0);
		tracker.Opened(dest);  // slot reuse: the next map opens in the same level id
		tracker.MonsterDied(dest);
		CHECK("slot reuse: a fresh open resets a closed entry", tracker.Get(dest).monstersKilled == 1 && !tracker.Get(dest).closed);
	}
	CHECK("marker layer is event metadata, layer 0 is not", el::IsEventMetadata(el::MarkerLayer) && !el::IsEventMetadata(0));
	std::printf("\n%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

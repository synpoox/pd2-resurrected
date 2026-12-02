// Host self-check of common/cube_leftover.h (#2129).
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target cube_leftover_check
#include "cube_leftover.h"

#include <cstdint>
#include <cstdio>

namespace {

using namespace pd2::cubeleftover;

// 3 El -> Eld on a stack of 5 El, as the host runs it: refused before the executor, or the executor takes the stack whole
// and the queued job makes the rest back. Returns the El the player has afterwards.
struct Press {
	uint32_t el;
	bool refused;
};

auto Transmute(Gate& gate, Owner owner) -> Press {
	constexpr uint32_t stack = 5, need = 3;
	uint32_t ticket = 0;
	if (!MayConsume(owner) || !gate.Begin(ticket)) {
		return {stack, true};
	}
	return {gate.Finish(ticket) ? Back(stack, stack - need, 0) : 0, false};
}

}  // namespace

int main() {
	int fail = 0;
	const auto check = [&](const char* name, bool ok) { std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name); fail += ok ? 0 : 1; };
	constexpr uint32_t host = 1, joined = 2;
	check("the host's own press is local", OwnerOf(host, host, false) == Owner::Local);
	check("a remote press with a named peer is named", OwnerOf(joined, host, true) == Owner::Named);
	check("a remote press with no peer is unknown", OwnerOf(joined, host, false) == Owner::Unknown);
	check("local and named may consume, unknown may not",
	      MayConsume(Owner::Local) && MayConsume(Owner::Named) && !MayConsume(Owner::Unknown));

	check("a stack taken whole gets its rest back", Back(5, 2, 0) == 2);
	check("a stack the row kept whole gets nothing", Back(5, 2, 5) == 0);
	check("a stack cut to 1 gets what it lost", Back(5, 4, 1) == 4);

	{
		Gate gate;
		const Press p = Transmute(gate, Owner::Local);
		check("local: 3 used + 2 back is the stack of 5", !p.refused && 3 + p.el == 5 && !gate.Busy());
	}
	{
		Gate gate;
		const Press p = Transmute(gate, Owner::Named);
		check("remote named: 3 used + 2 back is the stack of 5", !p.refused && 3 + p.el == 5 && !gate.Busy());
	}
	{
		Gate gate;
		const Press p = Transmute(gate, Owner::Unknown);
		check("remote unknown: refused before the executor, the 5 El stay", p.refused && p.el == 5 && !gate.Busy());
	}
	{
		Gate gate;
		uint32_t a = 0, b = 0;
		check("one batch at a time", gate.Begin(a) && !gate.Begin(b));
		gate.Abort();
		check("a batch that could not be queued frees the gate", !gate.Busy() && gate.Begin(b));
	}
	{
		Gate gate;
		uint32_t old = 0, fresh = 0;
		gate.Begin(old);
		gate.Reset();  // a new game while the job is queued: the SDK drops it
		check("a session change frees the gate", !gate.Busy() && gate.Begin(fresh));
		check("the earlier session's job makes nothing", !gate.Finish(old));
		check("and leaves the new batch's gate shut", gate.Busy());
		check("the new batch's job frees it", gate.Finish(fresh) && !gate.Busy());
		const Press p = Transmute(gate, Owner::Local);
		check("a press after the session change is not locked out", !p.refused && 3 + p.el == 5);
	}
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

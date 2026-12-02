// Host self-check of common/cube_leftover.h (#2129, #2658).
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target cube_leftover_check
#include "cube_leftover.h"

#include <cstdint>
#include <initializer_list>
#include <cstdio>

namespace {

using namespace pd2::cubeleftover;

// 3 El -> Eld on a stack of 50 El, as the host runs it: the press defers the row to a job, and the job takes the stack
// whole and makes the rest back in the same callback, or does nothing.
constexpr uint32_t Stack = 50, Need = 3;

struct World {
	uint32_t el = Stack;  // in the presser's cube
	uint32_t eld = 0;
};

// The executor hook: Run, Defer (a ticket queued), or Refuse
auto PressOnce(World& world, Gate& gate, Owner owner, bool localHandle, bool inJob, uint32_t& ticket) -> Press {
	const Press press = OnPress(world.el != Need, inJob, owner, localHandle);
	if (press == Press::Defer && !gate.Begin(ticket)) {
		return Press::Refuse;
	}
	if (press == Press::Run) {
		const uint32_t rest = world.el - Need;
		world.el = 0;  // D2R's executor takes the stack whole
		++world.eld;
		world.el += Back(Stack, rest, 0);  // the same callback makes the rest back
	}
	return press;
}

struct Job {
	bool game = true, player = true, handle = true, sameRow = true;
};

// The queued job, one update later
void RunJob(World& world, Gate& gate, uint32_t ticket, Owner owner, Job job) {
	if (!gate.Live(ticket)) {
		return;
	}
	if (JobRuns(job.game, job.player, job.handle) && job.sameRow) {
		uint32_t unused = 0;
		PressOnce(world, gate, owner, true, true, unused);
	}
	gate.Finish(ticket);
}

auto Conserved(const World& w) -> bool {
	return w.el + Need * w.eld == Stack;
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

	check("a row that leaves nothing runs in the press", OnPress(false, false, Owner::Unknown, false) == Press::Run);
	check("a partial stack is deferred, nothing consumed in the press", OnPress(true, false, Owner::Named, false) == Press::Defer);
	check("the job's own run goes to the executor", OnPress(true, true, Owner::Named, false) == Press::Run);
	check("no peer: refused", OnPress(true, false, Owner::Unknown, true) == Press::Refuse);
	check("local with no handle yet: refused", OnPress(true, false, Owner::Local, false) == Press::Refuse);

	for (const Owner owner : {Owner::Local, Owner::Named}) {
		const char* who = owner == Owner::Local ? "local" : "remote";
		char name[160];
		{
			World w;
			Gate gate;
			uint32_t ticket = 0;
			const Press p = PressOnce(w, gate, owner, true, false, ticket);
			const bool untouched = w.el == Stack && w.eld == 0;
			RunJob(w, gate, ticket, owner, {});
			std::snprintf(name, sizeof(name), "%s: the press consumes nothing, the job makes Eld and 47 El back", who);
			check(name, p == Press::Defer && untouched && w.el == Stack - Need && w.eld == 1 && Conserved(w) && !gate.Busy());
		}
		{
			World w;
			Gate gate;
			uint32_t ticket = 0;
			PressOnce(w, gate, owner, true, false, ticket);
			gate.Reset();  // the player left or the session changed: the SDK drops the job
			std::snprintf(name, sizeof(name), "%s: a dropped job leaves the stack whole", who);
			check(name, w.el == Stack && w.eld == 0 && !gate.Busy());
			RunJob(w, gate, ticket, owner, {});  // were it to run anyway
			std::snprintf(name, sizeof(name), "%s: a stale job runs nothing", who);
			check(name, w.el == Stack && w.eld == 0);
		}
		for (const Job job : {Job {.game = false}, Job {.player = false}, Job {.handle = false}, Job {.sameRow = false}}) {
			World w;
			Gate gate;
			uint32_t ticket = 0;
			PressOnce(w, gate, owner, true, false, ticket);
			RunJob(w, gate, ticket, owner, job);
			std::snprintf(name, sizeof(name), "%s: job with game %d unit %d handle %d row %d leaves the stack whole", who, job.game,
			              job.player, job.handle, job.sameRow);
			check(name, w.el == Stack && w.eld == 0 && !gate.Busy());
		}
		{
			World w;
			Gate gate;
			uint32_t first = 0, second = 0;
			PressOnce(w, gate, owner, true, false, first);
			gate.Reset();
			PressOnce(w, gate, owner, true, false, second);  // pressed again in the new session
			RunJob(w, gate, first, owner, {});               // the old job, if it ever ran
			RunJob(w, gate, second, owner, {});
			RunJob(w, gate, second, owner, {});              // and no job runs twice
			std::snprintf(name, sizeof(name), "%s: stale and repeated jobs make one Eld, no duplicate", who);
			check(name, w.eld == 1 && Conserved(w) && !gate.Busy());
		}
	}
	{
		World w;
		Gate gate;
		uint32_t ticket = 0, other = 0;
		PressOnce(w, gate, Owner::Named, true, false, ticket);
		check("a second press before the job runs is refused", PressOnce(w, gate, Owner::Named, true, false, other) == Press::Refuse);
		RunJob(w, gate, ticket, Owner::Named, {});
		check("and the stack counts once", w.eld == 1 && Conserved(w));
	}
	{
		Gate gate;
		uint32_t a = 0, b = 0;
		check("one batch at a time", gate.Begin(a) && !gate.Begin(b));
		check("a batch that could not be queued frees the gate", gate.Finish(a) && !gate.Busy() && gate.Begin(b));
	}
	{
		Gate gate;
		uint32_t old = 0, fresh = 0;
		gate.Begin(old);
		gate.Reset();
		check("a session change frees the gate", !gate.Busy() && gate.Begin(fresh));
		check("the earlier session's job is not live", !gate.Live(old) && gate.Live(fresh));
		check("its Finish leaves the new batch's gate shut", !gate.Finish(old) && gate.Busy());
		check("the new batch's job frees it", gate.Finish(fresh) && !gate.Busy());
		gate.Reset();
		check("a Reset with nothing in flight keeps the gate open", !gate.Busy() && gate.Begin(fresh));
	}
	{
		// Corruption with wss x5: step 1 keeps wss x4, step 2 (the outcome row) keeps nothing; both stay in the batch
		int batch[3] = {};
		int count = 0;
		const int step1[] = {4}, step2[] = {7};
		check("step 1's leftover is kept", Append(batch, count, 3, step1, 1) && count == 1 && batch[0] == 4);
		check("a row that keeps nothing leaves the batch as it is", Append(batch, count, 3, step2, 0) && count == 1);
		check("step 2's leftover joins step 1's, not over it",
		      Append(batch, count, 3, step2, 1) && count == 2 && batch[0] == 4 && batch[1] == 7);
		const int many[] = {1, 2};
		check("a batch with no room refuses and adds nothing", !Append(batch, count, 3, many, 2) && count == 2);
	}
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

// PD2's stacks in the RotW stash tabs (Gems, Materials, Runes; #1537). A tab slot is one item with a count byte (item
// data +0x9c, at most 255, saved as 8 bits) that D2R's deposit raises by one and its withdraw lowers by one, handing out a
// new single. PD2 makes gems, runes and the other AdvancedStashStackable rows stackable, so a deposited stack of 12
// counted as one and 11 were lost. On a top-up, the server sends one update for each add that actually succeeds.
// D2R detaches the source before the add, and a null add does not get it back (game check, #2616), so only a stack that
// fits whole is taken: one that does not is refused before it moves and split to what fits for the next click (#2616,
// QueueStackSplit in socket_rules.cpp).
//
// The deposit (93847: 0x4f92f0, drag and Ctrl-click alike, logged in game) runs on the server:
//   count  0x4f9898: (slot item) -> u8 through a D2RLoader .maho thunk, then compare against 99.
//   add    0x4f9cd3: (stash proxy, item class) -> slot item through another .maho thunk, +1.
//          The caller destroys the detached source only on the successful top-up path (0x4f9ea7).
//          A null slot takes a put-back path (0x4f9cf8) that loses the detached source (game check, #2616).
// No PluginSDK service sees these tabs (its stash moves cover the normal grids only).
// The deposited item and the caller's frame live only in rbx / rbp, which C++ cannot read, so each thunk slot goes to
// a 20-byte stub that copies rbx and rbp into r8 / r9 (unused by both calls) and jumps to the C++ wrapper; the wrapper
// tells the deposit's call from the others (the withdraw's undo paths) by its return address.
#include "stash_stacks.h"

#include "item_rules.h"
#include "log.h"
#include "pd2_engine.h"
#include "sig_hook.h"
#include "socket_rules.h"
#include "stash_stack.h"

#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include <intrin.h>

#include <atomic>
#include <cstdio>
#include <cstring>

namespace {

using d2r::Unit;
using namespace pd2::stashstack;

// The deposit function spills argument 2 (the depositing player) at [rsp+0x68], which Depositor reads below.
constexpr const char* DepositPattern =
    "40 55 53 56 57 41 54 41 55 41 56 41 57 48 8d 6c 24 f8 48 81 ec 08 01 00 00 48 8b 05 ?? ?? ?? ?? 48 33 c4 48 89 45 f8 8b 45 70 "
    "48 89 54 24 68";
constexpr uint8_t DepositEntry[] = {0x40, 0x55, 0x53, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57,
                                    0x48, 0x8d, 0x6c, 0x24, 0xf8};
sigscan::Entry DepositPrologue {"StashTabDepositPrologue", "stash tabs", sigscan::Kind::Code, 0, 0, DepositPattern};

sigscan::Entry CountCheckSite {"StashTabCountCheck", "stash tabs", sigscan::Kind::Code, 0, 0,
                               "45 84 e4 0f 84 ?? ?? ?? ?? 48 8b c8 e8 ?? ?? ?? ?? 3c 63 0f 82"};
constexpr uint32_t CountCheckCall = 12;
// the add call, and after it the caller's own update send: `mov rcx,[rbp-0x78] / mov r8,r15 / ... mov rdx,rdi / ...
// mov [rsp+0x20],2 / call` with the position dwords at rbp-0x50, -0x4c, -0x44, -0x48 (93847: 0x4f9cd3, 0x4f9eed)
sigscan::Entry ServerAddSite {"StashTabServerAdd", "stash tabs", sigscan::Kind::Code, 0, 0,
                              "41 8b d7 48 8b cf e8 ?? ?? ?? ?? 4c 8b f8 48 85 c0 0f 85 ?? ?? ?? ?? "
                              "44 8d 48 01 40 88 74 24 20 4c 8d 45 98 49 8b ce 48 8d 55 b0 e8 ?? ?? ?? ?? 84 c0"};
constexpr uint32_t ServerAddCall = 6;
// The caller's own update send, which also checks the frame: `mov edx,1 / mov rcx,r15 / call SetItemSending / mov eax,[rbp-0x48]
// / mov r9d,0x2000 / ... / the position dwords at rbp-0x50, -0x4c, -0x44, -0x48 / mov [rsp+0x20],2 / call SendItem / xor edx,edx
// / mov rcx,r15 / call SetItemSending` (93847: 0x4f9eac). The three calls give the engine functions, so nothing is a fixed RVA:
//   SendItem (game, owner, item, flags, mode, 4 position dwords): item update to clients
//   SetItemSending (item, on): the caller brackets its 0x2000 send with it
constexpr const char* SendPattern =
    "ba 01 00 00 00 49 8b cf e8 ?? ?? ?? ?? 8b 45 b8 41 b9 00 20 00 00 48 8b 4d 88 4d 8b c7 89 44 24 40 48 8b d7 8b 45 bc 89 44 "
    "24 38 8b 45 b4 89 44 24 30 8b 45 b0 89 44 24 28 c7 44 24 20 02 00 00 00 e8 ?? ?? ?? ?? 33 d2 49 8b cf e8 ?? ?? ?? ??";
sigscan::Entry SetSendingOnCall {"StashTabSetSendingOn", "stash tabs", sigscan::Kind::Rip, 9, 13, SendPattern};
sigscan::Entry SendItemCall {"StashTabSendItem", "stash tabs", sigscan::Kind::Rip, 66, 70, SendPattern};
sigscan::Entry SetSendingOffCall {"StashTabSetSendingOff", "stash tabs", sigscan::Kind::Rip, 76, 80, SendPattern};
constexpr int32_t CountByte = 0x9c;  // item data

using DepositFn = void (*)(void*, Unit*, uint32_t, uint32_t, uint32_t, uint32_t, int32_t) noexcept;
DepositFn g_deposit = nullptr;
bool g_stacksReady = false;
using CountFn = uint8_t (*)(Unit* slotItem) noexcept;
using AddFn = Unit* (*)(void* proxy, uint64_t itemClass) noexcept;
using SendFn = void (*)(void* game, void* owner, Unit* item, uint32_t flags, uint32_t mode, uint32_t a, uint32_t b, uint32_t c,
                        uint32_t d) noexcept;
CountFn g_count = nullptr;
AddFn g_add = nullptr;
uint64_t g_countCheckReturn = 0, g_serverAddReturn = 0;
std::atomic<uint32_t> g_deposits {0}, g_refused {0}, g_splits {0}, g_emptyCells {0};
const volatile uint32_t* g_coreLimit = nullptr;  // D2RCore's set_materials_limit, found at install (CoreCountLimit)
std::atomic<int32_t> g_cap {TabMax};               // lowered to the count where D2RCore's add refused anyway
std::atomic<bool> g_capWarned {false};

// D2RCore's limit now, so the fit check and D2RCore's add always agree (#2656)
auto Limit() noexcept -> int32_t {
	const int32_t core = g_coreLimit != nullptr ? CoreLimit(*g_coreLimit) : 0;
	const int32_t cap = g_cap.load();
	return core < cap ? core : cap;
}

auto Quantity(Unit* item) noexcept -> int32_t {
	return item == nullptr ? 0 : d2r::Engine<int32_t (*)(Unit*, int32_t, int32_t) noexcept>(d2r::rva::UnitStat)(
	                               item, d2r::rva::StatQuantity, 0);
}

auto CountField(Unit* slot) noexcept -> uint8_t* {
	auto* data = slot != nullptr ? d2r::Engine<uint8_t* (*)(Unit*) noexcept>(d2r::rva::UnitItemData)(slot) : nullptr;
	return data != nullptr ? data + CountByte : nullptr;
}

// A stack that does not fit whole stays where it is, and is split to what fits (`keep`) in a later game update
void Refuse(Unit* player, uint32_t itemId, int32_t keep) noexcept {
	const bool split = player != nullptr && keep > 0 && QueueStackSplit(d2r::At<uint32_t>(player, d2r::rva::UnitIdField), itemId, keep);
	(split ? g_splits : g_refused).fetch_add(1);
}

void Deposit(void* game, Unit* player, uint32_t itemId, uint32_t stashId, uint32_t ownerId, uint32_t position,
             int32_t access) noexcept {
	const auto find = d2r::Engine<Unit* (*)(void*, int32_t, uint32_t) noexcept>(d2r::sig::FindUnit);
	const int32_t units = Units(Quantity(game != nullptr ? find(game, 4, itemId) : nullptr));
	if (!g_stacksReady && units > 1) {
		g_refused.fetch_add(1);
		return;
	}
	// past the limit even an empty cell cannot take it, and an empty cell skips Count: refuse here, before the source moves
	if (const TopUp t = TopUpOf(0, units, Limit()); g_stacksReady && t.left > 0) {
		Refuse(player, itemId, t.added);
		return;
	}
	g_deposit(game, player, itemId, stashId, ownerId, position, access);
}

// The depositing player: the deposit function's own second argument, which its prologue spills to [rsp+0x68] (rsp =
// rbp-0x100, so rbp-0x98; DepositPrologue checks the bytes at install); the item's own owner id reads -1 by then.
auto Depositor(const uint8_t* rbp) noexcept -> Unit* {
	return *reinterpret_cast<Unit* const*>(rbp - 0x98);
}

auto Count(Unit* slotItem, uint64_t, Unit* rbx, uint8_t* rbp) noexcept -> uint8_t {
	if (!g_stacksReady || reinterpret_cast<uint64_t>(_ReturnAddress()) != g_countCheckReturn) {
		return g_count(slotItem);
	}
	// the deposit check: the slot's own count byte (D2RCore's getter read 0 for a slot of 1 in game)
	const auto* field = CountField(slotItem);
	const uint8_t count = field != nullptr ? *field : 0;
	// D2R compares the returned byte with a fixed 99 (`cmp al,0x63; jb`), whatever set_materials_limit says, so answer 0
	// while the slot takes the whole stack under D2RCore's limit and 255 when it does not (#1767, #2616)
	const int32_t limit = Limit();
	if (!Takes(count, Quantity(rbx), limit)) {
		Refuse(Depositor(rbp), rbx != nullptr ? d2r::At<uint32_t>(rbx, d2r::rva::UnitIdField) : 0, TopUpOf(count, Quantity(rbx), limit).added);
		return 255;
	}
	return 0;
}

auto Add(void* proxy, uint64_t itemClass, Unit* rbx, uint8_t* rbp) noexcept -> Unit* {
	const bool deposit = g_stacksReady && reinterpret_cast<uint64_t>(_ReturnAddress()) == g_serverAddReturn;
	const int32_t wanted = deposit ? Units(Quantity(rbx)) : 1;
	Unit* slot = g_add(proxy, itemClass);
	if (!deposit || slot == nullptr) {
		return slot;
	}
	if (wanted == 1) {
		g_deposits.fetch_add(1);
		return slot;
	}
	auto* count = CountField(slot);
	if (slot == rbx && count != nullptr) {
		// The new slot owns this very item. Its first update carries the count byte to the client. Deposit refused a stack
		// past Limit() before the source moved, so the byte stays within D2RCore's limit.
		*count = static_cast<uint8_t>(wanted);
		g_deposits.fetch_add(1);
		g_emptyCells.fetch_add(1);
		return slot;
	}
	const uint8_t first = count == nullptr ? 0 : *count;
	const int32_t units = TopUpOf(first > 0 ? first - 1 : 0, wanted, Limit()).added;
	void* const game = *reinterpret_cast<void**>(rbp - 0x78);
	const auto at = [rbp](int32_t off) { return *reinterpret_cast<uint32_t*>(rbp + off); };
	const auto publish = [&]() {
		d2r::Engine<void (*)(Unit*, int32_t) noexcept>(SetSendingOnCall.rva)(slot, 1);
		d2r::Engine<SendFn>(SendItemCall.rva)(game, proxy, slot, 0x2000, 2, at(-0x50), at(-0x4c), at(-0x44), at(-0x48));
		d2r::Engine<void (*)(Unit*, int32_t) noexcept>(SetSendingOffCall.rva)(slot, 0);
	};
	const auto keepSource = [rbx](int32_t left) {
		d2r::Engine<void (*)(Unit*, int32_t, int32_t, int32_t) noexcept>(d2r::sig::SetUnitStat)(
		    rbx, d2r::rva::StatQuantity, left, 0);
	};
	int32_t lost = 0;
	const bool allAdded = FinishTopUp(
	    wanted, units, [&]() { return g_add(proxy, itemClass) != nullptr; }, publish,
	    [&](int32_t left) {
		    keepSource(left);
		    lost = left;
	    });
	g_deposits.fetch_add(1);
	if (!allAdded && count != nullptr) {
		// Takes used D2RCore's own limit, so D2RCore refused for another reason: later fit checks stop at this count (#2656)
		g_cap = *count;
		if (!g_capWarned.exchange(true)) {
			plog::Warn("stash tabs: D2RCore's add stopped at %d (limit %d): a deposit lost %d of %d units; deposits now stop at %d", *count,
			           CoreLimit(*g_coreLimit), lost, wanted, *count);
		}
	}
	return allAdded ? slot : nullptr;
}

// mov r8,rbx / mov r9,rbp / jmp [rip+0] / target
auto MakeStub(const void* target) noexcept -> uint64_t {
	static uint8_t* page = nullptr;
	static size_t used = 0;
	constexpr uint8_t Head[] = {0x49, 0x89, 0xd8, 0x49, 0x89, 0xe9, 0xff, 0x25, 0, 0, 0, 0};
	if (page == nullptr) {
		page = static_cast<uint8_t*>(VirtualAlloc(nullptr, 4096, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE));
		if (page == nullptr) {
			return 0;
		}
	}
	uint8_t* stub = page + used;
	DWORD old = 0;
	if (!VirtualProtect(page, 4096, PAGE_READWRITE, &old)) {
		return 0;
	}
	std::memcpy(stub, Head, sizeof(Head));
	std::memcpy(stub + sizeof(Head), &target, sizeof(target));
	used += 32;
	if (!VirtualProtect(page, 4096, PAGE_EXECUTE_READ, &old)) {
		return 0;
	}
	FlushInstructionCache(GetCurrentProcess(), stub, 32);
	return reinterpret_cast<uint64_t>(stub);
}

}  // namespace

auto InstallStashStacks(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> bool {
	// Both slots are .maho thunk slots the loader owns on 1.4.0 (IncrementAdvancedStashItemQuantity and its count twin).
	// D2R's own deposit would count a stack as one and lose the rest (#2694), so only the D2R.exe entry hook goes in: with
	// g_stacksReady false, Deposit refuses every stack before it moves and singles deposit natively.
	if (LoaderOwnsThunkSlots()) {
		const bool guard = d2r::sig::FindUnit.state == sigscan::State::Ok &&
		                   sigscan::HookBySignature(context, "StashTabDeposit", DepositPattern, 0, DepositEntry, sizeof(DepositEntry), &Deposit,
		                                            &g_deposit);
		std::snprintf(report, reportSize, guard ? "stash tabs refuse stacks (loader 1.4 owns IncrementAdvancedStashItemQuantity)"
		                                        : "stash tabs FAILED (stack guard not installed)");
		plog::Info("%s", report);
		return false;
	}
	sigscan::Entry* const own[] = {&CountCheckSite, &ServerAddSite, &SetSendingOnCall, &SendItemCall, &SetSendingOffCall,
	                               &DepositPrologue};
	sigscan::Resolve(own, 6, context->exeBase, nullptr, 0);
	for (const sigscan::Entry* e : own) {
		plog::Info("stash tabs: %s %s (rva 0x%llx)", e->name, sigscan::StateText(e->state), static_cast<unsigned long long>(e->rva));
	}
	if (SetSendingOnCall.rva == 0 || SendItemCall.rva == 0 || SetSendingOffCall.rva == 0 ||
	    SetSendingOnCall.rva != SetSendingOffCall.rva) {
		std::snprintf(report, reportSize, "stash tabs FAILED (send functions not found)");
		return false;
	}
	if (ThunkSlotRva(ServerAddSite, ServerAddCall) == 0 || ThunkSlotRva(CountCheckSite, CountCheckCall) == 0) {
		std::snprintf(report, reportSize, "stash tabs FAILED (call sites or thunks differ)");
		return false;
	}
	// Both sites must be in this function: Count reads its frame and Add relies on its null-slot path.
	const auto insideDeposit = [](const sigscan::Entry& site) {
		return DepositPrologue.rva != 0 && site.rva > DepositPrologue.rva && site.rva - DepositPrologue.rva < 0x1000;
	};
	if (!insideDeposit(CountCheckSite) || !insideDeposit(ServerAddSite) ||
	    d2r::sig::FindUnit.state != sigscan::State::Ok || d2r::sig::SetUnitStat.state != sigscan::State::Ok) {
		std::snprintf(report, reportSize, "stash tabs FAILED (deposit function or item access differs)");
		return false;
	}
	g_countCheckReturn = d2r::imageBase + CountCheckSite.rva + CountCheckCall + 5;
	g_serverAddReturn = d2r::imageBase + ServerAddSite.rva + ServerAddCall + 5;
	const uint64_t countStub = MakeStub(reinterpret_cast<const void*>(&Count));
	const uint64_t addStub = MakeStub(reinterpret_cast<const void*>(&Add));
	// Install the preflight first, so a partial installation refuses stacked deposits before touching the source.
	g_stacksReady =
	    countStub != 0 && addStub != 0 &&
	    sigscan::HookBySignature(context, "StashTabDeposit", DepositPattern, 0, DepositEntry, sizeof(DepositEntry), &Deposit, &g_deposit) &&
	    SwapThunkSlot(context, ServerAddSite, ServerAddCall, addStub, reinterpret_cast<uint64_t*>(&g_add)) &&
	    SwapThunkSlot(context, CountCheckSite, CountCheckCall, countStub, reinterpret_cast<uint64_t*>(&g_count));
	// D2RCore's limit, from the two functions the thunk slots called: both must load the same dword, or no stack is taken
	const auto limitIn = [](uint64_t fn, const auto& pattern) {
		return fn != 0 ? RipTarget(reinterpret_cast<const uint8_t*>(fn), 0x100, fn, pattern) : 0;
	};
	const uint64_t countLimit = limitIn(reinterpret_cast<uint64_t>(g_count), CoreCountLimit);
	const bool limitFound = countLimit != 0 && countLimit == limitIn(reinterpret_cast<uint64_t>(g_add), CoreAddLimit);
	g_coreLimit = limitFound ? reinterpret_cast<const volatile uint32_t*>(countLimit) : nullptr;
	if (limitFound) {
		plog::Info("stash stacks: D2RCore's set_materials_limit = %d", CoreLimit(*g_coreLimit));
	}
	g_stacksReady = g_stacksReady && limitFound;
	std::snprintf(report, reportSize, g_stacksReady ? "stash tabs take stacks whole" : limitFound ? "stash tabs FAILED (deposit hooks)" : "stash tabs FAILED (D2RCore's materials limit not found)");
	return g_stacksReady;
}

auto StashStackCounters(char* out, size_t size) noexcept -> void {
	std::snprintf(out, size, "stash tabs: %u stack deposits (%u into empty cells), %u refused as full, %u split to fit", g_deposits.load(),
	              g_emptyCells.load(), g_refused.load(), g_splits.load());
}

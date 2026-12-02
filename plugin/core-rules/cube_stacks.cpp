// PD2's stack-aware cube matching (ProjectDiablo.dll 0x364e30, #315). PD2 matches each input with its qty set to 1,
// then takes the quantity (stat 70) of every stack it matched, one per other item, off the input's qty: the input
// matches once nothing is left, so a stack of 3 El runes is 3 El. The row then matches only if every item in the cube
// was used by an input. Its executor (0x3653d0) takes what the row needs off the stacks, so a stack of 5 El leaves 2.
//
// D2R counts each item as one: its search wants numinputs == items in the cube (0x529090) and its matcher (0x529d50)
// counts matching items toward qty. The merge sets numinputs to the sum of the inputs' qty (tools/pd2_items.py). Here:
// - the matcher hook calls D2R's own matcher on a copy of the row with the input's qty out of reach (255), so it flags
//   every cube item that input matches, as it does on a match, and returns PD2's test on their summed quantity;
// - the search's numinputs filter is patched out; the hook does it on input 0 as "no more items than numinputs" (a
//   stack holds several), and on the last input checks that every cube item was used, as PD2 does;
// - D2R's executor takes every cube item whole, so before it runs, the units a row leaves are queued to come back to
//   the cube through the SDK (createItem) once the stack is gone. The host makes them for the presser (#2129): its own
//   player, or a remote one whose core-rules named its unit id to the host; with no handle the transmute is refused.
// Native: the SDK has no cube-recipe service, and the matcher and search run inside D2R's cube packet handler.
#include "cube_stacks.h"

#include "cube_leftover.h"
#include "log.h"
#include "map_stack.h"
#include "property_ids.h"
#include "socket_rules.h"

#include <D2RLPlugin/inventory.h>
#include <D2RLPlugin/item.h>
#include <D2RLPlugin/lifecycle_events.h>
#include <D2RLPlugin/mutations.h>
#include <D2RLPlugin/threads.h>

#include <atomic>
#include <cstdio>
#include <cstring>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;
namespace items = D2RL::Items;

constexpr uint8_t OpBlock = 30;  // core-events: matched without the input count, as PD2 does
constexpr int Inputs = 7;
constexpr int Slots = d2r::rva::CubeMatchUsedSlots;

struct MatchOut {
	uint64_t words[6];
};

using MatchFn = uint64_t (*)(Game* game, void* inventory, const uint8_t* row, int32_t input, MatchOut* out,
                             int32_t* used) noexcept;

MatchFn g_matchOriginal = nullptr;
std::atomic<uint32_t> g_stackMatches {0};
std::atomic<uint32_t> g_leftovers {0};
std::atomic<uint32_t> g_noHandle {0};
const D2RL::PluginContext* g_context = nullptr;
const D2RL::ItemService* g_items = nullptr;
const D2RL::InventoryService* g_inventory = nullptr;
const D2RL::ThreadService* g_threads = nullptr;

// The cube items in the order the matcher numbers them (used[k])
struct CubeItems {
	Unit* item[Slots] = {};
	int count = 0;  // all of them, also past Slots
};

auto ReadCube(void* inventory) noexcept -> CubeItems {
	using namespace d2r::rva;
	CubeItems cube;
	const auto next = d2r::Engine<Unit* (*)(Unit*) noexcept>(InventoryNextItem);
	for (Unit* item = d2r::Engine<Unit* (*)(void*) noexcept>(InventoryFirstItem)(inventory); item != nullptr;
	     item = next(item)) {
		if (d2r::Engine<uint8_t (*)(Unit*) noexcept>(ItemPage)(item) == CubePageCube) {
			if (cube.count < Slots) {
				cube.item[cube.count] = item;
			}
			++cube.count;
		}
	}
	return cube;
}

// shortcut: an empty tome (quantity 0) counts as one, PD2 as none; upgrade if a recipe ever takes tomes
auto Quantity(Unit* item) noexcept -> int32_t {
	const int32_t quantity =
		d2r::Engine<int32_t (*)(Unit*, int32_t, int32_t) noexcept>(d2r::rva::UnitStat)(item, d2r::rva::StatQuantity, 0);
	return quantity > 0 ? quantity : 1;
}

auto Needed(const uint8_t* row, int input) noexcept -> int32_t {
	const uint8_t qty = row[d2r::rva::CubeInputs + input * d2r::rva::CubeInputSize + d2r::rva::CubeInputQty];
	return qty != 0 ? qty : 1;
}

// D2R's matcher on input `input` with its qty out of reach: flags every cube item the input matches in `used` and fills
// `out` as a match does. `taken` gets the newly flagged slots.
auto MarkInput(Game* game, void* inventory, const uint8_t* row, int input, MatchOut* out, int32_t* used,
               bool* taken) noexcept -> void {
	int32_t before[Slots];
	std::memcpy(before, used, sizeof(before));
	uint8_t probe[d2r::rva::CubeRecordSize];
	std::memcpy(probe, row, sizeof(probe));
	probe[d2r::rva::CubeInputs + input * d2r::rva::CubeInputSize + d2r::rva::CubeInputQty] = 0xff;
	g_matchOriginal(game, inventory, probe, input, out, used);
	for (int k = 0; k < Slots; ++k) {
		taken[k] = used[k] != 0 && before[k] == 0;
	}
}

auto InputMatch(Game* game, void* inventory, const uint8_t* row, int32_t input, MatchOut* out, int32_t* used) noexcept
	-> uint64_t {
	using namespace d2r::rva;
	if (inventory == nullptr || row == nullptr || used == nullptr || out == nullptr || input < 0 || input >= Inputs) {
		return g_matchOriginal(game, inventory, row, input, out, used);
	}
	const CubeItems cube = ReadCube(inventory);
	if (input == 0 && row[CubeOp] != OpBlock && cube.count > row[CubeNumInputs]) {
		return 0;  // the search's numinputs filter, patched out there (top of file)
	}
	if ((At<uint16_t>(row, CubeInputs + input * CubeInputSize) & 3) == 0) {
		if (g_matchOriginal(game, inventory, row, input, out, used) == 0) {
			return 0;
		}
	} else {
		bool taken[Slots];
		MarkInput(game, inventory, row, input, out, used, taken);
		int32_t sum = 0, matched = 0;
		for (int k = 0; k < Slots && k < cube.count; ++k) {
			if (taken[k]) {
				sum += Quantity(cube.item[k]);
				++matched;
			}
		}
		if (sum < Needed(row, input)) {
			return 0;
		}
		if (sum > matched) {
			++g_stackMatches;
		}
	}
	if (input == Inputs - 1) {
		for (int k = 0; k < cube.count; ++k) {
			if (k >= Slots || used[k] == 0) {
				return 0;  // an item no input used
			}
		}
	}
	return 1;
}

// --- Leftovers ------------------------------------------------------------------------------------------------------

struct Leftover {
	uint32_t code;
	uint32_t quantity;
	uint32_t original;  // the stack's quantity before the row ran
	uint32_t itemLevel;
	uint32_t sourceId;  // the stack's unit id: the executor must have taken it before it comes back
	pd2::mapstack::Saved saved;  // a map's non-quantity stats (#1326); its forced event is made again as a property
};

// A map's non-quantity stats, to set on the remade unit: only the two the mod puts on maps (Area Level, forced event);
// the first other stat id when it has one, so the stack is not remade without it (#1326); -1 when none
auto MapProperties(Unit* item, Leftover& left) noexcept -> int32_t {
	using namespace d2r::rva;
	if (d2r::Engine<int32_t (*)(Unit*, int32_t) noexcept>(ItemIsType)(item, ItemTypeMap) == 0) {
		return -1;
	}
	pd2::mapstack::Collect(item, ItemStatCostRows, StatQuantity,
	                       d2r::Engine<int32_t (*)(Unit*, uint32_t, pd2::mapstack::Entry*, int32_t) noexcept>(UnitStatEntries), left.saved);
	for (int32_t i = 0; i < left.saved.count; ++i) {
		const int32_t stat = left.saved.entry[i].stat;
		if ((stat != StatMapLevel && stat != StatMapForceEvent) || (stat == StatMapForceEvent && propids::Resolve("map-force-event-l") < 0)) {
			return stat;
		}
	}
	return -1;
}

namespace cl = pd2::cubeleftover;

// The host's view of remote players: is a unit id named by a peer, and that player's handle (game thread only)
struct Peers {
	bool (*named)(uint32_t unitId) noexcept;
	bool (*handle)(const D2RL::PluginContext* context, uint32_t unitId, D2RL::PlayerHandle* player) noexcept;
};
constexpr Peers g_peers {RemotePlayerNamed, RemotePlayerHandle};  // socket_rules.cpp keeps the unit id -> peer table

// The batch is written by the executor hook and read by its job, both on the game thread
Leftover g_pending[Slots];
int g_pendingCount = 0;
uint32_t g_pendingOwner = 0;
bool g_pendingLocal = false;
cl::Gate g_gate;
// kept from LocalPlayerReady: the SDK names the local player only on the UI thread
std::atomic<D2RL::PlayerHandle> g_localPlayer {D2RL::InvalidPlayerHandle};

// server and client unit ids match, in a local or a hosted game
auto LocalPlayerId() noexcept -> uint32_t {
	using namespace d2r::rva;
	Unit* local = d2r::Engine<Unit* (*)(uint32_t) noexcept>(ClientPlayer)(d2r::Engine<uint32_t (*)() noexcept>(LocalPlayerSlot)());
	return local != nullptr ? At<uint32_t>(local, UnitIdField) : 0xffffffffu;
}

// UI thread, a new game or a left one: the SDK dropped any queued job, so the gate opens and the old batch is stale
void OnSession(const D2RL::PluginContext* context, const D2RL::Lifecycle::GameplayEvent* event, void*) noexcept {
	D2RL::PlayerHandle player = D2RL::InvalidPlayerHandle;
	const bool ready = event != nullptr && event->kind == D2RL::Lifecycle::GameplayEventKind::LocalPlayerReady &&
	                   g_inventory->getLocalPlayer(context, &player) == D2RL::Inventory::Result::Success;
	g_localPlayer = ready ? player : D2RL::InvalidPlayerHandle;
	if (g_gate.Busy()) {
		plog::Warn("stacks: the session changed before the leftovers were made; they are lost");
	}
	g_gate.Reset();
}

struct SourceScan {
	int32_t now[Slots] = {};  // that leftover's stack quantity if it is still in the cube (0: gone)
};

auto ScanSources(const D2RL::PluginContext*, const items::ItemInfo* item, void* user) noexcept
	-> D2RL::Inventory::IterationAction {
	auto* scan = static_cast<SourceScan*>(user);
	for (int i = 0; i < g_pendingCount; ++i) {
		if (g_pending[i].sourceId == item->runtimeId) {
			scan->now[i] = item->quantity > 0 ? item->quantity : 1;
		}
	}
	return D2RL::Inventory::IterationAction::Continue;
}

// The forced event goes back as properties.txt map-force-event-l (param = layer, #1371): a SetUnitStat on the made unit
// reached neither the client's tooltip nor the save (Slot3, #1400). Area Level is not passed: map-level adds onto the
// level createItem gives (174, not 87), and a normal map has only that level (the map-level rows take rare maps)
auto Create(D2RL::PlayerHandle player, const Leftover& left, items::ItemContainer container) noexcept -> items::Result {
	static const int32_t propForceEvent = propids::Resolve("map-force-event-l");
	items::PropertySpec props[64];
	uint32_t propCount = 0;
	for (int32_t i = 0; i < left.saved.count; ++i) {
		const pd2::mapstack::Entry& e = left.saved.entry[i];
		if (e.stat == d2r::rva::StatMapForceEvent) {  // MapProperties refused the stack when the property is missing
			props[propCount++] = items::MakeExactProperty(static_cast<uint32_t>(propForceEvent), e.value, e.layer);
		}
	}
	const items::ItemCreateSpec spec {.structSize = items::ItemCreateSpecSize,
	                                  .code = left.code,
	                                  .quality = items::Quality::Normal,
	                                  .qualityRecordId = items::RandomQualityRecord,  // 0 is refused (InvalidArgument)
	                                  .itemLevel = left.itemLevel,
	                                  .seedMode = items::SeedMode::Random,
	                                  .quantity = left.quantity,
	                                  .durability = items::DefaultValue,
	                                  .stateFlags = items::ItemStateIdentified,  // else the stack comes back unidentified
	                                  .propertyCount = propCount,
	                                  .properties = props,
	                                  .destination = {.structSize = items::ItemDestinationSize,
	                                                  .container = container,
	                                                  .placement = items::Placement::Automatic}};
	D2RL::ItemHandle made = D2RL::InvalidItemHandle;
	return g_items->createItem(g_context, player, &spec, &made);
}

// Game thread, after the executor: the leftovers back in the presser's cube (the ground when it is full)
void MakeLeftovers(const D2RL::PluginContext* context, void* user) noexcept {
	if (!g_gate.Finish(static_cast<uint32_t>(reinterpret_cast<uintptr_t>(user)))) {
		return;  // an earlier session's batch (OnSession logged it)
	}
	D2RL::PlayerHandle player = g_pendingLocal ? g_localPlayer.load() : D2RL::InvalidPlayerHandle;
	if (!g_pendingLocal && !g_peers.handle(context, g_pendingOwner, &player)) {
		// shortcut: a player who leaves within one update of the press loses the leftover; D2R's executor takes the stack
		// whole, so it cannot stay on the source as a socket's does (#2616). Upgrade if the executor is ever run from a job
		player = D2RL::InvalidPlayerHandle;
	}
	if (player == D2RL::InvalidPlayerHandle) {
		plog::Warn("stacks: player %u has no handle; %d leftovers not made", g_pendingOwner, g_pendingCount);
		g_pendingCount = 0;
		return;
	}
	SourceScan scan;
	const D2RL::Inventory::ItemFilter filter {.structSize = D2RL::Inventory::ItemFilterSize,
	                                          .containerMask = items::ContainerBit(items::ItemContainer::Cube)};
	const auto listed = g_inventory->forEachInventoryItem(g_context, player, &filter, ScanSources, &scan);
	for (int i = 0; i < g_pendingCount; ++i) {
		Leftover left = g_pending[i];
		// A stack the row kept: useitem leaves it whole (the rune upgrades' key); usetype,..,mod makes the kept unit the
		// output with quantity 1 (a fortified map from a stack, #1400), so what it lost comes back. An unread cube makes nothing
		left.quantity = cl::Back(left.original, left.quantity, scan.now[i]);
		if (listed != D2RL::Inventory::Result::Success) {
			plog::Info("stacks: leftover %.4s not made: the cube could not be read (%u)", reinterpret_cast<const char*>(&left.code),
			           static_cast<uint32_t>(listed));
			continue;
		}
		if (left.quantity == 0) {
			continue;
		}
		items::Result made = Create(player, left, items::ItemContainer::Cube);
		if (made != items::Result::Success) {
			made = Create(player, left, items::ItemContainer::Ground);
		}
		if (made != items::Result::Success) {
			plog::Warn("stacks: leftover %.4s x%u not made: result %u", reinterpret_cast<const char*>(&left.code), left.quantity,
			           static_cast<uint32_t>(made));
		} else {
			++g_leftovers;
		}
	}
	g_pendingCount = 0;
}

template <class Service>
auto Query(const D2RL::PluginContext* context, const Service*& service, bool (*has)(const Service*, uint32_t),
           uint32_t required) noexcept -> bool {
	if (context->QueryService(&service) != D2RL::ServiceQueryResult::Success || !has(service, required)) {
		service = nullptr;
	}
	return service != nullptr;
}

auto PatchNumInputs(const D2RL::PluginContext* context) noexcept -> bool {
	using namespace d2r::rva;
	const D2RL::MutationService* mutations = nullptr;
	if (!Query(context, mutations, D2RL::HasMutationServiceField, D2RL::MutationServiceRequiredSize)) {
		return false;
	}
	D2RL::Mutations::TransactionHandle transaction = 0;
	if (mutations->beginTransaction(context, &transaction) != D2RL::Mutations::Result::Success) {
		return false;
	}
	const D2RL::Mutations::BytePatchRequest patch {.structSize = D2RL::Mutations::BytePatchRequestSize,
	                                               .rva = CubeNumInputsJump,
	                                               .expected = CubeNumInputsJumpOrig,
	                                               .expectedSize = sizeof(CubeNumInputsJumpOrig),
	                                               .bytes = CubeNumInputsJumpOff,
	                                               .size = sizeof(CubeNumInputsJumpOff)};
	D2RL::Mutations::OperationHandle operation = 0;
	D2RL::Mutations::CommitResult result {.structSize = D2RL::Mutations::CommitResultSize};
	if (mutations->stageBytePatch(context, transaction, &patch, &operation) != D2RL::Mutations::Result::Success ||
	    mutations->commit(context, transaction, &result) != D2RL::Mutations::Result::Success) {
		mutations->cancelTransaction(context, transaction);
		return false;
	}
	return true;
}

bool g_ready = false;  // the hook, the patch and the leftover services are in

}  // namespace

auto KeepCubeLeftovers(Game* game, Unit* player, const uint8_t* record) noexcept -> bool {
	using namespace d2r::rva;
	if (!g_ready || game == nullptr || player == nullptr || record == nullptr) {
		return true;
	}
	void* inventory = d2r::Engine<void* (*)(Unit*, const char*, int32_t) noexcept>(UnitInventory)(player, __FILE__, __LINE__);
	if (inventory == nullptr) {
		return true;
	}
	// The search's flags again: same matcher, same order, a fresh used per row
	const CubeItems cube = ReadCube(inventory);
	Leftover found[Slots];
	int count = 0;
	MatchOut out {};
	int32_t used[Slots] = {};
	for (int input = 0; input < Inputs; ++input) {
		if ((At<uint16_t>(record, CubeInputs + input * CubeInputSize) & 3) == 0) {
			continue;
		}
		bool taken[Slots];
		MarkInput(game, inventory, record, input, &out, used, taken);
		int32_t need = Needed(record, input);
		for (int k = 0; k < Slots && k < cube.count; ++k) {
			if (!taken[k]) {
				continue;
			}
			Unit* item = cube.item[k];
			const int32_t quantity = Quantity(item);
			const int32_t use = quantity < need ? quantity : need;
			need -= use;
			if (use == quantity) {
				continue;
			}
			if (d2r::Engine<int32_t (*)(Unit*) noexcept>(ItemQuality)(item) != QualityNormal) {
				// useitem keeps this stack whole (#1438)
				if (record[CubeOutType] == 0xfe) {
					continue;
				}
				plog::Info("stacks: refused, a stack the row leaves units of is not normal quality");
				return false;  // createItem would remake it without its affixes
			}
			found[count] = {d2r::Engine<uint32_t (*)(Unit*) noexcept>(ItemCode)(item), static_cast<uint32_t>(quantity - use),
			                static_cast<uint32_t>(quantity), d2r::Engine<uint32_t (*)(Unit*) noexcept>(ItemLevel)(item), At<uint32_t>(item, UnitIdField), {}};
			if (const int32_t stat = MapProperties(item, found[count]); stat >= 0) {
				plog::Info("stacks: refused, a map stack the row leaves units of has stat %d, which cannot be remade", stat);
				return false;
			}
			++count;
		}
	}
	if (count == 0) {
		return true;
	}
	// Decided before the executor consumes anything: a leftover nobody can make again refuses the transmute whole
	const uint32_t id = At<uint32_t>(player, UnitIdField);
	const cl::Owner owner = cl::OwnerOf(id, LocalPlayerId(), g_peers.named(id));
	if (!cl::MayConsume(owner) || (owner == cl::Owner::Local && g_localPlayer == D2RL::InvalidPlayerHandle)) {
		++g_noHandle;
		plog::Info("stacks: refused, no handle to make player %u's leftovers", id);
		return false;
	}
	uint32_t ticket = 0;
	if (!g_gate.Begin(ticket)) {
		plog::Info("stacks: refused, the last press's leftovers are not back yet");
		return false;
	}
	std::memcpy(g_pending, found, sizeof(Leftover) * count);
	g_pendingCount = count;
	g_pendingOwner = id;
	g_pendingLocal = owner == cl::Owner::Local;
	if (g_threads->runOnGameThread(g_context, MakeLeftovers, reinterpret_cast<void*>(static_cast<uintptr_t>(ticket))) !=
	    D2RL::Threads::Result::Success) {
		g_pendingCount = 0;
		g_gate.Abort();
		plog::Info("stacks: refused, the leftovers could not be queued");
		return false;
	}
	return true;
}

auto InstallCubeStacks(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int {
	using namespace d2r::rva;
	g_context = context;
	const bool services = Query(context, g_items, D2RL::HasItemServiceField, D2RL::ItemServiceRequiredSize) &
	                      Query(context, g_threads, D2RL::HasThreadServiceField, D2RL::ThreadServiceRequiredSize) &
	                      Query(context, g_inventory, D2RL::HasInventoryServiceField, D2RL::InventoryServiceRequiredSize);
	// The hook first: the patch alone would match rows with items to spare, and the executor takes every cube item
	const bool hook = services && context->InstallInlineHook(CubeInputMatch, CubeInputMatchEntry, sizeof(CubeInputMatchEntry),
	                                                         InputMatch, &g_matchOriginal);
	const bool patch = hook && PatchNumInputs(context);
	// without them no local handle is kept, so a transmute that leaves units is refused
	const D2RL::LifecycleService* lifecycle = nullptr;
	bool session = Query(context, lifecycle, D2RL::HasLifecycleServiceField, D2RL::LifecycleServiceRequiredSize);
	for (const auto kind : {D2RL::Lifecycle::GameplayEventKind::LocalPlayerReady, D2RL::Lifecycle::GameplayEventKind::GameLeft}) {
		const D2RL::Lifecycle::GameplayEventListener listener {
			.structSize = D2RL::Lifecycle::GameplayEventListenerSize, .kind = kind, .callback = OnSession};
		D2RL::Lifecycle::ListenerHandle handle = D2RL::Lifecycle::InvalidHandle;
		session = session && lifecycle->registerGameplayEventListener(context, &listener, &handle) == D2RL::Lifecycle::Result::Success;
	}
	if (!session) {
		plog::Warn("stacks: no session listener; a transmute that leaves units is refused");
	}
	g_ready = patch;
	std::snprintf(report, reportSize, "stacks count as their quantity%s",
	              g_ready ? "" : (!services ? " FAILED (an SDK service is missing)" : " FAILED (bytes differ)"));
	return g_ready ? 1 : 0;
}

auto CubeStackCounters(char* out, size_t size) noexcept -> void {
	std::snprintf(out, size, "stack matches %u, leftovers back %u, refused (no player handle) %u", g_stackMatches.load(),
	              g_leftovers.load(), g_noHandle.load());
}

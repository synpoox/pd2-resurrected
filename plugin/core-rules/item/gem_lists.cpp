// engine-uses: not ported (#2680)
// Gem and rune magic lists (#2279): free the list InventoryRemove detaches, so D2Common's stat pool empties on exit.
#include "shared.h"

// Our gems and runes are stackable, so not compact: each one loads with a state-0 magic list (flags 0x40). D2R's
// InventoryRemove (0x38ba30), for an item of type gem or rune with an owner, detaches the item's magic lists
// (0x2f6e50 in the D2RLoader-relocated tail at 0x3e2d960) and never frees them. Nothing holds them after that, so each
// removal leaks one plain stat list, and freeing the last unit list at Save & Exit asserts s_StatsPool.IsEmpty()
// (Stats.cpp:1285). The hook keeps the item's magic list and frees it when the removal left it detached.
// shortcut: frees the first magic list only (the one an item loads with); an item with more leaks the rest as before.
using InventoryRemoveFn = int64_t (*)(Unit* item) noexcept;
InventoryRemoveFn g_inventoryRemoveOriginal = nullptr;
std::atomic<uint32_t> g_gemListsFreed {0};
constexpr uint32_t ListFlagMagic = 0x40;

auto MagicList(Unit* item) noexcept -> void* {
	return d2r::Engine<void* (*)(Unit*, int32_t, uint32_t) noexcept>(d2r::sig::UnitListByFlags)(item, 0, ListFlagMagic);
}

auto RemoveAndFreeDetached(Unit* item) noexcept -> int64_t {
	void* const list = item != nullptr && At<int32_t>(item, d2r::rva::UnitType) == 4 ? MagicList(item) : nullptr;
	const int64_t removed = g_inventoryRemoveOriginal(item);
	if (list != nullptr && MagicList(item) != list) {
		d2r::Engine<void (*)(uint32_t, void*) noexcept>(d2r::sig::FreeStatList)(d2r::api.unitDataFlag(item), list);
		++g_gemListsFreed;
	}
	return removed;
}

auto InstallGemLists(const D2RL::PluginContext* context) noexcept -> bool {
	static constexpr uint8_t Entry[] = {0x40, 0x56, 0x57, 0x41, 0x56, 0x48, 0x83, 0xec, 0x20, 0x48, 0x8b, 0xf1, 0x48, 0x85, 0xc9};
	return d2r::sig::InventoryRemove.state == sigscan::State::Ok && d2r::sig::UnitListByFlags.state == sigscan::State::Ok &&
	       d2r::sig::FreeStatList.state == sigscan::State::Ok && d2r::api.unitDataFlag != nullptr &&
	       context->InstallInlineHook(d2r::sig::InventoryRemove.rva, Entry, sizeof(Entry), RemoveAndFreeDetached,
	                                  &g_inventoryRemoveOriginal);
}

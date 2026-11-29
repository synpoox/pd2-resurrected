// Automap rows of one level (#2346, 2.5D track #2319). D2R looks a revealed tile's automap cel up by its level's type
// only: the room reveal (93847 0xd5160) calls the lookup 0x32bdf0 (levelType, tileType, style, sequence) -> cel or -1,
// which reads automap.txt's rows of that type with no level check. Level 170 (PD2's Dclone fort, the 2.5D test level)
// shares type 26 "4 Town" with the Pandemonium Fortress (103), and every wall key of 170 is also a fortress.ds1 key, so
// an automap.txt row would draw on 103 too; a level type of its own gets no automap block (36 types, phase2c-automap.md).
//
// No SDK service covers automap lookups or room reveals (LifecycleService only reports the level change, after the
// fact), so one hook on the lookup, found by signature: for type 26 while the local player stands in level 170 its wall
// keys answer from Rows; every other call goes to D2R untouched. The reveal walks the rooms around the player, so the
// player's level is the tile's level. Client only: the lookup runs in the client's automap update.
//
// Rows: MXL2012-D2R tools/automap_rows.py's "4 Town" template cels (D2R's plain wall set: wr 20, wl 21, wbl 22, wtr 23,
// wtlr 24, wbr 25), the cels it adds for a type's wall keys no row covers, for the 14 wall keys of
// pd2r25d/expansion/map/uberdiablolvl.ds1 (lower walls keep no row, as in stock maps).
// shortcut: the keys of today's DS1 of level 170; a new DS1 of the level (#2323) needs them listed again.
#include "level_automap.h"

#include "log.h"
#include "pd2_engine.h"
#include "sig.h"

#include <windows.h>

#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <iterator>

namespace level_automap {

namespace {

constexpr int32_t TestLevel = 170;      // levels.txt PD2R25D UberDiabloLvl
constexpr int32_t SharedLevelType = 26;  // lvltypes Act 4 - Town, also the Pandemonium Fortress's

struct Row {
	int32_t tileType;  // orientation: 1 wl, 2 wr, 3 wtlr, 5 wtr, 6 wbl, 7 wbr
	uint32_t style;
	int32_t sequence;
	int32_t cel;
};
constexpr Row Rows[] = {
	{1, 3, 0, 21}, {1, 3, 1, 21}, {1, 3, 8, 21}, {1, 3, 10, 21}, {1, 3, 12, 21}, {1, 3, 13, 21},
	{2, 3, 0, 20}, {2, 3, 3, 20}, {2, 3, 4, 20}, {2, 3, 5, 20},
	{3, 3, 1, 24}, {5, 3, 1, 23}, {6, 3, 1, 22}, {7, 3, 0, 25},
};

constexpr auto Find(int32_t tileType, uint32_t style, int32_t sequence) noexcept -> int32_t {
	for (const Row& row : Rows) {
		if (row.tileType == tileType && row.style == style && row.sequence == sequence) {
			return row.cel;
		}
	}
	return -1;
}
static_assert(Find(1, 3, 13) == 21 && Find(7, 3, 0) == 25 && Find(2, 3, 1) == -1 && Find(0, 3, 0) == -1);

// 93847 0x32bdf0. The pattern starts past the entry so another hook cannot hide it; one match in the known image.
constexpr const char* Pattern =
	"4c 63 f9 45 8b f1 45 8b e8 44 8b e2 85 c9 0f 84 ?? ?? ?? ?? 48 8d 0d ?? ?? ?? ?? 42 8b 3c f9 42 8b 74 f9 04";
constexpr int32_t PatternOffset = -0x24;
constexpr uint8_t Entry[] = {0x48, 0x89, 0x5c, 0x24, 0x10, 0x48, 0x89, 0x74, 0x24, 0x18, 0x48, 0x89, 0x7c, 0x24, 0x20};

using LookupFn = int32_t (*)(int32_t levelType, int32_t tileType, uint32_t style, int32_t sequence) noexcept;
LookupFn g_lookup = nullptr;
D2RL::Reimplementations::GetLevelIdFromUnitFn g_levelOf = nullptr;
std::atomic<uint32_t> g_asked {0}, g_answered {0};

auto InTestLevel() noexcept -> bool {
	using namespace d2r::rva;
	const d2r::Unit* player =
		d2r::Engine<d2r::Unit* (*)(uint32_t) noexcept>(ClientPlayer)(d2r::Engine<uint32_t (*)() noexcept>(LocalPlayerSlot)());
	return player != nullptr && g_levelOf(player) == TestLevel;
}

auto Lookup(int32_t levelType, int32_t tileType, uint32_t style, int32_t sequence) noexcept -> int32_t {
	if (levelType == SharedLevelType && InTestLevel()) {
		g_asked.fetch_add(1, std::memory_order_relaxed);
		const int32_t cel = Find(tileType, style, sequence);
		if (cel != -1) {
			g_answered.fetch_add(1, std::memory_order_relaxed);
			return cel;
		}
	}
	return g_lookup(levelType, tileType, style, sequence);
}

}  // namespace

void Install(const D2RL::PluginContext* context, char* report, size_t size) noexcept {
	if (const HMODULE core = GetModuleHandleA(D2RL::CoreExports::CoreDllName)) {
		g_levelOf = reinterpret_cast<D2RL::Reimplementations::GetLevelIdFromUnitFn>(
			GetProcAddress(core, D2RL::Reimplementations::GetLevelIdFromUnitInfo.name));
	}
	if (g_levelOf == nullptr) {
		std::snprintf(report, size, "FAILED (D2RCore's GetLevelIdFromUnit is missing)");
		return;
	}
	uint64_t AutoMapTileLookup = 0;
	if (sigscan::ScanUnique(context->exeBase, Pattern, PatternOffset, &AutoMapTileLookup) != 1 ||
	    std::memcmp(reinterpret_cast<const void*>(context->exeBase + AutoMapTileLookup), Entry, sizeof Entry) != 0) {
		std::snprintf(report, size, "FAILED (the automap tile lookup: signature or entry bytes differ)");
		return;
	}
	if (!context->InstallInlineHook(AutoMapTileLookup, Entry, sizeof Entry, Lookup, &g_lookup)) {
		std::snprintf(report, size, "FAILED (the automap tile lookup hook was refused)");
		return;
	}
	plog::Info("level automap: tile lookup at 0x%llx", static_cast<unsigned long long>(AutoMapTileLookup));
	std::snprintf(report, size, "level %d draws its %zu wall keys on the minimap", TestLevel, std::size(Rows));
}

void State(const parts::Part&, char* out, size_t size) noexcept {
	std::snprintf(out, size, "level %d lookups %u, walls drawn %u", TestLevel, g_asked.load(), g_answered.load());
}

}  // namespace level_automap

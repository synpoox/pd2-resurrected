// Native PD2 maps, B1 (#2360): the pure parts of the spell 16 open (native_open.cpp), with no engine types so the host
// check (plugin/tests/native_open_check.cpp) runs them.
//
// The use-consume patch is ported from Cartographer's src/core/consume_patch.h (d2r-tools, MIT, same owner):
// D2R's item-use handler (0x4f40c0, build 93847) calls ItemSpellUse (void) and then removes the item when byte +1 of its
// use descriptor is set:
//   +0  48 8B 44 24 78        mov rax, [rsp+0x78]       ; the descriptor
//   +5  44 88 65 A0           mov [rbp-0x60], r12b      ; r12 is 0 here: clears the handler's portal guard flag
//   +9  44 38 60 01           cmp [rax+1], r12b
//   +13 0F 84 rel32           je  keep                  ; skips the removal block
// The patch keeps the guard clear and also skips the removal when the use hook returned al = 0 (al = 0xFF consumes):
//   +0  44 88 65 A0           mov [rbp-0x60], r12b
//   +4  48 8B 4C 24 78        mov rcx, [rsp+0x78]       ; rcx is written again on every path before it is read
//   +9  22 41 01              and al, [rcx+1]
//   +12 0F 84 rel32+1         je  keep                  ; same target, one byte earlier
//   +18 90
#pragma once

#include <cstddef>
#include <cstdint>

namespace native_open {

// --- Entry rules, in PD2's order (ProjectDiablo.dll 0x383060; old core-maps map_open.cpp Refusal) ---------------------

enum class Refusal : uint8_t { None, NoMap, NotHell, CharLevel, NoRite, NotHarrogath, AlreadyOpen };

inline constexpr int32_t Hell = 2;
inline constexpr int32_t MinCharLevel = 80;
inline constexpr int32_t Harrogath = 109;

struct Facts {
	int32_t tier;        // TierOf(the item's len): 0 when it names no level a map opens
	int32_t difficulty;  // the game's
	int32_t charLevel;
	bool riteDone;       // Rite of Passage done in Hell
	int32_t where;       // the level the player stands in
	int32_t openings;    // the game's 'MAPS' counter: maps and uber areas opened so far
};

constexpr auto RefusalOf(const Facts& f) noexcept -> Refusal {
	return f.tier == 0                  ? Refusal::NoMap
	       : f.difficulty != Hell       ? Refusal::NotHell
	       : f.charLevel < MinCharLevel ? Refusal::CharLevel
	       : !f.riteDone                ? Refusal::NoRite
	       : f.where != Harrogath       ? Refusal::NotHarrogath
	       : f.openings > 0             ? Refusal::AlreadyOpen
	                                    : Refusal::None;
}

// --- Tiers of the native map block 171-223 (PD2 s14; docs/research/pd2-native-maps/phase0-tables.md, section 2) ------
// 0: no map item opens it. That is the event level 220 (PD2 207) and the 16 reserved rows on PD2-only level types
// (LevelType 0, #2372), whose PD2 tier is in the comment until C3 builds them.
inline constexpr int32_t FirstTierLevel = 171;
inline constexpr int8_t Tiers[] = {
	2,           // 171 Ruined Cistern
	3, 2, 2, 1,  // 172 Siege, 173 Sewers, 174 Arcane, 175 Kurast
	3, 1, 1, 3,  // 176 River of Blood, 177 Lava, 178 Ice, 179 Desert
	1, 3, 2, 1,  // 180 Jungle, 181 Fortress, 182 Throne, 183 Tomb
	3, 1, 2, 1,  // 184 Graveyard, 185 Caldeum, 186 Pandemonium, 187 Spider
	2, 4, 4, 1,  // 188 Frozen Forest, 189 Realm of Terror, 190 Hole of Terror, 191 Library
	0, 3, 4, 4,  // 192 Westmarch (T1), 193 Crypts, 194 Sanctuary of Sin, 195 Black Abyss
	0, 5, 5, 5,  // 196 Ashen Plains (T2), 197 Zhar Library, 198 Zhar Rivers, 199 Zhar Ice
	5, 5, 0, 0,  // 200 Zhar Kurast, 201 Outer Void, 202 Hellcaves (T5), 203 Hellcave Fortress (T5)
	5, 5, 0, 0,  // 204 Fallen Gardens, 205 Diamond Gate, 206 Kanemith Outside (T4), 207 Kanemith Dungeon (T4)
	3, 0, 5, 0,  // 208 Skovos, 209 Demon Road (T3), 210 Imperial Palace, 211 Halls of Torture (T2)
	5, 5, 5, 0,  // 212 Imperial Boss, 213 Ureh City, 214 Nemyr Monastery, 215 Djinn's Domain (T5)
	0, 0, 0, 0,  // 216 Djinn Red (T5), 217 Djinn Boss (T5), 218 Na-Krul (T5), 219 Kyovashad (T3)
	0, 0, 0, 0,  // 220 Tomb Event (event level), 221 Poisoned Well (T1), 222 Dark Temple (T2), 223 Descent (T2)
};
inline constexpr int32_t TierLevels = static_cast<int32_t>(sizeof(Tiers));

constexpr auto TierOf(int32_t level) noexcept -> int32_t {
	return level >= FirstTierLevel && level < FirstTierLevel + TierLevels ? Tiers[level - FirstTierLevel] : 0;
}

// --- The use-consume patch (Cartographer's, see the top) ------------------------------------------------------------

inline constexpr const char* UseConsumeSignature = "48 8B 44 24 78 44 88 65 A0 44 38 60 01 0F 84 ?? ?? ?? ?? 8B 45 F0 85 C0";
inline constexpr size_t UseConsumePatchSize = 19;
inline constexpr uint8_t UseConsumeKeep = 0x00;    // the use hook's al: leave the item
inline constexpr uint8_t UseConsumeRemove = 0xFF;  // the use hook's al: the game removes the item as before

// Fills `out` from the live bytes at the site; false when they are not the recorded instructions (the patch stays off).
constexpr auto MakeUseConsumePatch(const uint8_t* live, uint8_t* out) noexcept -> bool {
	constexpr uint8_t head[] = {0x48, 0x8B, 0x44, 0x24, 0x78, 0x44, 0x88, 0x65, 0xA0, 0x44, 0x38, 0x60, 0x01, 0x0F, 0x84};
	constexpr uint8_t body[] = {0x44, 0x88, 0x65, 0xA0, 0x48, 0x8B, 0x4C, 0x24, 0x78, 0x22, 0x41, 0x01, 0x0F, 0x84};
	if (live == nullptr || out == nullptr) {
		return false;
	}
	for (size_t i = 0; i < sizeof(head); ++i) {
		if (live[i] != head[i]) {
			return false;
		}
	}
	const uint32_t raw = static_cast<uint32_t>(live[15]) | static_cast<uint32_t>(live[16]) << 8 |
	                     static_cast<uint32_t>(live[17]) << 16 | static_cast<uint32_t>(live[18]) << 24;
	if (raw >= 0x7fffffffu) {
		return false;  // the removal block follows the je: the target is forward (and rel + 1 must fit)
	}
	for (size_t i = 0; i < sizeof(body); ++i) {
		out[i] = body[i];
	}
	const uint32_t moved = raw + 1;
	for (size_t i = 0; i < 4; ++i) {
		out[14 + i] = static_cast<uint8_t>(moved >> (8 * i));
	}
	out[18] = 0x90;
	return true;
}

}  // namespace native_open

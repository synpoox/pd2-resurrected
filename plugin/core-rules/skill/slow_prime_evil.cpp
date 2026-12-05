// Slow does not slow the prime evils, as in PD2 (#2004).
//
// PD2's aura event 19 (item_slow; ProjectDiablo.dll 0x10346df0 PD2.gpr, 0x10346e00 installed, over 1.13c's in D2Game's
// event table +0x1077a8) returns 0 when the target is a monster for which D2Common #10278 is true (monstats flags bit 7,
// the `primeevil` column), and on player vs player (not ported: PvP is cut), else runs vanilla. In D2R an equipped
// item's slow node (events 5 and 6) runs through D2RCore's dispatcher and its own copy of the event table, never D2R's
// event 19 (0x5849d0), as item crushing blow does (#446). So item_rules.cpp's HitEvent relay, which already hides
// crushing blow and open wounds nodes for that dispatch, calls in here: on a prime evil the slow nodes are hidden for
// the call and not rerun. No SDK service reaches an item event node.
#include "common.h"

#include "log.h"
#include "pd2_engine.h"

#include <atomic>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;

constexpr int32_t StatSlow = 150;     // item_slow
thread_local SlowHidden t_slowHidden;  // the unit and event whose slow nodes an outer HitEvent on this thread hid

// A hidden slow node holds its event in the high byte and 0xff in the low one: neither a byte nor a word compare matches
// an event, and a nested call for the other event (5 melee, 6 missile) never shows it
constexpr auto Hidden(int32_t event) noexcept -> uint16_t {
	return static_cast<uint16_t>(event << 8 | 0xff);
}
static_assert(Hidden(5) == 0x05ff && (Hidden(6) & 0xff) != 6);

// Sets every slow node of the unit that holds `from` to `to`, walking the live list: a node registered during the
// dispatch follows the same rule, and no freed node is written
auto SetSlowNodes(Unit* unit, uint16_t from, uint16_t to) noexcept -> void {
	using namespace d2r::rva;
	d2r::ForEachEventNode(unit, [&](uint8_t* node) noexcept {
		if (At<int32_t>(node, EventNodeStat) == StatSlow && At<uint16_t>(node, EventNodeEvent) == from) {
			*reinterpret_cast<uint16_t*>(node + EventNodeEvent) = to;
		}
		return true;
	});
}

auto IsPrimeEvil(Game* game, Unit* target) noexcept -> bool {
	using namespace d2r::rva;
	if (At<int32_t>(target, UnitType) != UnitMonster) {
		return false;
	}
	const auto* record = d2r::Engine<const uint8_t* (*)(uint32_t, int32_t) noexcept>(MonStatsRecord)(
	    d2r::DataFlag(game), At<int32_t>(target, UnitClassId));
	return record != nullptr && (At<uint32_t>(record, MonFlags) & MonPrimeEvil) != 0;
}

}  // namespace

auto SlowPrimeEvilBegin(Game* game, int32_t event, Unit* unit, Unit* target, SlowNodes& nodes) noexcept -> void {
	nodes = {unit, event, 0, t_slowHidden};
	const bool hidden = t_slowHidden.unit == unit && t_slowHidden.event == event;
	const bool prime = IsPrimeEvil(game, target);
	if (prime && !hidden) {
		SetSlowNodes(unit, static_cast<uint16_t>(event), Hidden(event));
		nodes.change = 1;
		t_slowHidden = {unit, event};
	} else if (!prime && hidden) {
		// A splash hit inside an outer dispatch that hid the nodes: a non-prime-evil target gets them back for its call
		SetSlowNodes(unit, Hidden(event), static_cast<uint16_t>(event));
		nodes.change = -1;
		t_slowHidden = {};
	}
}

auto SlowPrimeEvilEnd(const SlowNodes& nodes) noexcept -> void {
	const auto event = static_cast<uint16_t>(nodes.event);
	if (nodes.change == 1) {
		SetSlowNodes(nodes.unit, Hidden(nodes.event), event);
	} else if (nodes.change == -1) {
		// The outer call's target is a prime evil: every slow node of the unit, old or registered meanwhile, hides again
		SetSlowNodes(nodes.unit, event, Hidden(nodes.event));
	}
	t_slowHidden = nodes.outer;
}

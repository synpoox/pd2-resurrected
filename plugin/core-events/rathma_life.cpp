// The final pair's shared life (docs/pd2/uber-bosses-dll.md, section 5, read again for #475).
//
// PD2's damage-type step (ProjectDiablo.dll 0x10302ca0, in place of 1.13c's 0x6fcfbd00): after the resists, when a
// clone (rathmaBoneClone or rathmaPoisonClone) takes a flagged type and both boss slots (game +0x2600 / +0x2604) are
// set, and the other clone is not in mode 0 or 12, the hit's damage of that type is halved (0x1037c4c0 with 50 / 100;
// the double at 0x1044fc08 is 50.0) and, unless the other has state 8, the other loses that half from its life
// (stat 6, not below 0). Poison (0x103055b0) puts the same poison (rate and length) on the other clone through
// 0x10305460, under the same slot and mode tests and without the state 8 one.
//
// The step is D2RCore's, called through a slot (rva::DamageTypeStepSlot): the port wraps the slot as item_rules.cpp
// wraps the event dispatcher (off on loader 1.4, which owns the slot). Loader 1.4 replaced D2R's poison apply with
// D2RCore's ApplyPoison, so the poison copy listens to the combat service's timed states (state 2) and calls the
// game's own call target (sig::PoisonApply, the thunk) for the other clone.
// The slots are the AI's (rathma_ai.cpp): the unit ids its think keeps per game.
#include "rathma_life.h"

#include "loader_slots.h"
#include "log.h"
#include "pd2_engine.h"
#include "rathma_pair.h"
#include "rathma_split.h"

#include <D2RLPlugin/combat.h>

#include <algorithm>
#include <atomic>
#include <cstdint>
#include <cstdio>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;

constexpr int32_t StateResistAll = 8;
constexpr int32_t StatLife = 6;

using StepFn = uint64_t (*)(uint8_t* ctx, uint8_t* type, uint32_t flag) noexcept;
using PoisonFn = void (*)(Unit* attacker, Unit* victim, int32_t rate, int32_t length, int32_t a5, int32_t a6,
                          int32_t a7) noexcept;
StepFn g_stepOriginal = nullptr;
thread_local bool g_copying = false;  // the copy fires the listener again for the other clone

std::atomic<uint32_t> g_hits {0};
std::atomic<uint32_t> g_shared {0};
std::atomic<uint32_t> g_poisons {0};

auto Life(Unit* unit) noexcept -> int32_t {
	return d2r::Engine<int32_t (*)(Unit*, int32_t, int32_t) noexcept>(d2r::rva::UnitStat)(unit, StatLife, 0);
}

auto SharedStep(uint8_t* ctx, uint8_t* type, uint32_t flag) noexcept -> uint64_t {
	using namespace d2r::rva;
	const uint64_t result = g_stepOriginal(ctx, type, flag);
	if (ctx == nullptr || type == nullptr || At<int32_t>(type, TypeMirrored) == 0) {
		return result;
	}
	Unit* victim = At<Unit*>(ctx, StepVictim);
	Unit* other = pd2::rathma::Partner(At<Game*>(ctx, StepGame), victim);
	auto* field = At<int32_t*>(type, TypeField);
	// A type the hit does not carry (0 after the resists) halves to 0 and takes nothing: not counted
	if (other == nullptr || field == nullptr || *field <= 0) {
		return result;
	}
	const int32_t half = pd2::rathma::Half(*field);
	*field = half;
	++g_hits;
	// PD2's step returns the halved damage; DamageEffects (0x44df10) drops the return and reads the field
	const uint64_t halved = static_cast<uint32_t>(half);
	if (d2r::Engine<int32_t (*)(Unit*, int32_t) noexcept>(UnitHasState)(other, StateResistAll) != 0) {
		return halved;
	}
	const int32_t before = Life(other);
	d2r::Engine<void (*)(Unit*, int32_t, int32_t, int32_t) noexcept>(SetUnitStat)(other, StatLife,
	                                                                             std::max(0, before - half), 0);
	++g_shared;
	return halved;
}

void SharedPoison(const D2RL::PluginContext*, D2RL::Combat::TimedStateEvent* event, void*) noexcept {
	// PD2's own guard also wants the attacker
	if (g_copying || event == nullptr || event->sourceUnit == nullptr || event->targetUnit == nullptr || event->value <= 0 ||
	    event->duration <= 0) {
		return;
	}
	auto* victim = static_cast<Unit*>(event->targetUnit);
	if (Unit* other = pd2::rathma::Partner(static_cast<Game*>(event->game), victim); other != nullptr) {
		g_copying = true;  // a5..a7 as the hit's own call (0x44d262): its skill, -1, -1
		d2r::Engine<PoisonFn>(d2r::sig::PoisonApply)(static_cast<Unit*>(event->sourceUnit), other, event->value,
		                                             event->duration, static_cast<int32_t>(event->skillId), -1, -1);
		g_copying = false;
		++g_poisons;
	}
}

}  // namespace

auto InstallRathmaLife(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> int {
	using namespace d2r::rva;
	// D2RCore's step is in the slot; the wrapper calls it
	g_stepOriginal = *reinterpret_cast<StepFn const*>(d2r::imageBase + DamageTypeStepSlot);
	const uint64_t stepSlot = reinterpret_cast<uint64_t>(g_stepOriginal);
	const bool owned = LoaderOwnsThunkSlots();  // DamageTypeStepSlot is in the loader's .maho block
	const bool step = !owned && stepSlot != 0 &&
	                  context->PatchWriteU64(DamageTypeStepSlot, &stepSlot, sizeof(stepSlot), reinterpret_cast<uint64_t>(&SharedStep));
	const D2RL::CombatService* combat = nullptr;
	const D2RL::Combat::TimedStateListener listener {.structSize = D2RL::Combat::TimedStateListenerSize,
	                                                 .stateId = 2,  // poison
	                                                 .callback = SharedPoison};
	D2RL::Combat::ListenerHandle handle = D2RL::Combat::InvalidHandle;
	const bool poison = d2r::sig::PoisonApply.state == sigscan::State::Ok &&
	                    context->QueryService(&combat) == D2RL::ServiceQueryResult::Success &&
	                    D2RL::HasCombatServiceField(combat, D2RL::CombatServiceRequiredSize) &&
	                    combat->registerTimedStateListener(context, &listener, &handle) == D2RL::Combat::Result::Success;
	std::snprintf(report, reportSize, "damage step%s; poison%s",
	              owned ? " off (loader 1.4 owns DamageTypeStepSlot)" : step ? "" : " FAILED (slot write)",
	              poison ? "" : " FAILED (no combat service or PoisonApply)");
	return (step ? 1 : 0) + (poison ? 1 : 0);
}

auto RathmaLifeCounters(char* out, size_t size) noexcept -> void {
	std::snprintf(out, size, "rathma life: %u halved hits, %u taken from the other clone, %u poisons copied",
	              g_hits.load(), g_shared.load(), g_poisons.load());
}

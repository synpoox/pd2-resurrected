#include "lan_progress.h"

#include "host_game.h"
#include "lan_identity.h"

#include <D2RLPlugin/context.h>
#include <D2RLPlugin/lifecycle_events.h>

namespace pd2::lan {
namespace {

void OnMonsterDeath(const D2RL::PluginContext*, const D2RL::Lifecycle::MonsterDeathEvent* event, void*) noexcept {
	using namespace D2RL::Lifecycle;
	if (!event || event->structSize < sizeof(*event) || event->gameId > 0xffff ||
	    event->monster.type != UnitType::Monster || event->monster.id == InvalidUnitId ||
	    event->killer.type != UnitType::Player || event->killer.id == InvalidUnitId) return;
	const auto game = d2r::FindHostGame();
	if (game.game && game.id == event->gameId) {
		RecordProgress(game.game, event->killer.id, persistence::LanCounter::MonsterKills, event->monster.id, 1);
	}
}

}  // namespace

auto InstallProgress(const D2RL::PluginContext* context) noexcept -> bool {
	const D2RL::LifecycleService* lifecycle = nullptr;
	if (!ProgressAvailable() || context->QueryService(&lifecycle) != D2RL::ServiceQueryResult::Success ||
	    !D2RL::HasLifecycleServiceField(lifecycle, D2RL::LifecycleServiceRequiredSize) ||
	    !lifecycle->registerMonsterDeathListener) return false;
	const D2RL::Lifecycle::MonsterDeathListener listener {sizeof(listener), 0, OnMonsterDeath, nullptr};
	D2RL::Lifecycle::ListenerHandle handle {};
	return lifecycle->registerMonsterDeathListener(context, &listener, &handle) == D2RL::Lifecycle::Result::Success;
}

auto RecordProgress(d2r::Game* game, uint32_t playerId, persistence::LanCounter counter,
                    uint32_t eventId, uint32_t amount) noexcept -> bool {
	persistence::LanWrite write {};
	if (!amount || !ResolveProgressActor(game, playerId, write)) return false;
	write.counter = counter;
	write.eventId = eventId;
	write.amount = amount;
	return persistence::QueueLanWrite(write);
}

}  // namespace pd2::lan

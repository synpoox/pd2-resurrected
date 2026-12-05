#include "character_time.h"

#include "host_game.h"
#include "lan_identity.h"

#include <D2RLPlugin/threads.h>

#include <windows.h>
#include <bcrypt.h>

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <thread>

namespace pd2::playtime {
namespace {

using namespace std::chrono;
using namespace std::chrono_literals;
using Clock = steady_clock;
namespace store = persistence;
constexpr auto Counter = store::LanCounter::PlaytimeSeconds;

struct Actor {
	store::LanWrite write;
	Clock::time_point settled;
};
struct Local {
	d2r::Game* game;
	uint32_t unit;
	store::HomeIdentity identity;
	store::ProgressSession session;
	int64_t created;
};

std::mutex g_lock;
Local g_local {};
std::array<Actor, 16> g_actors {};
std::jthread g_clock;
uint32_t g_event = 0;
bool g_enabled = false;
bool g_ready = false;
bool g_sampleQueued = false;
store::HomeIdentity g_replica {};
int64_t g_replicaCreated = 0;

auto SameActor(const store::LanWrite& first, const store::LanWrite& second) noexcept -> bool {
	return first.session == second.session && first.identity.View().account == second.identity.View().account &&
	       first.identity.View().character == second.identity.View().character;
}

void Save(Actor& actor, Clock::time_point now) noexcept {
	const auto elapsed = duration_cast<seconds>(now - actor.settled);
	if (elapsed <= 0s && !actor.write.createdUnixSeconds) return;
	auto write = actor.write;
	write.counter = Counter;
	write.eventId = g_event;
	write.amount = static_cast<uint32_t>(elapsed.count());
	if (store::QueueLanWrite(write)) {
		++g_event;
		actor.settled += elapsed;
		actor.write.createdUnixSeconds.reset();
	}
}

void Sample(const D2RL::PluginContext*, void*) noexcept {
	{
		std::lock_guard lock(g_lock);
		g_sampleQueued = false;
	}
	if (d2r::sig::ClientUnit.state != sigscan::State::Ok || d2r::sig::GameKey.state != sigscan::State::Ok ||
	    d2r::sig::GameById.state != sigscan::State::Ok) return;
	auto* game = d2r::FindHostGame().game;
	if (!game) return;
	const auto getUnit = d2r::Engine<d2r::Unit* (*)(void*, int32_t) noexcept>(d2r::sig::ClientUnit);
	const auto now = Clock::now();
	std::array<store::LanWrite, 16> live {};
	size_t count = 0;
	auto* client = d2r::At<void*>(game, d2r::rva::GameClients);
	for (unsigned i = 0; client && i < live.size(); ++i, client = d2r::At<void*>(client, d2r::rva::ClientNext)) {
		auto* unit = getUnit(client, 0);
		if (!unit || d2r::At<uint32_t>(unit, 0) != 0) continue;
		const auto unitId = d2r::At<uint32_t>(unit, d2r::rva::UnitIdField);
		auto& write = live[count];
		if (d2r::At<uint32_t>(client, 0) == 0) {
			if (!ResolveLocalProgress(game, unitId, write)) continue;
		} else if (!lan::ResolveProgressActor(game, unitId, write)) {
			continue;
		}
		++count;
	}
	std::lock_guard lock(g_lock);
	if (!g_enabled || !g_ready || g_local.game != game) return;
	for (auto& actor : g_actors) {
		if (actor.write.session == store::ProgressSession{}) continue;
		const auto end = live.begin() + count;
		const auto current = std::find_if(live.begin(), end, [&](const auto& write) { return SameActor(write, actor.write); });
		if (current == end) {
			actor = {};
		} else {
			Save(actor, now);
			*current = {};
		}
	}
	auto actor = g_actors.begin();
	for (size_t i = 0; i < count; ++i) {
		auto& write = live[i];
		if (write.session == store::ProgressSession{}) continue;
		actor = std::find_if(actor, g_actors.end(), [](const auto& item) {
			return item.write.session == store::ProgressSession{};
		});
		if (actor == g_actors.end()) break;
		if (!write.guest) write.createdUnixSeconds = g_local.created;
		*actor = {write, now};
		Save(*actor, now);
		++actor;
	}
}

void FormatDuration(const char* label, int64_t seconds, bool age, char* text, size_t capacity) noexcept {
	char fields[80] {};
	size_t size = 0;
	const auto add = [&](int64_t unit, char suffix) {
		if (unit > 1 && seconds < unit) return;
		const int n = std::snprintf(fields + size, sizeof(fields) - size, "%s%lld%c",
		                            size ? " " : "", static_cast<long long>(seconds / unit), suffix);
		size += static_cast<size_t>(n);
		seconds %= unit;
	};
	if (age) {
		add(31536000, 'y');
		add(86400, 'd');
	}
	add(3600, 'h');
	add(60, 'm');
	add(1, 's');
	std::snprintf(text, capacity, "%s%s", label, fields);
}

}  // namespace

auto Start(const D2RL::PluginContext* context, const D2RL::ThreadService* threads) noexcept -> bool {
	try {
		g_clock = std::jthread([context, threads](std::stop_token stop) {
			while (!stop.stop_requested()) {
				std::this_thread::sleep_for(250ms);
				if (stop.stop_requested()) break;
				std::lock_guard lock(g_lock);
				if (!g_enabled || !g_ready || !g_local.game || g_sampleQueued) continue;
				g_sampleQueued = threads->runOnGameThread(context, Sample, nullptr) == D2RL::Threads::Result::Success;
			}
		});
		std::lock_guard lock(g_lock);
		g_enabled = true;
		return true;
	} catch (...) {
		return false;
	}
}

void GameLeft() noexcept {
	std::lock_guard lock(g_lock);
	const auto now = Clock::now();
	for (auto& actor : g_actors) {
		if (actor.write.session != store::ProgressSession{} && !actor.write.guest) Save(actor, now);
		actor = {};
	}
	g_ready = false;
	g_sampleQueued = false;
	g_replica = {};
	g_replicaCreated = 0;
	g_local = {};
	g_event = 0;
}

void Stop() noexcept {
	if (g_clock.joinable()) {
		g_clock.request_stop();
		g_clock.join();
	}
	GameLeft();
	std::lock_guard lock(g_lock);
	g_enabled = false;
}

void LocalReady(uint32_t unitId) noexcept {
	{
		std::lock_guard lock(g_lock);
		g_ready = true;
		if (g_local.game) {
			if (g_local.unit == unitId && g_local.identity.key[0] && g_actors.front().write.session == store::ProgressSession{}) {
				auto& actor = g_actors.front();
				actor.write.identity = g_local.identity;
				actor.write.session = g_local.session;
				actor.write.createdUnixSeconds = g_local.created;
				actor.settled = Clock::now();
				Save(actor, actor.settled);
			}
			return;
		}
	}
	using namespace d2r::rva;
	if (d2r::sig::UnitPlayerData.state != sigscan::State::Ok || !d2r::BoundCoreStamp()) return;
	// PlayerData starts with the character name (D2R 93847, Wrong count log at 0x4b3ee0).
	auto* unit = d2r::Engine<d2r::Unit* (*)(uint32_t) noexcept>(ClientPlayer)(d2r::Engine<uint32_t (*)() noexcept>(LocalPlayerSlot)());
	if (!unit || d2r::At<uint32_t>(unit, 0) != 0 || d2r::At<uint32_t>(unit, UnitIdField) != unitId) return;
	const auto* data = d2r::Engine<const char* (*)(d2r::Unit*) noexcept>(d2r::sig::UnitPlayerData)(unit);
	if (!data) return;
	char name[16] {};
	std::memcpy(name, data, sizeof(name) - 1);
	store::HomeIdentity replica {};
	int64_t created = 0;
	if (store::ResolveReplicaIdentity(name, replica, created)) {
		std::lock_guard lock(g_lock);
		g_replica = replica;
		g_replicaCreated = created;
	}
}

auto ReadReplicaTimes() noexcept -> std::optional<CharacterTimes> {
	store::HomeIdentity identity {};
	int64_t created = 0;
	{
		std::lock_guard lock(g_lock);
		identity = g_replica;
		created = g_replicaCreated;
	}
	auto times = ReadCharacterTimes(identity.View());
	if (times && !times->createdUnixSeconds && created) times->createdUnixSeconds = created;
	return times;
}

void RememberLocal(d2r::Game* game, d2r::Unit* unit, const store::HomeIdentity& identity,
                   int64_t fileCreatedUnixSeconds) noexcept {
	store::ProgressSession session {};
	if (BCryptGenRandom(nullptr, session.data(), static_cast<ULONG>(session.size()),
	                    BCRYPT_USE_SYSTEM_PREFERRED_RNG) != 0) return;
	std::lock_guard lock(g_lock);
	g_local = {game, d2r::At<uint32_t>(unit, d2r::rva::UnitIdField), identity, session, fileCreatedUnixSeconds};
}

auto ResolveLocalProgress(d2r::Game* game, uint32_t unitId, store::LanWrite& write) noexcept -> bool {
	std::lock_guard lock(g_lock);
	if (g_local.game != game || g_local.unit != unitId || !g_local.identity.key[0]) return false;
	write.identity = g_local.identity;
	write.session = g_local.session;
	write.guest = false;
	return true;
}

auto ReadCharacterTimes(store::CharacterKey key) noexcept -> std::optional<CharacterTimes> {
	if (key.character.empty()) return std::nullopt;
	const auto played = store::ReadLanTotal(key, Counter);
	if (!played) return std::nullopt;
	const auto created = store::ReadCreationTime(key);
	if (!created) return std::nullopt;
	return CharacterTimes {*played, *created ? created : std::nullopt};
}

void FormatPlayed(int64_t seconds, char* text, size_t capacity) noexcept {
	FormatDuration("Time Played: ", seconds > 0 ? seconds : 0, false, text, capacity);
}

void FormatAge(std::optional<int64_t> created, char* text, size_t capacity) noexcept {
	const auto now = duration_cast<seconds>(system_clock::now().time_since_epoch()).count();
	if (created && *created > 0 && *created <= now) {
		FormatDuration("Character's Age: ", now - *created, true, text, capacity);
	} else {
		std::snprintf(text, capacity, "Character's Age: ancient");
	}
}

}  // namespace pd2::playtime

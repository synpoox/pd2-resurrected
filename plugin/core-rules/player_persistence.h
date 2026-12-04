#pragma once

#include "player_store.h"


#include <cstdint>

namespace D2RL { struct PluginContext; }

namespace pd2::persistence {

struct HomeIdentity {
	bool local;
	char key[80];
	auto View() const noexcept -> CharacterKey { return {local ? "local" : "lan-guest", key}; }
};

struct HomeWrite {
	HomeIdentity identity;
	uint64_t generation;
	uint64_t gameKey;
	uint16_t gameId;
	uint32_t unitId;
	int act;
};

using HomeWriteComplete = void (*)(const HomeWrite&, bool committed) noexcept;

auto StartPlayerPersistence(const D2RL::PluginContext* context, HomeWriteComplete complete) noexcept -> bool;
void CheckpointPlayerPersistence() noexcept;
void StopPlayerPersistence() noexcept;
auto ResolveHomeIdentity(const char* name, bool local, HomeIdentity& identity) noexcept -> bool;
auto ReadHome(const HomeIdentity& identity) noexcept -> int;
auto QueueHomeWrite(const HomeWrite& write) noexcept -> bool;

}  // namespace pd2::persistence

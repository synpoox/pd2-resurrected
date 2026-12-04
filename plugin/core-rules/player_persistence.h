#pragma once

#include "player_store.h"


#include <cstdint>

namespace D2RL { struct PluginContext; }

namespace pd2::persistence {

struct HomeIdentity {
	char account[37];
	char key[80];
	auto View() const noexcept -> CharacterKey { return {account[0] ? account : "local", key}; }
};

struct HomeWrite {
	HomeIdentity identity;
	uint64_t generation;
	uint64_t gameKey;
	uint16_t gameId;
	uint32_t unitId;
	int act;
	uint32_t clientId;
	std::array<uint8_t, 16> ticket;
};

using HomeWriteComplete = void (*)(const HomeWrite&, bool committed) noexcept;

auto StartPlayerPersistence(const D2RL::PluginContext* context, HomeWriteComplete complete) noexcept -> bool;
void CheckpointPlayerPersistence() noexcept;
void StopPlayerPersistence() noexcept;
auto ResolveHomeIdentity(const char* name, const std::array<uint8_t, 32>* digest, HomeIdentity& identity) noexcept -> bool;
auto ReadHome(const HomeIdentity& identity) noexcept -> int;
auto QueueHomeWrite(const HomeWrite& write) noexcept -> bool;

}  // namespace pd2::persistence

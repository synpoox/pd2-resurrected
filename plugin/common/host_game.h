#pragma once

#include "pd2_engine.h"

#include <atomic>

namespace d2r {

struct HostGame {
	Game* game;
	uint16_t id;
	uint64_t key;
};

// Offline and on a TCP/IP host there is one authoritative game in this process.
// Resolve it afresh so a cached ID can never leave the caller with an old pointer.
inline auto FindHostGame() noexcept -> HostGame {
	static std::atomic<uint16_t> lastId {0};
	const auto at = [](uint16_t id) noexcept -> HostGame {
		const uint64_t key = Engine<uint64_t (*)(uint16_t) noexcept>(sig::GameKey)(id);
		auto* game = key != 0 ? Engine<Game* (*)(uint64_t) noexcept>(sig::GameById)(key) : nullptr;
		return game != nullptr && At<uint16_t>(game, rva::GameIdField) == id ? HostGame{game, id, key} : HostGame{};
	};
	if (const auto current = at(lastId.load()); current.game != nullptr) {
		return current;
	}
	for (uint16_t id = 1; id <= 0x400; ++id) {  // GameKey accepts IDs 1 to 0x400.
		if (const auto current = at(id); current.game != nullptr) {
			lastId.store(id);
			return current;
		}
	}
	return {};
}

}  // namespace d2r

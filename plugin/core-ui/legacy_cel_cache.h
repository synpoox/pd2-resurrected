#pragma once

#include <cstddef>
#include <cstdint>
#include <limits>

namespace D2RL {
struct PluginContext;
}

namespace legacy_cel_cache {

// The renderer owns these records. A DC6 cache entry points back to the exact
// frame field containing its packed handle.
struct Entry {
	std::byte reserved0[8];
	uint32_t kind;
	std::byte reserved1[16];
	uint8_t active;
	std::byte reserved2[11];
	const uint32_t* owner;
	std::byte reserved3[40];
};

struct Pool {
	std::byte reserved[8];
	const Entry* entries;
	size_t count;
};

static_assert(offsetof(Entry, active) == 0x1c && offsetof(Entry, owner) == 0x28 && sizeof(Entry) == 0x58);
static_assert(offsetof(Pool, entries) == 8 && offsetof(Pool, count) == 0x10);

inline constexpr size_t PoolCount = 10;
using Pools = Pool* [PoolCount];

inline auto OwnedPool(const uint32_t* handle, const Pools& pools, uint16_t slot) noexcept -> Pool* {
	const uint32_t index = *handle & 0xf;
	if (index >= PoolCount || slot == 0 || slot > std::numeric_limits<int16_t>::max()) {
		return nullptr;
	}
	Pool* pool = pools[index];
	if (pool == nullptr || pool->entries == nullptr || slot > pool->count) {
		return nullptr;
	}
	const Entry& entry = pool->entries[slot - 1];
	return entry.kind == 1 && entry.active && entry.owner == handle ? pool : nullptr;
}

void Install(const D2RL::PluginContext* context, char* report, size_t size) noexcept;

}  // namespace legacy_cel_cache

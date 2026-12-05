#include "legacy_cel_cache.h"

using namespace legacy_cel_cache;

int main() {
	uint32_t frameHandles[] = {(1u << 4) | 3, (1u << 4) | 3};
	uint32_t& handle = frameHandles[0];
	Entry entry {.kind = 1, .active = 1, .owner = &handle};
	Pool pool {.entries = &entry, .count = 1};
	Pools pools {};
	pools[3] = &pool;
	if (OwnedPool(&handle, pools, 1) != &pool) {
		return 1;
	}
	if (OwnedPool(&frameHandles[1], pools, 1) != nullptr) {
		return 2;
	}
	handle = (3180u << 4) | 3;
	if (OwnedPool(&handle, pools, 3180) != nullptr) {
		return 3;
	}
	handle = (1u << 4) | 15;
	if (OwnedPool(&handle, pools, 1) != nullptr) {
		return 4;
	}
	handle = (1u << 4) | 3;
	entry.active = 0;
	if (OwnedPool(&handle, pools, 1) != nullptr || OwnedPool(&handle, pools, 0) != nullptr) {
		return 5;
	}
	handle = (32768u << 4) | 3;
	pool.count = 32768;
	if (OwnedPool(&handle, pools, 32768) != nullptr) {
		return 6;
	}
	handle = (1u << 4) | 3;
	pool.count = 1;
	entry.active = 1;
	entry.kind = 4;
	if (OwnedPool(&handle, pools, 1) != nullptr) {
		return 7;
	}
	pools[3] = nullptr;
	if (OwnedPool(&handle, pools, 1) != nullptr) {
		return 8;
	}
}

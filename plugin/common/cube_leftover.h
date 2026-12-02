// Cube leftovers in a hosted game (#2129): who the host makes a stack's leftover for, how many units come back, and the
// one-batch gate. No engine types, so plugin/tests/cube_leftover_check.cpp runs it on the host.
#pragma once

#include <atomic>
#include <cstdint>

namespace pd2::cubeleftover {

// The presser, as the host's server thread sees it
enum class Owner : uint8_t {
	Local,    // the host's own player
	Named,    // a remote player whose core-rules named its unit id to the host
	Unknown,  // a remote player with no named peer: the host has no handle to make items for
};

constexpr auto OwnerOf(uint32_t presser, uint32_t local, bool named) noexcept -> Owner {
	return presser == local ? Owner::Local : named ? Owner::Named : Owner::Unknown;
}

// D2R's executor takes every cube item whole, so the transmute may run only when the leftover can come back
constexpr auto MayConsume(Owner owner) noexcept -> bool {
	return owner != Owner::Unknown;
}

// Units to make back for a stack of `original` the row leaves `rest` of, once the executor ran. `now`: that stack's
// quantity if it is still in the cube (0: taken). A kept stack (useitem) is whole, so nothing; one the row cut to its
// output (usetype,..,mod: quantity 1) gets back what it lost.
constexpr auto Back(uint32_t original, uint32_t rest, int32_t now) noexcept -> uint32_t {
	if (now <= 0) {
		return rest;
	}
	return original > static_cast<uint32_t>(now) ? original - static_cast<uint32_t>(now) : 0;
}

// One batch in flight between the executor hook (server thread) and its queued job (game thread). A new game drops
// queued game work, so Reset frees the gate and makes the old job's ticket stale: it makes nothing in the new game.
class Gate {
public:
	// Server thread: true and a ticket when no batch is in flight
	auto Begin(uint32_t& ticket) noexcept -> bool {
		if (busy_.exchange(true, std::memory_order_acquire)) {
			return false;
		}
		ticket = generation_.load(std::memory_order_acquire);
		return true;
	}
	// The queued job: true when its batch is still this game's; frees the gate then
	auto Finish(uint32_t ticket) noexcept -> bool {
		if (ticket != generation_.load(std::memory_order_acquire)) {
			return false;
		}
		busy_.store(false, std::memory_order_release);
		return true;
	}
	// The job could not be queued: nothing was consumed (the transmute is refused)
	void Abort() noexcept {
		busy_.store(false, std::memory_order_release);
	}
	// A new game or a left one
	void Reset() noexcept {
		generation_.fetch_add(1, std::memory_order_acq_rel);
		busy_.store(false, std::memory_order_release);
	}
	auto Busy() const noexcept -> bool {
		return busy_.load(std::memory_order_acquire);
	}

private:
	std::atomic<bool> busy_ {false};
	std::atomic<uint32_t> generation_ {0};
};

}  // namespace pd2::cubeleftover

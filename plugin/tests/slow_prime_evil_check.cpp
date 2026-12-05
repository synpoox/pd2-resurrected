// Slow's hide/re-show around nested hit dispatches (#2004), and its restore after a node is replaced mid-dispatch (#2849).
#include "../core-rules/skill/slow_prime_evil.cpp"

#include <array>
#include <cstdio>
#include <cstdlib>

namespace {
std::array<uint8_t, 0x200> attacker {}, primeEvil {}, plain {}, gameBytes {}, primeRow {}, plainRow {};
std::array<uint8_t, 0x40> slowNode {};
void Check(bool ok, const char* name) {
	std::printf("%s %s\n", ok ? "PASS" : "FAIL", name);
	if (!ok) {
		std::exit(1);
	}
}
template <class T> void Put(void* p, int offset, T value) { std::memcpy(static_cast<uint8_t*>(p) + offset, &value, sizeof(value)); }
auto Record(uint32_t, int32_t id) noexcept -> const uint8_t* { return id == 1 ? primeRow.data() : plainRow.data(); }
auto Event() -> uint16_t { return At<uint16_t>(slowNode.data(), d2r::rva::EventNodeEvent); }
void Fresh() {
	slowNode = {};
	Put(slowNode.data(), d2r::rva::EventNodeEvent, uint16_t {5});
	Put(slowNode.data(), d2r::rva::EventNodeStat, int32_t {StatSlow});
	Put(slowNode.data(), d2r::EventNodeLayer, uint16_t {7});
	Put(slowNode.data(), d2r::EventNodeHandler, uint64_t {0xaaaa});
}
}  // namespace

int main() {
	using namespace d2r::rva;
	d2r::imageBase = reinterpret_cast<uint64_t>(&Record) - MonStatsRecord;
	auto* game = reinterpret_cast<Game*>(gameBytes.data());
	auto* unit = reinterpret_cast<Unit*>(attacker.data());
	auto* prime = reinterpret_cast<Unit*>(primeEvil.data());
	auto* other = reinterpret_cast<Unit*>(plain.data());
	for (auto* u : {prime, other}) {
		Put(u, UnitType, int32_t {UnitMonster});
	}
	Put(prime, UnitClassId, int32_t {1});
	Put(primeRow.data(), MonFlags, uint32_t {MonPrimeEvil});
	Put(unit, UnitEventNodes, slowNode.data());

	Fresh();
	SlowNodes outer, inner;
	SlowPrimeEvilBegin(game, 5, unit, prime, outer);
	Check(Event() == NoEvent, "a prime evil hides the slow node");
	SlowPrimeEvilBegin(game, 5, unit, other, inner);
	Check(Event() == 5, "a nested splash on another monster shows it again");
	SlowPrimeEvilEnd(inner);
	SlowPrimeEvilEnd(outer);
	Check(Event() == 5, "both ends restore the node");

	// The nested dispatch frees the node and registers another stat's melee event at the same address
	Fresh();
	SlowPrimeEvilBegin(game, 5, unit, prime, outer);
	SlowPrimeEvilBegin(game, 5, unit, other, inner);
	Put(slowNode.data(), EventNodeStat, int32_t {198});
	Put(slowNode.data(), d2r::EventNodeHandler, uint64_t {0xbbbb});
	SlowPrimeEvilEnd(inner);
	Check(Event() == 5, "a replacement at a reused address is not hidden (#2849)");
	SlowPrimeEvilEnd(outer);
	Check(Event() == 5 && At<int32_t>(slowNode.data(), EventNodeStat) == 198, "the outer end leaves the replacement alone");

	// The node is unlinked during the dispatch: nothing is written to it
	Fresh();
	SlowPrimeEvilBegin(game, 5, unit, prime, outer);
	Put(unit, UnitEventNodes, static_cast<uint8_t*>(nullptr));
	SlowPrimeEvilEnd(outer);
	Check(Event() == NoEvent, "an unlinked node is not written (#2849)");
	return 0;
}

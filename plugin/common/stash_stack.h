// The RotW stash tabs (Gems, Materials, Runes) with PD2's stacks (#1537), with no engine types so
// tests/stash_stack_check.cpp builds it on the host. A tab slot keeps a count byte (at most 255) that D2R raises by one per
// item put in; a PD2 stack is `quantity` items (stat 70; a single may have none), so it raises the count by that many.
#pragma once

#include <cstddef>
#include <cstdint>

namespace pd2::stashstack {

// 255 is the ceiling of the saved 8-bit count. The limit in force is D2RCore's `set_materials_limit` (default 99): past it D2RCore's
// own add stops and loses the rest, so the plugin must refuse there (#1767). stash_stacks.cpp reads it from D2RCore (CoreLimit);
// LimitOf is core-ui's reading of the toml for the tooltip and the settings repair.
inline constexpr int32_t TabMax = 255;
inline constexpr int32_t DefaultLimit = 99;

// The limit in force for a `set_materials_limit` read from the toml (-1: no key)
constexpr auto LimitOf(int32_t raw) noexcept -> int32_t {
	return raw < 1 ? DefaultLimit : raw > TabMax ? TabMax : raw;
}

// How many items a stack of `quantity` is
constexpr auto Units(int32_t quantity) noexcept -> int32_t {
	return quantity < 1 ? 1 : quantity;
}

// How many of a stack of `quantity` a slot holding `count` takes under `limit` (the toml's set_materials_limit), and what is left (#1816)
struct TopUp {
	int32_t added;
	int32_t left;
};
constexpr auto TopUpOf(uint8_t count, int32_t quantity, int32_t limit) noexcept -> TopUp {
	const int32_t cap = limit > TabMax ? TabMax : limit;
	const int32_t room = cap > count ? cap - count : 0;
	const int32_t units = Units(quantity);
	const int32_t added = units < room ? units : room;
	return {added, units - added};
}

// Whether a deposit is taken: only a stack that fits whole. D2R detaches the source before its add, and a short add cannot
// put it back (game check, #2616), so a stack that does not fit is refused before the source moves and split to what fits
// (socket_stack.h SplitOff) for the next click.
constexpr auto Takes(uint8_t count, int32_t quantity, int32_t limit) noexcept -> bool {
	const TopUp t = TopUpOf(count, quantity, limit);
	return t.added > 0 && t.left == 0;
}

// The byte the count relay gives D2R's fixed `cmp al,0x63; jb accept`: 0 takes the deposit, 255 refuses it
constexpr auto CountAnswer(uint8_t count, int32_t quantity, int32_t limit) noexcept -> uint8_t {
	return Takes(count, quantity, limit) ? 0 : 255;
}

// The bytes that send `size` stock bytes at `site` (ending in or holding a `0f 8x rel32` at `jccAt`) through a relay:
// `call relay` (E8), the same jcc to the same target, then NOPs. False when either rel32 does not reach, the jcc is not a
// `0f 8x`, or the patch does not fit. The relay redoes the stock instructions the call replaced (#2694).
constexpr auto RelayPatch(uint64_t site, uint64_t relay, const uint8_t* stock, size_t jccAt, size_t size, uint8_t* out) noexcept -> bool {
	if (size < 11 || jccAt + 6 > size || stock[jccAt] != 0x0f || (stock[jccAt + 1] & 0xf0) != 0x80) {
		return false;
	}
	const int32_t old = static_cast<int32_t>(stock[jccAt + 2] | stock[jccAt + 3] << 8 | stock[jccAt + 4] << 16 |
	                                         static_cast<uint32_t>(stock[jccAt + 5]) << 24);
	const int64_t target = static_cast<int64_t>(site + jccAt + 6) + old;
	const int64_t toRelay = static_cast<int64_t>(relay) - static_cast<int64_t>(site + 5);
	const int64_t toTarget = target - static_cast<int64_t>(site + 11);
	if (toRelay != static_cast<int32_t>(toRelay) || toTarget != static_cast<int32_t>(toTarget)) {
		return false;
	}
	const auto put = [out](size_t at, int64_t v) {
		for (size_t i = 0; i < 4; ++i) {
			out[at + i] = static_cast<uint8_t>(static_cast<uint64_t>(v) >> (8 * i));
		}
	};
	out[0] = 0xe8;
	put(1, toRelay);
	out[5] = 0x0f;
	out[6] = stock[jccAt + 1];
	put(7, toTarget);
	for (size_t i = 11; i < size; ++i) {
		out[i] = 0x90;
	}
	return true;
}

// The relay stubs the patched sites call (#2694); `target` is the C++ relay. The patched site's [rsp+0x68] is the stub's
// [rsp+0xb8] after the pushed return address and `sub rsp,0x48`. Each stub is at most StubSize bytes.
// Count: (rax, rdi, rbx, rbp, r15) -> relay; then `mov rcx,[caller rsp+0x68]; cmp al,0x63`, the instructions it replaced.
inline constexpr uint8_t CountStubHead[] = {0x48, 0x83, 0xec, 0x48, 0x4c, 0x89, 0x7c, 0x24, 0x20, 0x48, 0x89, 0xc1,
                                            0x48, 0x89, 0xfa, 0x49, 0x89, 0xd8, 0x49, 0x89, 0xe9, 0x48, 0xb8};
inline constexpr uint8_t CountStubTail[] = {0xff, 0xd0, 0x48, 0x8b, 0x8c, 0x24, 0xb8, 0x00, 0x00, 0x00, 0x48, 0x83, 0xc4, 0x48, 0x3c, 0x63, 0xc3};
// Add: (rax, rdi, r15, rbx, rbp) -> relay; then `mov r15,rax; test rax,rax`.
inline constexpr uint8_t AddStubHead[] = {0x48, 0x83, 0xec, 0x48, 0x48, 0x89, 0x6c, 0x24, 0x20, 0x48, 0x89, 0xc1,
                                          0x48, 0x89, 0xfa, 0x4d, 0x89, 0xf8, 0x49, 0x89, 0xd9, 0x48, 0xb8};
inline constexpr uint8_t AddStubTail[] = {0xff, 0xd0, 0x48, 0x83, 0xc4, 0x48, 0x49, 0x89, 0xc7, 0x48, 0x85, 0xc0, 0xc3};
inline constexpr size_t StubSize = 0x40;

// Writes head, the 8-byte `mov rax,imm64` operand `target`, then tail; returns the bytes written
template <size_t H, size_t T>
constexpr auto WriteStub(uint8_t* out, const uint8_t (&head)[H], uint64_t target, const uint8_t (&tail)[T]) noexcept -> size_t {
	static_assert(H + 8 + T <= StubSize);
	for (size_t i = 0; i < H; ++i) {
		out[i] = head[i];
	}
	for (size_t i = 0; i < 8; ++i) {
		out[H + i] = static_cast<uint8_t>(target >> (8 * i));
	}
	for (size_t i = 0; i < T; ++i) {
		out[H + 8 + i] = tail[i];
	}
	return H + 8 + T;
}

// D2RCore's own limit (#2656). Its count getter and its add, the two functions behind the deposit's thunks, compare the
// slot's count with one dword of D2RCore's data, its set_materials_limit as D2RCore resolved it, read through a dword getter
// (loader 1.4.0, D2RCore 0x6b0f6e5b: #109 0x47b200 `lea rcx,[rip+X] / xor ebx,ebx / xor edx,edx / call / cmp [rdi+0x9c],eax`;
// IncrementAdvancedStashItemQuantity 0xa19132 `lea rcx,[rip+X] / xor edx,edx / call / mov ecx,[rdi+0x9c] / cmp ecx,eax / jae`).
// The plugin reads that dword, so its fit check and D2RCore's add use one limit. The patterns start after the lea's REX
// byte, so its disp32 is at bytes 2-5 as RipTarget reads it. -1 in a pattern is any byte.
inline constexpr int16_t CoreCountLimit[] = {0x8d, 0x0d, -1, -1, -1, -1, 0x31, 0xdb, 0x31, 0xd2, 0xe8, -1, -1, -1, -1, 0x39, 0x87, 0x9c, 0x00, 0x00, 0x00};
inline constexpr int16_t CoreAddLimit[] = {0x8d, 0x0d, -1, -1, -1, -1, 0x31, 0xd2, 0xe8, -1, -1, -1, -1, 0x8b, 0x8f, 0x9c, 0x00, 0x00, 0x00, 0x39, 0xc1, 0x73};

// The address of the rip-relative dword that `pattern` loads (its bytes 2-5), in `code` loaded at `at`; 0 when it is absent
template <size_t N>
constexpr auto RipTarget(const uint8_t* code, size_t size, uint64_t at, const int16_t (&pattern)[N]) noexcept -> uint64_t {
	for (size_t i = 0; i + N <= size; ++i) {
		size_t k = 0;
		while (k < N && (pattern[k] < 0 || code[i + k] == pattern[k])) {
			++k;
		}
		if (k == N) {
			const uint32_t rel = code[i + 2] | code[i + 3] << 8 | code[i + 4] << 16 | static_cast<uint32_t>(code[i + 5]) << 24;
			return at + i + 6 + static_cast<int32_t>(rel);
		}
	}
	return 0;
}

// The limit in force for D2RCore's dword: what its add stops at, at most the saved byte's 255
constexpr auto CoreLimit(uint32_t raw) noexcept -> int32_t {
	return raw > TabMax ? TabMax : static_cast<int32_t>(raw);
}

// The first native add has already succeeded. The caller publishes the last increment when we return success.
template <typename AddOne, typename Publish, typename KeepSource>
auto FinishTopUp(int32_t wanted, int32_t planned, AddOne addOne, Publish publish, KeepSource keepSource) noexcept -> bool {
	int32_t added = 1;
	for (; added < planned; ++added) {
		publish();
		if (!addOne()) {
			keepSource(wanted - added);
			return false;
		}
	}
	if (added == wanted) {
		return true;
	}
	publish();
	keepSource(wanted - added);
	return false;
}

}  // namespace pd2::stashstack

// Charm-row relays for loader 1.4 (#2694), with no engine types so tests/charm_relay_check.cpp builds it on the host.
// D2RLoader 1.4 owns the .maho thunk behind IsCharmUsable and its slot, so the plugin leaves them alone and patches D2R's
// own bytes after each call instead: `jmp stub` over whole instructions. The stub passes (native answer, item, player) to
// the C++ relay, puts its answer in eax, redoes the instructions the jmp covered and jumps back.
#pragma once

#include <cstddef>
#include <cstdint>

namespace pd2::charmrelay {

// x64 register numbers (rax 0 .. r15 15); StackArg reads the caller's [rsp+offset] instead.
enum Reg : uint8_t { Rbx = 3, Rbp = 5, Rsi = 6, Rdi = 7, R12 = 12, R14 = 14, R15 = 15, StackArg = 0xff };

struct Site {
	int32_t patchAt;   // from the call's E8: 5 = right after the call, negative = the argument setup before it
	uint8_t size;      // stock bytes covered by the jmp, whole instructions, no branch lands inside
	uint8_t jccAt;     // offset of a `7x rel8` or `0f 8x rel32` in the covered bytes, NoJcc when none
	Reg item;
	Reg player;
	uint8_t playerStack;  // the caller's rsp offset when player is StackArg
	bool before;          // covers the argument setup before the call: the stub asks itself (native -1) and skips the call
};
inline constexpr uint8_t NoJcc = 0xff;
inline constexpr size_t StubSize = 0x40;

// `mov dst,src` (64-bit)
constexpr auto MovRegs(uint8_t* out, uint8_t dst, uint8_t src) noexcept -> size_t {
	out[0] = static_cast<uint8_t>(0x48 | (src >= 8 ? 4 : 0) | (dst >= 8 ? 1 : 0));
	out[1] = 0x89;
	out[2] = static_cast<uint8_t>(0xc0 | (src & 7) << 3 | (dst & 7));
	return 3;
}

constexpr auto Put32(uint8_t* out, int64_t v) noexcept -> void {
	for (size_t i = 0; i < 4; ++i) {
		out[i] = static_cast<uint8_t>(static_cast<uint64_t>(v) >> (8 * i));
	}
}

// The stub for `site` whose call's E8 is at `call`, written at `stub`; `stock` holds the site's covered bytes. Returns the
// bytes written, 0 when a rel32 does not reach or a byte is not what the table says.
constexpr auto WriteStub(uint8_t* out, uint64_t stub, uint64_t call, const Site& site, const uint8_t* stock, uint64_t relay) noexcept
    -> size_t {
	size_t n = 0;
	const uint8_t head[] = {0x48, 0x83, 0xec, 0x20};  // sub rsp,0x20: the shadow space; rsp stays 16-aligned
	for (const uint8_t b : head) {
		out[n++] = b;
	}
	n += MovRegs(out + n, 2, site.item);  // rdx = item
	if (site.player == StackArg) {        // r8 = [caller rsp + offset], 0x20 further now
		const uint8_t load[] = {0x4c, 0x8b, 0x44, 0x24, static_cast<uint8_t>(site.playerStack + 0x20)};
		for (const uint8_t b : load) {
			out[n++] = b;
		}
	} else {
		n += MovRegs(out + n, 8, site.player);
	}
	if (site.before) {  // mov ecx,-1: the relay asks IsCharmUsable itself
		const uint8_t ask[] = {0xb9, 0xff, 0xff, 0xff, 0xff};
		for (const uint8_t b : ask) {
			out[n++] = b;
		}
	} else {  // mov ecx,eax: the native answer
		out[n++] = 0x89;
		out[n++] = 0xc1;
	}
	out[n++] = 0x48;  // mov rax,relay; call rax; add rsp,0x20
	out[n++] = 0xb8;
	for (size_t i = 0; i < 8; ++i) {
		out[n++] = static_cast<uint8_t>(relay >> (8 * i));
	}
	const uint8_t tail[] = {0xff, 0xd0, 0x48, 0x83, 0xc4, 0x20};
	for (const uint8_t b : tail) {
		out[n++] = b;
	}
	const uint64_t at = call + site.patchAt;
	size_t i = 0;
	while (!site.before && i < site.size) {  // the covered instructions; a jcc becomes `0f 8x rel32` to the same target
		if (i != site.jccAt) {
			out[n++] = stock[i++];
			continue;
		}
		const bool shortJcc = (stock[i] & 0xf0) == 0x70;
		if (!shortJcc && (stock[i] != 0x0f || (stock[i + 1] & 0xf0) != 0x80)) {
			return 0;
		}
		const size_t len = shortJcc ? 2 : 6;
		const int64_t rel = shortJcc ? static_cast<int8_t>(stock[i + 1])
		                             : static_cast<int32_t>(stock[i + 2] | stock[i + 3] << 8 | stock[i + 4] << 16 |
		                                                    static_cast<uint32_t>(stock[i + 5]) << 24);
		const int64_t to = static_cast<int64_t>(at + i + len) + rel - static_cast<int64_t>(stub + n + 6);
		if (to != static_cast<int32_t>(to)) {
			return 0;
		}
		out[n++] = 0x0f;
		out[n++] = static_cast<uint8_t>(shortJcc ? 0x80 | (stock[i] & 0x0f) : stock[i + 1]);
		Put32(out + n, to);
		n += 4;
		i += len;
	}
	// jmp back: after the covered bytes, or past the call the stub stood in for
	const uint64_t back = site.before ? call + 5 : at + site.size;
	const int64_t to = static_cast<int64_t>(back) - static_cast<int64_t>(stub + n + 5);
	if (to != static_cast<int32_t>(to) || n + 5 > StubSize) {
		return 0;
	}
	out[n++] = 0xe9;
	Put32(out + n, to);
	return n + 4;
}

// The site bytes: `jmp stub` then NOPs over the rest of the covered bytes. False when the stub is out of reach.
constexpr auto WriteJump(uint8_t* out, uint64_t at, uint8_t size, uint64_t stub) noexcept -> bool {
	const int64_t to = static_cast<int64_t>(stub) - static_cast<int64_t>(at + 5);
	if (size < 5 || to != static_cast<int32_t>(to)) {
		return false;
	}
	out[0] = 0xe9;
	Put32(out + 1, to);
	for (size_t i = 5; i < size; ++i) {
		out[i] = 0x90;
	}
	return true;
}

}  // namespace pd2::charmrelay

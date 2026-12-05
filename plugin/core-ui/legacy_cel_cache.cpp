#include "legacy_cel_cache.h"

#include "log.h"
#include "sig.h"

#include <D2RLPlugin/api.h>

#include <atomic>
#include <cstdio>

namespace legacy_cel_cache {
namespace {

using Release = void (*)(Pool*, uint16_t) noexcept;
const Pools* g_pools = nullptr;
Release g_release = nullptr;
std::atomic<bool> g_warned {false};

constexpr char FrameReleasePattern[] =
    "8b 09 8b c1 c1 e8 04 85 c0 74 16 83 e1 0f 4c 8d 05 ?? ?? ?? ?? "
    "0f b7 d0 49 8b 0c c8 e9 ?? ?? ?? ?? c3";
constexpr uint8_t FrameReleaseEntry[] = {0x8b, 0x09, 0x8b, 0xc1, 0xc1, 0xe8, 0x04, 0x85, 0xc0, 0x74, 0x16, 0x83, 0xe1, 0x0f};

void ReleaseFrame(const uint32_t* handle) noexcept {
	const uint32_t packed = *handle;
	if (packed >> 4 == 0) {
		return;
	}
	const auto slot = static_cast<uint16_t>(packed >> 4);
	if (Pool* pool = OwnedPool(handle, *g_pools, slot); pool != nullptr) {
		g_release(pool, slot);
	} else if (!g_warned.exchange(true)) {
		plog::Warn("legacy cel cleanup: skipped an invalid DC6 frame cache handle (0x%x)", packed);
	}
}

}  // namespace

void Install(const D2RL::PluginContext* context, char* report, size_t size) noexcept {
	sigscan::Entry callback {"LegacyCelFrameRelease", "legacy-cel", sigscan::Kind::Code, 0, 0, FrameReleasePattern};
	sigscan::Entry pools {"LegacyCelPools", "legacy-cel", sigscan::Kind::Rip, 17, 21, FrameReleasePattern};
	sigscan::Entry release {"LegacyCelReleaseSlot", "legacy-cel", sigscan::Kind::Rip, 29, 33, FrameReleasePattern};
	release.expectedBytes = "66 85 d2 74 66 57 48 83 ec 30 0f bf c2 48 8b f9 ff c8";
	sigscan::Entry* entries[] = {&callback, &pools, &release};
	sigscan::Resolve(entries, 3, context->exeBase, nullptr, 0);
	if (callback.state != sigscan::State::Ok || pools.state != sigscan::State::Ok || release.state != sigscan::State::Ok) {
		std::snprintf(report, size, "off: Legacy cel release signatures unresolved");
		return;
	}
	g_pools = reinterpret_cast<const Pools*>(pools.address);
	g_release = reinterpret_cast<Release>(release.address);
	// The SDK has no renderer cache service. Replace the DC6 release callback,
	// leaving native eviction and valid slot release in the renderer.
	const bool installed = context->InstallInlineHook(callback.rva, FrameReleaseEntry, sizeof FrameReleaseEntry,
	                                                  ReleaseFrame);
	std::snprintf(report, size, "%s", installed ? "on: validates Legacy DC6 frame ownership before release"
	                                            : "off: Legacy cel release hook unavailable");
}

}  // namespace legacy_cel_cache

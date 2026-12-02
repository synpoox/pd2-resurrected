// The one image gate of every PD2R plugin (ADR 0004, #2614, #2679). plugin-common's parts::InstallAll still installs a part
// on a refused image when it is marked engine=false; ours read fixed RVAs or 93847's layouts too (the fault at 0x34b440 on
// loader 1.4.0), so on an image the configured guard refuses every part stays off and none is called. The guard accepts
// one game image and one D2RCore identity (both observed on loader 1.4.0-beta); any other loads, logs and stays off.
#pragma once

#include "build_guard.h"
#include "d2r.h"
#include "log.h"
#include "off_switch.h"
#include "parts.h"

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace image_gate {

inline constexpr uint32_t GameStamp = 0x69a774a9;
inline constexpr uint32_t CoreStamps[] = {0x6b0f6e5b};
inline const build_guard::Policy Policy {GameStamp, CoreStamps};

// True after Bind() when the configured guard accepted the image and the off list does not refuse it.
inline bool g_accepted = false;

// d2r::Bind(exeBase, Policy): returns whether the legacy fixed RVAs are usable (never under a policy, so parts without
// `uses` stay off until their addresses are ported). The word `image` in the off list refuses even an accepted image (a
// test-slot fixture for the wrong-identity control). Call after off_switch::Read.
inline auto Bind(uint64_t exeBase) noexcept -> bool {
	const bool fixedRvasOk = d2r::Bind(exeBase, Policy);
	g_accepted = d2r::ImageGuardFailure() == nullptr;
	if (g_accepted && off_switch::Off("image")) {
		g_accepted = false;
		d2r::imageBase = 0;
		plog::Info("image refused by the off list (test fixture)");
	}
	return fixedRvasOk && g_accepted;
}

// `offFile` names the plugin's off list without "-off.txt" (core-events reads core-maps-off.txt).
inline void InstallAll(parts::Part* list, size_t count, const D2RL::PluginContext* context, const char* offFile,
                       bool fixedRvasOk) noexcept {
	if (g_accepted) {
		parts::InstallAll(list, count, context, offFile, fixedRvasOk);
		return;
	}
	for (size_t i = 0; i < count; ++i) {
		std::snprintf(list[i].report, sizeof(list[i].report), "off: game image differs from the one this plugin was built for");
		plog::Info("%s %s", list[i].word, list[i].report);
	}
}

}  // namespace image_gate

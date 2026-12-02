// The one image gate of every PD2R plugin (ADR 0004, #2614). plugin-common's parts::InstallAll still installs a part on a
// refused image when its `uses` resolved or it is marked engine=false; ours read fixed RVAs or 93847's layouts too (the
// fault at 0x34b440 on loader 1.4.0), so on an image d2r::Bind() refuses every part stays off and none is called.
#pragma once

#include "d2r.h"
#include "log.h"
#include "off_switch.h"
#include "parts.h"

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdint>
#include <cstdio>

namespace image_gate {

// d2r::Bind(), made only stricter by the word `image` in the off list: a test-slot fixture that refuses a known image
// (image base 0, every part off), for the wrong-identity control. Call after off_switch::Read.
inline auto Bind(uint64_t exeBase) noexcept -> bool {
	const bool ok = d2r::Bind(exeBase);
	if (ok && off_switch::Off("image")) {
		d2r::imageBase = 0;
		plog::Info("image refused by the off list (test fixture)");
		return false;
	}
	return ok;
}

// `offFile` names the plugin's off list without "-off.txt" (core-events reads core-maps-off.txt).
inline void InstallAll(parts::Part* list, size_t count, const D2RL::PluginContext* context, const char* offFile,
                       bool imageOk) noexcept {
	if (imageOk) {
		parts::InstallAll(list, count, context, offFile, true);
		return;
	}
	for (size_t i = 0; i < count; ++i) {
		std::snprintf(list[i].report, sizeof(list[i].report), "off: game image differs from the one this plugin was built for");
		plog::Info("%s %s", list[i].word, list[i].report);
	}
}

}  // namespace image_gate

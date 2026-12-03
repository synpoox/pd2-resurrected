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
#include <cstring>
#include <iterator>

namespace image_gate {

inline constexpr uint32_t GameStamp = 0x69a774a9;
inline constexpr uint32_t CoreStamps[] = {0x6b0f6e5b};
inline const build_guard::Policy Policy {GameStamp, CoreStamps};

// The paired build cache of the 1.4.0 image (tools/loader140_cache.py, generated from the clean dump): a row with expected
// bytes per shared entry, so a configured consumer resolves from the cache (sigscan ignores rows without expected bytes
// under a coreStamp). RecordOffsets has no code to check (toolkit #395: the record offsets hold), so its row has none.
inline const sigscan::CacheRow Rows[] = {
#define R(name, rva, bytes) {&d2r::sig::name, rva, bytes},
#include "loader140_cache.inc"
#undef R
	{&d2r::sig::RecordOffsets, 0},
};
// RecordOffsets is the one entry the gate itself binds: it has a cache row and no code to scan.
inline sigscan::Entry* const GateEntries[] = {&d2r::sig::RecordOffsets};
inline const sigscan::Cache Caches[] = {{GameStamp, Rows, std::size(Rows), CoreStamps[0]}};

// True after Bind() when the configured guard accepted the image and the off list does not refuse it.
inline bool g_accepted = false;

// d2r::Bind(exeBase, Policy): returns whether the legacy fixed RVAs are usable (never under a policy, so parts without
// `uses` stay off until their addresses are ported). The word `image` in the off list refuses even an accepted image (a
// test-slot fixture for the wrong-identity control). Call after off_switch::Read.
inline auto Bind(uint64_t exeBase, const build_guard::Policy& policy = Policy) noexcept -> bool {
	const bool fixedRvasOk = d2r::Bind(exeBase, policy, Caches);
	g_accepted = d2r::ImageGuardFailure() == nullptr;
	if (g_accepted && off_switch::Off("image")) {
		g_accepted = false;
		d2r::imageBase = 0;
		plog::Info("image refused by the off list (test fixture)");
	}
	return fixedRvasOk && g_accepted;
}

// `offFile` names the plugin's off list without "-off.txt" (core-events reads core-maps-off.txt). A part is on only when it
// lists `uses` and every entry resolved; a part without `uses` (or listing pd2r::sig::NotPorted) reads fixed RVAs or 93847
// layouts that do not hold on 1.4.0 (the fault at 0x34b440), so it stays off with "not ported" until its lane ports it.
inline void InstallAll(parts::Part* list, size_t count, const D2RL::PluginContext* context, const char* offFile,
                       bool /*fixedRvasOk*/) noexcept {
	if (!g_accepted) {
		for (size_t i = 0; i < count; ++i) {
			std::snprintf(list[i].report, sizeof(list[i].report), "off: game image differs from the one this plugin was built for");
			plog::Info("%s %s", list[i].word, list[i].report);
		}
		return;
	}
	// Every part is gated by its `uses` (SkipReason checks them on an engine part), so engine is true on every row; the one
	// log line per part carries the final reason.
	for (size_t i = 0; i < count; ++i) {
		parts::Part& p = list[i];
		p.engine = true;
		p.report[0] = '\0';
		if (!parts::SkipReason(p, false, offFile, p.report, sizeof(p.report))) {
			if (p.install != nullptr) {
				p.install(context, p.report, sizeof(p.report));
			}
		} else if (std::strncmp(p.report, "off: game image differs", 23) == 0 ||
		           std::strncmp(p.report, "off: engine address NotPorted", 29) == 0) {
			std::snprintf(p.report, sizeof(p.report), "off: not ported (#2680)");
		}
		plog::Info("%s %s", p.word, p.report);
	}
}

}  // namespace image_gate

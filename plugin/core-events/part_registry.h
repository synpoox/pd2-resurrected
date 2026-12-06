// The PD2R parts registry (#943, #2873; the part type and its install and status code are plugin-common's parts.h), built
// into core-events, core-rules and core-ui (each DLL has its own): a feature registers its parts and status counters with a
// PartReg / CountersReg object; plugin.cpp installs them sorted by order, which is the install sequence the log shows.
// Orders are one sequence per DLL: a new part takes an unused number.
#pragma once

#include "parts.h"  // plugin-common: parts::Part, InstallAll, WriteStatus

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdio>
#include <span>
#include <type_traits>

using CountersFn = void (*)(char* out, size_t size) noexcept;

// A part: `word` is its one-word name for the log, the status command and the DLL's off file; `state` its optional live
// status line.
struct PartReg {
	PartReg(int order, const char* word, parts::InstallFn install, std::span<sigscan::Entry* const> uses = {},
	        parts::StateFn state = nullptr) noexcept;
	// `engine` false: the part reads no game address (SDK only), so it installs on any game image.
	PartReg(int order, const char* word, bool engine, parts::InstallFn install) noexcept;
};

// Install adapters, so a part registers its feature's install function without a wrapper.
// Reported<Install>: Install writes the part's report itself; what it returns is unused.
template <auto Install>
void Reported(const D2RL::PluginContext* context, char* report, size_t size) noexcept {
	(void)Install(context, report, size);
}
// Counted<Install, Total>: Install lists its rules in a RulesSize buffer and returns how many it installed; the report
// reads "<installed>/<total> installed: <rules>". Total is a number or a function that returns one.
template <auto Install, auto Total, size_t RulesSize = 200>
void Counted(const D2RL::PluginContext* context, char* report, size_t size) noexcept {
	char rules[RulesSize] = "";
	const int installed = Install(context, rules, sizeof(rules));
	int total = 0;
	if constexpr (std::is_invocable_v<decltype(Total)>) {
		total = Total();
	} else {
		total = Total;
	}
	std::snprintf(report, size, "%d/%d installed: %s", installed, total, rules);
}
// A status-command counters line.
struct CountersReg {
	CountersReg(int order, CountersFn fn) noexcept;
};

// The registered parts and counters, sorted by order (stable). `count` gets their number.
auto Parts(size_t* count) noexcept -> parts::Part*;
auto Counters(size_t* count) noexcept -> const CountersFn*;
// True when a registration did not fit (the registry holds 64 of each); plugin.cpp logs it.
auto RegistryOverflowed() noexcept -> bool;

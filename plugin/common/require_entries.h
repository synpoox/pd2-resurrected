// Per-install checked lookup for parts that read many entries (#2680): one call at the top of a rule or sub-installer with
// every entry it, or a helper it calls, reads at run time. A missing address turns that install off with a report that
// names it, instead of a call through null. A single-function part lists its entries in the part row's `uses` instead.
#pragma once

#include "sig.h"

#include <cstddef>
#include <cstdio>
#include <initializer_list>
#include <span>

namespace pd2r {


// True when every entry resolved; else false and `report` = "off: entry <name> <reason>".
inline auto Require(char* report, size_t size, std::initializer_list<const sigscan::Entry*> entries) noexcept -> bool {
	for (const sigscan::Entry* e : entries) {
		if (e == nullptr || e->state != sigscan::State::Ok) {
			std::snprintf(report, size, "off: entry %s %s", e != nullptr ? e->name : "(null)",
			              sigscan::StateText(e != nullptr ? e->state : sigscan::State::Unresolved));
			return false;
		}
	}
	return true;
}

}  // namespace pd2r

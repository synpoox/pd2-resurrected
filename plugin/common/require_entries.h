// Per-install checked lookup for parts that read many entries (#2680): one call at the top of a rule or sub-installer with
// every entry it, or a helper it calls, reads at run time. A missing address turns that install off with a report that
// names it, instead of a call through null. A single-function part lists its entries in the part row's `uses` instead.
// tools/check_engine_uses.py reads both the row's `...Uses[]` array and this list as the declaration of the entries a file uses.
#pragma once

#include "sig.h"

#include <cstddef>
#include <cstdio>
#include <initializer_list>
#include <span>

namespace pd2r {

namespace sig {
// An entry that never resolves (nobody passes it to sigscan::Resolve): a part whose `uses` lists it stays off with the
// report "off: not ported (#2680)" (image_gate::InstallAll). A lane turns its parts on by removing it from their `uses`.
inline sigscan::Entry NotPorted {"NotPorted", "pd2r", sigscan::Kind::Code, 0, 0, ""};
// A part row that is not ported: `{"word", true, Install, nullptr, pd2r::NotPortedUses}`
inline sigscan::Entry* const NotPortedUsesArray[] = {&NotPorted};
}  // namespace sig
inline const std::span<sigscan::Entry* const> NotPortedUses {sig::NotPortedUsesArray};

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

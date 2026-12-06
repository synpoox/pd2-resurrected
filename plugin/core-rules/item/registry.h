// Self-registering item rules of plugin/core-rules/item/*.cpp (#2868): the items part's counterpart of skill/registry.h.
// New item rule: in its item/<file>.cpp define `static void Install<Rule>(const D2RL::PluginContext* context,
// pd2r::ItemReport& rule) noexcept`, which calls rule(ok, name[, fail]) once per report entry, and end the file with
// `PD2R_ITEM_RULE(Install<Rule>, <order>)` (a unique order, e.g. the next free multiple of 10). InstallItemRules runs the
// list sorted by (order, name) after its shared setup, inside the items part and under its switch.
// Steps that only work together (a hook and its partner) stay one entry, so a failed first step can skip the second.
#pragma once

#include <D2RLPlugin/api.h>

#include <cstddef>
#include <cstdio>
#include <vector>

namespace pd2r {

// The items part's report: one "name" or "name<fail>" entry per rule() call, joined by "; ". ItemRuleCount is `total`.
struct ItemReport {
	char* text;
	size_t size;
	size_t used = 0;
	int installed = 0;
	int total = 0;
	void operator()(bool ok, const char* name, const char* fail = " FAILED (bytes differ)") noexcept {
		installed += ok ? 1 : 0;
		++total;
		if (used < size) {
			const int n = std::snprintf(text + used, size - used, "%s%s%s", used ? "; " : "", name, ok ? "" : fail);
			used += n > 0 ? static_cast<size_t>(n) : 0;
		}
	}
};

using ItemRuleFn = void (*)(const D2RL::PluginContext*, ItemReport&) noexcept;

struct ItemRuleEntry {
	const char* name;
	int order;
	ItemRuleFn install;
};

// Function-local static: the registrars run during static init, in any order across files.
inline auto ItemRules() noexcept -> std::vector<ItemRuleEntry>& {
	static std::vector<ItemRuleEntry> rules;
	return rules;
}

struct ItemRuleRegistrar {
	ItemRuleRegistrar(const char* name, int order, ItemRuleFn install) noexcept {
		ItemRules().push_back({name, order, install});
	}
};

}  // namespace pd2r

// Bottom of an item rule file, after its Install function.
#define PD2R_ITEM_RULE(fn, order) \
	namespace { \
	const pd2r::ItemRuleRegistrar pd2rItemRule_##fn {#fn, order, &fn}; \
	}

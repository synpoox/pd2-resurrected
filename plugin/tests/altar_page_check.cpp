// The altar page registers without the altar part (#2667): RegisterAltarPage is SDK only, so a plugin context with an
// inventory service double is all it needs. No game.
#include "altar_page.h"

#include <cstdio>
#include <cstring>

namespace inv = D2RL::Inventory;

namespace {

int g_registered = 0, g_policies = 0;
char g_id[64] = "";

auto __cdecl Register(const D2RL::PluginContext*, const inv::PlayerPageRegistration* r, inv::PageRegistrationHandle* h) noexcept -> inv::Result {
	++g_registered;
	std::snprintf(g_id, sizeof(g_id), "%s", r->logicalId);
	*h = 7;
	return inv::Result::Success;
}
auto __cdecl Configure(const D2RL::PluginContext*, inv::PageRegistrationHandle, const inv::PlayerPageConfiguration*) noexcept -> inv::Result {
	return inv::Result::Success;
}
auto __cdecl Policy(const D2RL::PluginContext*, const inv::PlayerPageItemPolicy* p) noexcept -> inv::Result {
	g_policies += p->page == 7 && p->callback != nullptr ? 1 : 0;
	return inv::Result::Success;
}

D2RL::InventoryService g_service {};

auto __cdecl Query(const D2RL::PluginContext*, D2RL::ServiceId id, uint32_t, const void** out) noexcept -> D2RL::ServiceQueryResult {
	if (id != D2RL::InventoryService::Id) return D2RL::ServiceQueryResult::Unavailable;
	*out = &g_service;
	return D2RL::ServiceQueryResult::Success;
}

}  // namespace

int main() {
	g_service.serviceSize = D2RL::InventoryServiceSize;
	g_service.serviceVersion = D2RL::InventoryService::AbiVersion;
	g_service.registerPlayerPage = Register;
	g_service.configurePlayerPage = Configure;
	g_service.configurePlayerPageItemPolicy = Policy;
	D2RL::PluginApi api {};
	api.apiSize = D2RL::PluginApiSize;
	api.queryService = Query;
	const D2RL::PluginContext context {.contextSize = D2RL::PluginContextSize, .api = &api};
	int fail = 0;
	const auto check = [&](const char* name, bool ok) { std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name); fail += ok ? 0 : 1; };

	// The part is off by construction: only RegisterAltarPage runs, never InstallAltarPanel.
	check("the page registers", RegisterAltarPage(&context) && g_registered == 1 && AltarPage() == 7);
	check("under the saved page id", std::strcmp(g_id, "sacrifice-altar") == 0);
	check("its item policy is set", g_policies == 1);
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

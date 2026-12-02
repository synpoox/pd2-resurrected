#include "altar_page.h"

#include "log.h"

namespace inv = D2RL::Inventory;

namespace {

inv::PageRegistrationHandle g_page = inv::InvalidHandle;

auto OnItemPolicy(const D2RL::PluginContext*, const inv::ItemPolicyRequest* request, void*) noexcept -> inv::ItemPolicyDecision {
	if (inv::ItemPolicyRequestMatchesType(request, inv::MakeItemTypeFourCC("amul"))) {
		return inv::ItemPolicyDecision::Allow;
	}
	return request->reason == inv::ItemPlacementReason::SavedItemRestore ? inv::ItemPolicyDecision::RemoveOnly
	                                                                      : inv::ItemPolicyDecision::Reject;
}

}  // namespace

auto RegisterAltarPage(const D2RL::PluginContext* context) noexcept -> bool {
	const D2RL::InventoryService* service = nullptr;
	if (context->QueryService(&service) != D2RL::ServiceQueryResult::Success ||
	    !D2RL::HasInventoryServiceField(service, D2RL::InventoryServiceRequiredSize)) {
		plog::Info("altar page: the SDK inventory service is missing");
		return false;
	}
	const inv::PlayerPageRegistration registration {.structSize = inv::PlayerPageRegistrationSize, .flags = 0, .logicalId = AltarPageId};
	const inv::PlayerPageConfiguration size {.structSize = inv::PlayerPageConfigurationSize, .flags = 0, .width = 1, .height = 1};
	inv::PageRegistrationHandle page = inv::InvalidHandle;
	if (service->registerPlayerPage(context, &registration, &page) != inv::Result::Success ||
	    service->configurePlayerPage(context, page, &size) != inv::Result::Success) {
		plog::Info("altar page: the page was refused");
		return false;
	}
	const inv::PlayerPageItemPolicy policy {.structSize = inv::PlayerPageItemPolicySize, .page = page, .callback = OnItemPolicy};
	if (service->configurePlayerPageItemPolicy(context, &policy) != inv::Result::Success) {
		plog::Info("altar page: the item policy was refused");
		return false;
	}
	g_page = page;
	return true;
}

auto AltarPage() noexcept -> inv::PageRegistrationHandle {
	return g_page;
}

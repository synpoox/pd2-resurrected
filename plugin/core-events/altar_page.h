// The Sacrifice Altar's custom inventory page (#2667). SDK only, no engine address: core-events registers it whenever it
// loads, even with the altar part off, so a saved amulet on the page is never dropped for a missing page provider.
#pragma once

#include <D2RLPlugin/api.h>
#include <D2RLPlugin/inventory.h>

// Never change PageId: saved characters key the page's items by it.
inline constexpr char AltarPageId[] = "sacrifice-altar";

// Registers the page, its size and its item policy. False when the inventory service is missing or refuses.
auto RegisterAltarPage(const D2RL::PluginContext* context) noexcept -> bool;
// The registered page, or InvalidHandle.
auto AltarPage() noexcept -> D2RL::Inventory::PageRegistrationHandle;

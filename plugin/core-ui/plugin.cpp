// core-ui: PD2's client-side engine features no companion covers, for PD2 Resurrected. Client-only (not Shared: a UI
// change must never force host and client to match) and NativeHooks; a mod-scoped plugin in <game>\mods\<mod>\d2rloader\plugins
// (ADR 0004, #1180). On a game image other than the one in rvas_*.h it loads, logs the stamp and leaves every part off.
//
// Parts, by their word for the log, the status command and core-ui-off.txt (<game>\mods\<mod>\d2rloader\config\core-ui-off.txt):
//   (pictures: retired on loader 1.4, which keeps 4-character item codes in items.json keys and `cheat spawn` itself)
//   split     PD2's stack split: Ctrl+left-click with a stack held puts one item down (#316)
//   padbinds  pad chords on an item: LB + RB + A sends a whole stack to the Cube (#1472)
//   quantity  PD2's Show Item Quantity: each stack in an open grid shows its quantity on its picture (#359)
//   palette   legacy graphics: a level entered without a load screen draws in its own palette (#296)
//   lock      PD2's Lock Inventory: the inventory padlock locks the player's and the mercenary's body slots (#1578)
//   affinity  stash affinity: quick-moved maps, bossing and map materials go to their reserved shared stash pages (#1553)
//   tabs      stash tabs: a second tab row with the Maps tab (tiers, bases, the cube) and the Bossing tab (#1553)
//   monsters  PD2 Monsters Remaining: the level hostile monsters left, in the zone info (#1534)
//   menunames gold shop confirmation names without inline color markers (#2249)
//   corrupt   corruption markers: the lines a corruption added or changed are red (#2070)
//   hotkeys   PD2 inventory hotkeys: Ctrl, Shift and Ctrl+Shift right click drop, stash and Cube, Shift+left click identifies; configurable (#1567)
//   descdam   PD2 character screen skill damage lines: descdam 11, 13, 15, 25 and 26 print PD2's line (#2005)
//   automap   the 2.5D test level 170 draws its walls on the minimap; the Pandemonium Fortress keeps D2R's (#2346)
//             and PD2's map level types 36+ draw their automap from core-ui's automap.txt (#2370)
#include <D2RLPlugin/api.h>

#include "corruption_marks.h"
#include "crash_guard.h"
#include "descdam_lines.h"
#include "inventory_lock.h"
#include "pd2_engine.h"
#include "require_entries.h"
#include "item_quantity.h"
#include "legacy_cel_cache.h"
#include "legacy_point_buttons.h"
#include "level_automap.h"
#include "level_palette.h"
#include "image_gate.h"
#include "log.h"
#include "pad_binds.h"
#include "hotkeys.h"
#include "monsters_remaining.h"
#include "menu_names.h"
#include "off_switch.h"
#include "parts.h"
#include "stack_split.h"
#include "stash_affinity.h"
#include "stash_tabs.h"

#include <cstdio>
#include <cstring>
#include <iterator>

#ifndef MODKIT_PLUGIN_NAME
#define MODKIT_PLUGIN_NAME "core-ui"
#endif
#ifndef MODKIT_PLUGIN_VERSION
#define MODKIT_PLUGIN_VERSION "0.4.1"
#endif

namespace {

constexpr const char* PluginName = MODKIT_PLUGIN_NAME;
constexpr const char* PluginVersion = MODKIT_PLUGIN_VERSION;

const D2RL::PluginContext* g_context = nullptr;
char g_selfPath[520] = "?";

// quantity and palette are native hooks (the SDK cannot place or draw them on D2RLoader 1.3.1, #359): they need
// the known image. split is SDK only (no RVA), so it runs on any game image.
parts::Part g_parts[] = {
	{"split", false, stack_split::Install},
	{"padbinds", false, pad_binds::Install},
	{"hotkeys", false, hotkeys::Install},
	{"quantity", true, item_quantity::Install},
	{"tabtips", false, item_quantity::InstallTabTooltip},
	{"palette", true, level_palette::Install},
	{"lock", false, inventory_lock::Install},
	{"affinity", false, stash_affinity::Install},
	{"tabs", false, stash_tabs::Install},
	{"monsters", false, monsters_remaining::Install},
	{"corrupt", true, corruption_marks::Install},
	{"menunames", true, menu_names::Install},
	{"descdam", true, descdam_lines::Install, nullptr, descdam_lines::Uses},
	{"automap", true, level_automap::Install},
	{"legacy-points", true, legacy_point_buttons::Install},
	{"legacy-cel-cleanup", true, legacy_cel_cache::Install},
};

constexpr D2RL::PluginInfo Info {
	.infoSize    = D2RL::PluginInfoSize,
	.abiVersion  = D2RL_PLUGIN_ABI_VERSION,
	.id          = MODKIT_PLUGIN_NAME,
	.name        = "PD2 Resurrected Core UI",
	.version     = MODKIT_PLUGIN_VERSION,
	.author      = "Synpoo",
	.description = "Project Diablo II client features (HD pictures of its 4-character item codes, its stack split, its item quantity display, legacy level palettes) for PD2 Resurrected.",
	.flags       = D2RL::PluginFlags::Client | D2RL::PluginFlags::NativeHooks,
};

auto StatusCommand(D2R::Game::Client* client, const D2RL::ConsoleCommandContext* command, void* userData) noexcept
	-> D2RL::ConsoleCommandResult {
	(void)client;
	(void)userData;
	if (command == nullptr || command->plugin == nullptr || g_context == nullptr) {
		return D2RL::ConsoleCommandResult::Failed;
	}
	char line[600];
	const char* args = command->args;
	while (args != nullptr && *args == ' ') {
		++args;
	}
	if (args != nullptr && std::strncmp(args, "stash", 5) == 0 && (args[5] == ' ' || args[5] == '\0')) {
		args += args[5] == ' ' ? 6 : 5;
		while (*args == ' ') {
			++args;
		}
		const bool ok = stash_tabs::Console(args, line, sizeof(line));
		command->plugin->WriteConsoleMessage(line);
		plog::Info("%s", line);
		return ok ? D2RL::ConsoleCommandResult::Handled : D2RL::ConsoleCommandResult::Failed;
	}
	char image[200];
	build_guard::Describe(image, sizeof(image), build_guard::ImageStamp(static_cast<uintptr_t>(g_context->exeBase)), D2RL::GetBuildVersion(g_context), image_gate::Policy);
	std::snprintf(line, sizeof(line), "%s %s | %s | mod %s | file %s", PluginName, PluginVersion, image,
	              g_context->activeMod != nullptr ? g_context->activeMod : "?", g_selfPath);
	command->plugin->WriteConsoleMessage(line);
	if (off_switch::Words()[0] != '\0') {
		std::snprintf(line, sizeof(line), "off-file: %s", off_switch::Words());
		command->plugin->WriteConsoleMessage(line);
	}
	parts::WriteStatus(g_parts, std::size(g_parts), command);
	stack_split::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	item_quantity::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	level_palette::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	inventory_lock::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	stash_affinity::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	stash_tabs::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	monsters_remaining::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	corruption_marks::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	descdam_lines::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	level_automap::Counters(line, sizeof(line));
	command->plugin->WriteConsoleMessage(line);
	plog::Info("%s", line);
	return D2RL::ConsoleCommandResult::Handled;
}

}  // namespace

D2RL_PLUGIN_EXPORT auto D2RLoaderGetPluginInfo() noexcept -> const D2RL::PluginInfo* {
	return &Info;
}

D2RL_PLUGIN_EXPORT auto D2RLoaderLoadPlugin(const D2RL::PluginContext* context) noexcept -> bool {
	if (context == nullptr) {
		return false;
	}
	g_context = context;
	plog::Init(context, PluginName);
	crash_guard::Install(PluginVersion, context->exeBase);
	if (D2RL::GetPluginPath(context) != nullptr) {
		std::snprintf(g_selfPath, sizeof(g_selfPath), "%ls", D2RL::GetPluginPath(context));
	}
	char image[200];
	build_guard::Describe(image, sizeof(image), build_guard::ImageStamp(static_cast<uintptr_t>(context->exeBase)), D2RL::GetBuildVersion(context), image_gate::Policy);
	plog::Info("%s loaded (mod %s, %s, file %s)", PluginVersion, context->activeMod != nullptr ? context->activeMod : "?",
	           image, g_selfPath);
	off_switch::Read(context->pluginConfigPath);
	if (off_switch::Words()[0] != '\0') {
		plog::Info("%s-off.txt leaves out: %s", PluginName, off_switch::Words());
	}
	image_gate::InstallAll(g_parts, std::size(g_parts), context, PluginName, image_gate::Bind(context->exeBase));
	return context->RegisterConsoleCommand(PluginName, StatusCommand, "PD2 Resurrected Core UI: its parts and counters.");
}

D2RL_PLUGIN_EXPORT void D2RLoaderUnloadPlugin() noexcept {
	crash_guard::Remove();
	g_context = nullptr;
}

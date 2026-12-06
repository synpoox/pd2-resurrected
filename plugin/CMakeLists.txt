# PD2 Resurrected's D2RLoader plugins (ADR 0004): one project, d2rAI-toolkit's plugin_common static library plus our
# engine facts (common/pd2_engine.h) in each plugin DLL. Target: D2R 3.3 build 93847 + D2RLoader 1.3.1, PluginSDK from the toolkit.
#
# Build:  powershell -ExecutionPolicy Bypass -File build.ps1   (the toolkit's plugin-template build.ps1, see there)
# Output: build/Release/core-rules.dll, core-events.dll and core-ui.dll -> tools/install.ps1 copies them to <game>/d2rloader/plugins/.
cmake_minimum_required(VERSION 3.29)
project(pd2_resurrected_plugins LANGUAGES C CXX RC)

function(core_options target)
	if(MSVC)
		target_compile_options(${target} PRIVATE $<$<COMPILE_LANGUAGE:CXX>:/W4 /permissive- /EHsc /utf-8>)
		set_property(TARGET ${target} PROPERTY MSVC_RUNTIME_LIBRARY "MultiThreaded")  # static CRT: no VC++ runtime
	endif()
endfunction()

# Shared code: d2rAI-toolkit's plugin_common (log, off switch, crash and image guards, d2r::api, shared RVAs), plus
# our own engine facts in common/pd2_engine.h. The toolkit comes from its finder (docs/toolkit-finder.md there):
# D2R_TOOLKIT, else a walk up from here (so worktrees find it), checked against ../toolkit.version. plugin_common
# also adds the PluginSDK from the toolkit's third_party/PluginSDK.
if(D2R_TOOLKIT)  # -DD2R_TOOLKIT=<checkout> works as the environment variable does
	set(ENV{D2R_TOOLKIT} "${D2R_TOOLKIT}")
endif()
if(DEFINED ENV{D2R_TOOLKIT})
	list(APPEND CMAKE_MODULE_PATH "$ENV{D2R_TOOLKIT}/cmake")
else()
	set(_d "${CMAKE_CURRENT_SOURCE_DIR}")
	while(NOT EXISTS "${_d}/d2rAI-toolkit/cmake/FindD2rToolkit.cmake")
		get_filename_component(_p "${_d}" DIRECTORY)
		if(_p STREQUAL _d)
			message(FATAL_ERROR "d2rAI-toolkit not found beside any parent folder: set D2R_TOOLKIT")
		endif()
		set(_d "${_p}")
	endwhile()
	list(APPEND CMAKE_MODULE_PATH "${_d}/d2rAI-toolkit/cmake")
endif()
# build.ps1 passes the template's variables; this project sets each plugin's own id, version and mod in modkit_add_plugin
set(_modkit_template_vars "${MODKIT_PLUGIN_NAME}${MODKIT_MOD_NAME}${MODKIT_SOUND_ROWS}${MODKIT_TOOLKIT_DIR}")
find_package(D2rToolkit REQUIRED)  # sets D2R_TOOLKIT_DIR; a toolkit.version mismatch is a warning (fatal when D2R_TOOLKIT_STRICT=1)
add_subdirectory("${D2R_TOOLKIT_DIR}/shared/plugin-common" plugin-common)
message(STATUS "plugin_common from ${D2R_TOOLKIT_DIR}")
include(ModkitPlugin)  # modkit_add_plugin(): one plugin DLL per call, linked to plugin_common, /W4, static CRT

add_library(core_common INTERFACE)
target_include_directories(core_common INTERFACE common)
target_link_libraries(core_common INTERFACE plugin_common)

# SQLite is part of core-rules.dll. Only a build needs the pinned source archive.
include(FetchContent)
FetchContent_Declare(sqlite
    URL https://www.sqlite.org/2026/sqlite-amalgamation-3540100.zip
    URL_HASH SHA256=0a9c8e34352dad46006aa82836d5383bff9dc6bc9ce5a60553c05aa30e6ad1f9)
FetchContent_MakeAvailable(sqlite)
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS common/player_identity.sql common/lan_progress.sql common/character_time.sql common/account_stats.sql)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/common/player_identity.sql" PLAYER_IDENTITY_SQL)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/common/lan_progress.sql" LAN_PROGRESS_SQL)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/common/character_time.sql" CHARACTER_TIME_SQL)
file(READ "${CMAKE_CURRENT_SOURCE_DIR}/common/account_stats.sql" ACCOUNT_STATS_SQL)
configure_file(common/player_identity_sql.h.in player_identity_sql.h @ONLY)
add_library(player_store STATIC common/player_store.cpp "${sqlite_SOURCE_DIR}/sqlite3.c")
target_include_directories(player_store PUBLIC common PRIVATE "${sqlite_SOURCE_DIR}" "${CMAKE_CURRENT_BINARY_DIR}")
target_compile_features(player_store PUBLIC cxx_std_20)
target_compile_definitions(player_store PRIVATE SQLITE_OMIT_LOAD_EXTENSION SQLITE_DQS=0)
core_options(player_store)
if(MSVC)
    # Match the toolkit's reproducible object flags for both the C amalgamation and its C++ wrapper.
    target_compile_options(player_store PRIVATE /Brepro)
    foreach(_root "${CMAKE_CURRENT_SOURCE_DIR}" "${sqlite_SOURCE_DIR}")
        file(TO_NATIVE_PATH "${_root}" _root)
        target_compile_options(player_store PRIVATE "/d1trimfile:${_root}")
    endforeach()
endif()

# Bump with every release: Shared plugins must match between host and client.
set(CORE_RULES_VERSION "0.4.0")
modkit_add_plugin(core-rules VERSION "${CORE_RULES_VERSION}" SOURCES
	"${D2R_TOOLKIT_DIR}/plugin-template/src/skill_router.cpp"  # the toolkit's router: slot 190 dispatches this mod's skill routes
	core-events/arena_spots.cpp  # Royal Fire's ring centre reads the arena's centre spot (#962)
	core-rules/plugin.rc  # ABI manifest resource: D2RLoader rejects a plugin DLL without it
)
# The per-encounter placement data (#947), one file per encounter: built into every plugin that reads placements.h.
# Every skill/<rule>.cpp registers itself (skill/registry.h): no list to edit (#2060). Sources go straight into the DLL, so no object file is dropped.
file(GLOB CORE_RULE_SOURCES CONFIGURE_DEPENDS core-rules/skill/*.cpp)
target_sources(plugin_core_rules PRIVATE ${CORE_RULE_SOURCES})
file(GLOB CORE_PLACEMENT_SOURCES CONFIGURE_DEPENDS placements/*.cpp)
target_sources(plugin_core_rules PRIVATE ${CORE_PLACEMENT_SOURCES})
target_include_directories(plugin_core_rules PRIVATE "${D2R_TOOLKIT_DIR}/plugin-template/src")
# Sorted as file(GLOB core-rules/*.cpp core-rules/item/*.cpp core-rules/missile/*.cpp) returns them (#2865): keep the order.
target_sources(plugin_core_rules PRIVATE
	core-rules/almanac.cpp
	core-rules/boss_aura.cpp
	core-rules/buy_stacks.cpp
	core-rules/character_time.cpp
	core-rules/chat_commands.cpp
	core-rules/cube_rules.cpp
	core-rules/cube_stacks.cpp
	core-rules/item/books.cpp
	core-rules/item/charms.cpp
	core-rules/item/crafted_level_req.cpp
	core-rules/item/crushing_blow.cpp
	core-rules/item/curses.cpp
	core-rules/item/dye_tint.cpp
	core-rules/item/equip.cpp
	core-rules/item/map_items.cpp
	core-rules/item/ormus.cpp
	core-rules/item/patches.cpp
	core-rules/item/replenish.cpp
	core-rules/item/strikes.cpp
	core-rules/item/thunk_hooks.cpp
	core-rules/item_prices.cpp
	core-rules/item_rules.cpp
	core-rules/lan_identity.cpp
	core-rules/lan_progress.cpp
	core-rules/lod_records.cpp
	core-rules/loot_rules.cpp
	core-rules/merc_ai.cpp
	core-rules/merc_rules.cpp
	core-rules/missile/amazon.cpp
	core-rules/missile/bounce.cpp
	core-rules/missile/client_hits.cpp
	core-rules/missile/fragments.cpp
	core-rules/missile/hit_effects.cpp
	core-rules/missile/holy_bolt.cpp
	core-rules/missile/hydra_fireball.cpp
	core-rules/missile/potions.cpp
	core-rules/missile/return_missiles.cpp
	core-rules/missile/summons.cpp
	core-rules/missile_functions.cpp
	core-rules/player_persistence.cpp
	core-rules/plugin.cpp
	core-rules/set_home.cpp
	core-rules/shrine_rules.cpp
	core-rules/skill_functions.cpp
	core-rules/socket_rules.cpp
	core-rules/stash_stacks.cpp
	core-rules/summon_ai.cpp
)
target_link_libraries(plugin_core_rules PRIVATE core_common player_store bcrypt iphlpapi ws2_32 advapi32)

set(CORE_EVENTS_VERSION "0.4.0")
modkit_add_plugin(core-events VERSION "${CORE_EVENTS_VERSION}" SOURCES
	core-events/plugin.rc
)
# Feature folders (maps/, ubers/, generic/) register their parts from there (#943): new files there need no edit here.
file(GLOB CORE_EVENTS_FOLDER_SOURCES CONFIGURE_DEPENDS core-events/maps/*.cpp core-events/ubers/*.cpp core-events/generic/*.cpp)
target_sources(plugin_core_events PRIVATE ${CORE_EVENTS_FOLDER_SOURCES})
target_sources(plugin_core_events PRIVATE ${CORE_PLACEMENT_SOURCES})
target_include_directories(plugin_core_events PRIVATE core-events)
# Sorted as file(GLOB core-events/*.cpp) returns them (#2865): keep the order.
target_sources(plugin_core_events PRIVATE
	core-events/ai_hooks.cpp
	core-events/altar_page.cpp
	core-events/altar_panel.cpp
	core-events/arena_spots.cpp
	core-events/corruption_roll.cpp
	core-events/cube_ops.cpp
	core-events/dclone_ai.cpp
	core-events/event_portals.cpp
	core-events/guardian_ai.cpp
	core-events/horazon.cpp
	core-events/key_drops.cpp
	core-events/level_fx.cpp
	core-events/lucion.cpp
	core-events/lucion_ai.cpp
	core-events/lucion_chests.cpp
	core-events/map_events.cpp
	core-events/map_open.cpp
	core-events/max_level_aura.cpp
	core-events/nihlathak_ai.cpp
	core-events/open_gate.cpp
	core-events/part_registry.cpp
	core-events/parts_shared.cpp
	core-events/plugin.cpp
	core-events/prime_minions.cpp
	core-events/quantity_drops.cpp
	core-events/rathma.cpp
	core-events/rathma_ai.cpp
	core-events/rathma_life.cpp
	core-events/tc_roll.cpp
	core-events/test_item.cpp
	core-events/test_kill.cpp
	core-events/treasure_fallen.cpp
	core-events/uber_deaths.cpp
	core-events/uber_drops.cpp
	core-events/uber_entry.cpp
	core-events/uber_scaling.cpp
	core-events/uber_tristram.cpp
)
target_link_libraries(plugin_core_events PRIVATE core_common)

# Client-only: not Shared, so its version need not match between host and client.
set(CORE_UI_VERSION "0.4.0")
modkit_add_plugin(core-ui VERSION "${CORE_UI_VERSION}" SOURCES
	core-ui/plugin.rc
)
# Sorted as file(GLOB core-ui/*.cpp core-ui/stash_affinity_parts/*.cpp) returns them (#2865): keep the order.
target_sources(plugin_core_ui PRIVATE
	core-ui/controller_split.cpp
	core-ui/corruption_marks.cpp
	core-ui/descdam_lines.cpp
	core-ui/hotkeys.cpp
	core-ui/inventory_lock.cpp
	core-ui/item_quantity.cpp
	core-ui/legacy_cel_cache.cpp
	core-ui/legacy_point_buttons.cpp
	core-ui/level_automap.cpp
	core-ui/menu_names.cpp
	core-ui/monsters_remaining.cpp
	core-ui/pad_binds.cpp
	core-ui/plugin.cpp
	core-ui/stack_split.cpp
	core-ui/stash_affinity.cpp
	core-ui/stash_affinity_parts/cells.cpp
	core-ui/stash_affinity_parts/routing.cpp
	core-ui/stash_affinity_parts/stacking.cpp
	core-ui/stash_affinity_parts/watch.cpp
	core-ui/stash_tabs.cpp
)
target_link_libraries(plugin_core_ui PRIVATE core_common xinput)

# The settings host Pyre-Flies' companions look for (#2237): SDK only, client-only. Its id is the provider id they acquire.
set(SETTINGS_HOST_VERSION "0.4.0")
modkit_add_plugin(aa-settings-host VERSION "${SETTINGS_HOST_VERSION}" SOURCES
	settings-host/plugin.cpp
	settings-host/plugin.rc
)
target_link_libraries(plugin_aa_settings_host PRIVATE core_common)

# Host self-check of common/event_link.h (#944): not shipped, not in `all`.
add_executable(event_link_check EXCLUDE_FROM_ALL tests/event_link_check.cpp)
target_include_directories(event_link_check PRIVATE common)
target_compile_features(event_link_check PRIVATE cxx_std_20)
core_options(event_link_check)
add_executable(event_roll_check EXCLUDE_FROM_ALL tests/event_roll_check.cpp)
target_include_directories(event_roll_check PRIVATE common)
target_compile_features(event_roll_check PRIVATE cxx_std_20)
core_options(event_roll_check)
# Multiple Shot's missile line (#1056), same pattern: plugin/common/line_spread.h has no engine types.
add_executable(line_spread_check EXCLUDE_FROM_ALL tests/line_spread_check.cpp)
target_include_directories(line_spread_check PRIVATE common)
target_compile_features(line_spread_check PRIVATE cxx_std_20)
core_options(line_spread_check)
# The stash tabs' add_shared_tabs rewrite (#1808): plugin/common/stash_toml.h has no engine types.
add_executable(stash_toml_check EXCLUDE_FROM_ALL tests/stash_toml_check.cpp)
target_include_directories(stash_toml_check PRIVATE common)
target_compile_features(stash_toml_check PRIVATE cxx_std_20)
core_options(stash_toml_check)
# The model records merge (#2732): plugin/common/lod_records.h has no engine types.
add_executable(lod_records_check EXCLUDE_FROM_ALL tests/lod_records_check.cpp)
target_include_directories(lod_records_check PRIVATE common)
target_compile_features(lod_records_check PRIVATE cxx_std_20)
core_options(lod_records_check)
# Rathma's clone split (#645): plugin/common/rathma_split.h has no engine types.
add_executable(rathma_split_check EXCLUDE_FROM_ALL tests/rathma_split_check.cpp)
target_include_directories(rathma_split_check PRIVATE common)
target_compile_features(rathma_split_check PRIVATE cxx_std_20)
core_options(rathma_split_check)

# Native maps' spell 16 open (#2360): core-events/maps/native_open.h has no engine types.
add_executable(native_open_check EXCLUDE_FROM_ALL tests/native_open_check.cpp)
target_include_directories(native_open_check PRIVATE core-events)
target_compile_features(native_open_check PRIVATE cxx_std_20)
core_options(native_open_check)

# Native maps' stat route table (#2361): core-events/maps/native_stats.h's table has no engine types.
add_executable(native_stats_check EXCLUDE_FROM_ALL tests/native_stats_check.cpp)
target_include_directories(native_stats_check PRIVATE core-events)
target_compile_features(native_stats_check PRIVATE cxx_std_20)
core_options(native_stats_check)

# Native maps' area tables (#2363): core-events/maps/native_area.h's tables have no engine types.
add_executable(native_area_check EXCLUDE_FROM_ALL tests/native_area_check.cpp)
target_include_directories(native_area_check PRIVATE core-events)
target_compile_features(native_area_check PRIVATE cxx_std_20)
core_options(native_area_check)

# Map stacking's stat compare (#1326): plugin/common/map_stack.h has no engine types.
add_executable(map_stack_check EXCLUDE_FROM_ALL tests/map_stack_check.cpp)
target_include_directories(map_stack_check PRIVATE common)
target_compile_features(map_stack_check PRIVATE cxx_std_20)
core_options(map_stack_check)

# Invaders' legacy art path redirect (#1215): plugin/common/invader_art_path.h has no engine types.
add_executable(invader_art_check EXCLUDE_FROM_ALL tests/invader_art_check.cpp)
target_include_directories(invader_art_check PRIVATE common)
target_compile_features(invader_art_check PRIVATE cxx_std_20)
core_options(invader_art_check)

add_executable(test_cmd_check EXCLUDE_FROM_ALL tests/test_cmd_check.cpp)
target_include_directories(test_cmd_check PRIVATE common)
target_compile_features(test_cmd_check PRIVATE cxx_std_20)
core_options(test_cmd_check)

# The inventory hotkeys' stash rule (#2619): plugin/common/hotkey_gate.h has no engine types.
add_executable(hotkey_gate_check EXCLUDE_FROM_ALL tests/hotkey_gate_check.cpp)
target_include_directories(hotkey_gate_check PRIVATE common)
target_compile_features(hotkey_gate_check PRIVATE cxx_std_20)
core_options(hotkey_gate_check)
# Controller QoL modifier setting (#1442): plugin/common/pad_modifier.h has no engine types.
add_executable(pad_modifier_check EXCLUDE_FROM_ALL tests/pad_modifier_check.cpp)
target_include_directories(pad_modifier_check PRIVATE common)
target_compile_features(pad_modifier_check PRIVATE cxx_std_20)
core_options(pad_modifier_check)

# RotW stash tabs take PD2 stacks whole (#1537): plugin/common/stash_stack.h has no engine types.
add_executable(stash_stack_check EXCLUDE_FROM_ALL tests/stash_stack_check.cpp)
target_include_directories(stash_stack_check PRIVATE common)
target_compile_features(stash_stack_check PRIVATE cxx_std_20)
core_options(stash_stack_check)

# Charm-row relay stubs for loader 1.4 (#2694): plugin/common/charm_relay.h has no engine types.
add_executable(charm_relay_check EXCLUDE_FROM_ALL tests/charm_relay_check.cpp)
target_include_directories(charm_relay_check PRIVATE common)
target_compile_features(charm_relay_check PRIVATE cxx_std_20)
core_options(charm_relay_check)

add_executable(socket_stack_check EXCLUDE_FROM_ALL tests/socket_stack_check.cpp)
target_include_directories(socket_stack_check PRIVATE common)
target_compile_features(socket_stack_check PRIVATE cxx_std_20)
core_options(socket_stack_check)

# Log-once guard (#2094): plugin/common/log_once.h has no engine types.
add_executable(log_once_check EXCLUDE_FROM_ALL tests/log_once_check.cpp)
target_include_directories(log_once_check PRIVATE common)
target_compile_features(log_once_check PRIVATE cxx_std_20)
core_options(log_once_check)
add_executable(set_home_check EXCLUDE_FROM_ALL tests/set_home_check.cpp)
target_include_directories(set_home_check PRIVATE common)
target_compile_features(set_home_check PRIVATE cxx_std_20)
core_options(set_home_check)
add_executable(player_store_check EXCLUDE_FROM_ALL tests/player_store_check.cpp)
target_include_directories(player_store_check PRIVATE "${sqlite_SOURCE_DIR}")
target_link_libraries(player_store_check PRIVATE player_store)
core_options(player_store_check)

# Corruption markers (#2070): plugin/common/corruption_lines.h has no engine types.
add_executable(corruption_lines_check EXCLUDE_FROM_ALL tests/corruption_lines_check.cpp)
target_include_directories(corruption_lines_check PRIVATE common)
target_compile_features(corruption_lines_check PRIVATE cxx_std_20)
core_options(corruption_lines_check)

# Monsters remaining (#1534): plugin/common/monster_count.h has no engine types.
add_executable(monster_count_check EXCLUDE_FROM_ALL tests/monster_count_check.cpp)
target_include_directories(monster_count_check PRIVATE common)
target_compile_features(monster_count_check PRIVATE cxx_std_20)
core_options(monster_count_check)

# Vendor and gamble prices as PD2 (#1539): plugin/common/item_price.h has no engine types.
add_executable(item_price_check EXCLUDE_FROM_ALL tests/item_price_check.cpp)
target_include_directories(item_price_check PRIVATE common)
target_compile_features(item_price_check PRIVATE cxx_std_20)
core_options(item_price_check)

# Holy Sword parry roll (#1466): plugin/common/parry_roll.h has no engine types.
add_executable(parry_roll_check EXCLUDE_FROM_ALL tests/parry_roll_check.cpp)
target_include_directories(parry_roll_check PRIVATE common)
target_compile_features(parry_roll_check PRIVATE cxx_std_20)
core_options(parry_roll_check)
# Shrine rules (#1143): plugin/common/shrine_math.h has no engine types.
add_executable(shrine_rules_check EXCLUDE_FROM_ALL tests/shrine_rules_check.cpp)
target_include_directories(shrine_rules_check PRIVATE common)
target_compile_features(shrine_rules_check PRIVATE cxx_std_20)
core_options(shrine_rules_check)
# core-events' parts with `uses` (#1081): the gate that installs them on any image their signature entries resolved on.
add_executable(parts_uses_check EXCLUDE_FROM_ALL tests/parts_uses_check.cpp core-events/part_registry.cpp)
target_include_directories(parts_uses_check PRIVATE core-events)
target_link_libraries(parts_uses_check PRIVATE core_common)
core_options(parts_uses_check)
# The image gate (#2614): a refused image keeps every part off and calls none.
add_executable(image_gate_check EXCLUDE_FROM_ALL tests/image_gate_check.cpp core-events/part_registry.cpp)
target_include_directories(image_gate_check PRIVATE core-events)
target_link_libraries(image_gate_check PRIVATE core_common)
core_options(image_gate_check)

# Almanac hotkeys identify inventory and Cube targets (#2123).
add_executable(almanac_identify_check EXCLUDE_FROM_ALL tests/almanac_identify_check.cpp)
target_include_directories(almanac_identify_check PRIVATE core-ui)
target_link_libraries(almanac_identify_check PRIVATE core_common)
core_options(almanac_identify_check)

# settings-host's row names and click step (#2237): settings-host/rows.h has no engine types.
add_executable(settings_rows_check EXCLUDE_FROM_ALL tests/settings_rows_check.cpp)
target_compile_features(settings_rows_check PRIVATE cxx_std_20)
core_options(settings_rows_check)

add_executable(menu_text_check EXCLUDE_FROM_ALL tests/menu_text_check.cpp)
target_include_directories(menu_text_check PRIVATE common)
target_compile_features(menu_text_check PRIVATE cxx_std_20)
core_options(menu_text_check)

add_executable(taunt_check EXCLUDE_FROM_ALL tests/taunt_check.cpp)
target_include_directories(taunt_check PRIVATE "${D2R_TOOLKIT_DIR}/plugin-template/src")
target_link_libraries(taunt_check PRIVATE core_common)
core_options(taunt_check)

# Mandatory mercenary inventory setup with an SDK service double (#2615).
add_executable(merc_gear_check EXCLUDE_FROM_ALL tests/merc_gear_check.cpp)
target_link_libraries(merc_gear_check PRIVATE core_common)
core_options(merc_gear_check)

add_executable(power_strike_check EXCLUDE_FROM_ALL tests/power_strike_check.cpp)
target_include_directories(power_strike_check PRIVATE "${D2R_TOOLKIT_DIR}/plugin-template/src")
target_link_libraries(power_strike_check PRIVATE core_common)
core_options(power_strike_check)

# PD2's thorns handler and item dispatch, with host engine probes (#2226).
add_executable(slow_prime_evil_check EXCLUDE_FROM_ALL tests/slow_prime_evil_check.cpp)
target_include_directories(slow_prime_evil_check PRIVATE core-rules/skill "${D2R_TOOLKIT_DIR}/plugin-template/src")
target_link_libraries(slow_prime_evil_check PRIVATE core_common)
core_options(slow_prime_evil_check)
add_executable(thorns_check EXCLUDE_FROM_ALL tests/thorns_check.cpp)
target_include_directories(thorns_check PRIVATE core-rules/skill "${D2R_TOOLKIT_DIR}/plugin-template/src")
target_link_libraries(thorns_check PRIVATE core_common)
core_options(thorns_check)

# Treasure Fallen's stationary recovery and Blink direction (#2218).
add_executable(treasure_fallen_check EXCLUDE_FROM_ALL tests/treasure_fallen_check.cpp)
target_include_directories(treasure_fallen_check PRIVATE core-events)
target_compile_features(treasure_fallen_check PRIVATE cxx_std_20)
core_options(treasure_fallen_check)

# core-rules skills install results (#2286): core-rules/install_report.h has no engine types.
add_executable(install_report_check EXCLUDE_FROM_ALL tests/install_report_check.cpp)
target_include_directories(install_report_check PRIVATE core-rules)
target_compile_features(install_report_check PRIVATE cxx_std_20)
core_options(install_report_check)

# Stash affinity's watch and the stash tabs' open state, with SDK service doubles (#2620).
add_executable(stash_affinity_check EXCLUDE_FROM_ALL tests/stash_affinity_check.cpp)
target_include_directories(stash_affinity_check PRIVATE core-ui)
target_link_libraries(stash_affinity_check PRIVATE core_common)
core_options(stash_affinity_check)
# Stash affinity's retry lines stay bounded (#2631): routing.cpp with SDK service doubles.
add_executable(affinity_log_check EXCLUDE_FROM_ALL tests/affinity_log_check.cpp)
target_include_directories(affinity_log_check PRIVATE core-ui)
target_link_libraries(affinity_log_check PRIVATE core_common)
core_options(affinity_log_check)
# Cube leftovers in a hosted game (#2129): plugin/common/cube_leftover.h has no engine types.
add_executable(cube_leftover_check EXCLUDE_FROM_ALL tests/cube_leftover_check.cpp)
target_include_directories(cube_leftover_check PRIVATE common)
target_compile_features(cube_leftover_check PRIVATE cxx_std_20)
core_options(cube_leftover_check)
# The altar page registers without the altar part (#2667): altar_page.cpp against an inventory service double.
add_executable(altar_page_check EXCLUDE_FROM_ALL tests/altar_page_check.cpp core-events/altar_page.cpp)
target_include_directories(altar_page_check PRIVATE core-events)
target_link_libraries(altar_page_check PRIVATE core_common)
core_options(altar_page_check)
# Warlord of Blood think decisions (#2295): plugin/common/warlord_rules.h has no engine types.
add_executable(warlord_rules_check EXCLUDE_FROM_ALL tests/warlord_rules_check.cpp)
target_include_directories(warlord_rules_check PRIVATE common)
target_compile_features(warlord_rules_check PRIVATE cxx_std_20)
core_options(warlord_rules_check)
add_executable(legacy_cel_cache_check EXCLUDE_FROM_ALL tests/legacy_cel_cache_check.cpp)
target_include_directories(legacy_cel_cache_check PRIVATE core-ui)
target_compile_features(legacy_cel_cache_check PRIVATE cxx_std_20)
core_options(legacy_cel_cache_check)

# Under build.ps1 -Tests, each native check source must have a matching CTest target.
if(MODKIT_BUILD_TESTS)
	enable_testing()
	file(GLOB _check_sources CONFIGURE_DEPENDS "${CMAKE_CURRENT_SOURCE_DIR}/tests/*_check.cpp")
	if(NOT _check_sources)
		message(FATAL_ERROR "No native check sources found in plugin/tests")
	endif()
	foreach(_source IN LISTS _check_sources)
		get_filename_component(_check "${_source}" NAME_WLE)
		if(NOT TARGET "${_check}")
			message(FATAL_ERROR "Missing CMake target ${_check} for plugin/tests/${_check}.cpp")
		endif()
		set_property(TARGET "${_check}" PROPERTY EXCLUDE_FROM_ALL OFF)
		add_test(NAME "${_check}" COMMAND "${_check}")
	endforeach()
	# The shipped DLLs rebuild byte for byte (#2537): linked /Brepro, no checkout or toolkit path inside.
	find_package(Python3 REQUIRED COMPONENTS Interpreter)
	add_test(NAME plugin_repro_check COMMAND Python3::Interpreter "${CMAKE_CURRENT_SOURCE_DIR}/../tools/check_plugin_repro.py"
		--root "${CMAKE_CURRENT_SOURCE_DIR}/.." --root "${D2R_TOOLKIT_DIR}"
		$<TARGET_FILE:plugin_core_rules> $<TARGET_FILE:plugin_core_events> $<TARGET_FILE:plugin_core_ui> $<TARGET_FILE:plugin_aa_settings_host>)
endif()

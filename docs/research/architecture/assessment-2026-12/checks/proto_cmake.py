"""Scratch prototype: rewrite a COPY of plugin/CMakeLists.txt so new sources and native checks need no list edit.

    py -3 proto_cmake.py <copy of plugin dir>

Never run on the repository's own plugin/ folder.
"""
import pathlib
import re
import sys

plugin = pathlib.Path(sys.argv[1]).resolve()
if "scratchpad" not in plugin.as_posix():
    sys.exit("refusing: only a scratch copy may be rewritten")
path = plugin / "CMakeLists.txt"
text = path.read_text(encoding="utf-8")

# 1. Which sources do the explicit lists name today, and which files on disk do the globs add?
listed = set(re.findall(r"^\t((?:core-rules|core-events|core-ui|settings-host)/[\w/]+\.cpp)", text, re.M))
globbed_today = {"core-rules/skill", "placements", "core-events/maps", "core-events/ubers", "core-events/generic"}
roots = {"core-rules": ["core-rules", "core-rules/item", "core-rules/missile"], "core-events": ["core-events"],
         "core-ui": ["core-ui", "core-ui/stash_affinity_parts"]}
for target, folders in roots.items():
    on_disk = {p.relative_to(plugin).as_posix() for f in folders for p in (plugin / f).glob("*.cpp")}
    mine = {s for s in listed if s.split("/")[0] == target}
    print(target, "listed", len(mine), "on disk", len(on_disk), "| on disk but unlisted:", sorted(on_disk - mine), "| listed elsewhere:", sorted(mine - on_disk))

# 2. Replace each explicit .cpp line of a plugin's own folder with one glob per target (cross-target lines stay).
def strip_own(target):
    global text
    text = re.sub(rf"^\t{target}/[\w/]+\.cpp[^\n]*\n", "", text, flags=re.M)

for target, folders in roots.items():
    strip_own(target)
    var = "PD2R_" + target.upper().replace("-", "_") + "_OWN"
    globs = " ".join(f"{f}/*.cpp" for f in folders)
    cmake_target = "plugin_" + target.replace("-", "_")
    text = text.replace(f"target_link_libraries({cmake_target} PRIVATE core_common",
                        f"file(GLOB {var} CONFIGURE_DEPENDS {globs})\ntarget_sources({cmake_target} PRIVATE ${{{var}}})\n"
                        f"target_link_libraries({cmake_target} PRIVATE core_common", 1)

# 3. Replace the per-check blocks with one loop: a new tests/<name>_check.cpp needs no edit here.
start = text.index("# Host self-check of common/event_link.h")
end = text.index("# Under build.ps1 -Tests")
loop = '''# Native checks: every tests/<name>_check.cpp is a host executable (not shipped, not in `all`). A check that needs an
# extra production source names it in PD2R_CHECK_EXTRA_<name>.
set(PD2R_CHECK_EXTRA_parts_uses_check core-events/part_registry.cpp)
file(GLOB PD2R_CHECK_SOURCES CONFIGURE_DEPENDS tests/*_check.cpp)
foreach(_source IN LISTS PD2R_CHECK_SOURCES)
	get_filename_component(_check "${_source}" NAME_WLE)
	add_executable(${_check} EXCLUDE_FROM_ALL "${_source}" ${PD2R_CHECK_EXTRA_${_check}})
	target_include_directories(${_check} PRIVATE common core-rules core-rules/skill core-events core-ui "${D2R_TOOLKIT_DIR}/plugin-template/src")
	target_link_libraries(${_check} PRIVATE core_common)
	target_compile_features(${_check} PRIVATE cxx_std_20)
	core_options(${_check})
endforeach()
'''
before = text.count("\n")
text = text[:start] + loop + text[end:]
path.write_text(text, encoding="utf-8")
print("CMakeLists.txt lines:", before, "->", text.count("\n"))

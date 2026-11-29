// Native PD2 maps, B0 (#2359): the Cartographer switch and the signatures the native parts read (native_map.h).
// Hooks nothing: the nativemaps part resolves the entries, proves each matches once, and logs them.
#include "native_map.h"

#include "part_registry.h"

#include <windows.h>

#include <cstdio>
#include <cwchar>
#include <iterator>

namespace native_map {

// D2R build 93847, from Cartographer's part_signatures.h (MIT, same owner) with its first 14 bytes cut so the entry
// another plugin hooks stays out of the pattern (at = -14).
sigscan::Entry PlayerTick {"PlayerTick", "nativemaps", sigscan::Kind::Code, -static_cast<int16_t>(PlayerTickHookBytes), 0,
                           "48 83 ec 20 48 8b fa 4c 8b f9 48 85 d2 0f 84 ?? ?? ?? ?? 45 33 c0 48 8b cf 41 8d 50 08 e8 ?? ?? ?? ?? "
                           "48 8b cf 8b f0 e8 ?? ?? ?? ?? 33 db 48 8b cf 8b e8 8d 53 55 e8 ?? ?? ?? ?? 85 c0 0f 85 ?? ?? ?? ??"};

auto CartographerLoaded(const D2RL::PluginContext* context) noexcept -> bool {
	static const bool loaded = [context] {
		if (GetModuleHandleW(L"cartographer.dll") != nullptr) {
			return true;
		}
		// The loader runs the mod's plugins in file-name order; a cartographer.dll beside us that loads later counts too
		const wchar_t* self = context != nullptr ? D2RL::GetPluginPath(context) : nullptr;
		if (self == nullptr) {
			return false;
		}
		wchar_t path[MAX_PATH];
		std::swprintf(path, MAX_PATH, L"%ls", self);
		wchar_t* slash = std::wcsrchr(path, L'\\');
		if (slash == nullptr || std::swprintf(slash + 1, MAX_PATH - (slash + 1 - path), L"cartographer.dll") < 0) {
			return false;
		}
		return GetFileAttributesW(path) != INVALID_FILE_ATTRIBUTES;
	}();
	return loaded;
}

auto NativeMapsOff(const D2RL::PluginContext* context, char* report, size_t size) noexcept -> bool {
	if (!CartographerLoaded(context)) {
		return false;
	}
	std::snprintf(report, size, "native maps: off (Cartographer loaded)");
	return true;
}

}  // namespace native_map

namespace {

// The toolkit's entries (d2r::Bind resolved them) and this file's own
sigscan::Entry* const Entries[] = {&d2r::sig::ItemSpellCheck, &d2r::sig::ItemSpellUse, &d2r::sig::OpenRedPortal,
                                   &d2r::sig::GameCounter, &native_map::PlayerTick};

// One entry as "<name> 0x<rva> x<matches>": the cache gives known builds their rva without a scan, so the pattern is
// scanned again here to show it is unique on this image.
auto Describe(const D2RL::PluginContext* context, const sigscan::Entry& e, char* out, size_t size) noexcept -> bool {
	uint64_t rva = 0;
	const int matches = sigscan::ScanUnique(context->exeBase, e.pattern, e.kind == sigscan::Kind::Code ? e.at : 0, &rva);
	const bool ok = e.state == sigscan::State::Ok && matches == 1;
	std::snprintf(out, size, "%s 0x%llx x%d%s", e.name, static_cast<unsigned long long>(e.rva), matches,
	              ok ? "" : e.state == sigscan::State::Ok ? " (not unique)" : " (unresolved)");
	return ok;
}

void InstallNativeMapsPart(const D2RL::PluginContext* context, char* report, size_t size) noexcept {
	if (native_map::NativeMapsOff(context, report, size)) {
		return;  // Cartographer's hooks change these entries' bytes; nothing to resolve or show
	}
	sigscan::Resolve(Entries + 4, 1, context->exeBase, nullptr, 0);  // PlayerTick
	int ok = 0;
	size_t used = static_cast<size_t>(std::snprintf(report, size, "native maps: on (Cartographer absent), signatures"));
	for (const sigscan::Entry* e : Entries) {
		char one[96];
		ok += Describe(context, *e, one, sizeof(one)) ? 1 : 0;
		used += used < size ? static_cast<size_t>(std::snprintf(report + used, size - used, " %s", one)) : 0;
	}
	if (used < size) {
		std::snprintf(report + used, size - used, "; %d/%zu resolve once", ok, std::size(Entries));
	}
}

// Order 5: before every other part, so PlayerTick is resolved when a later native part's `uses` reads it
PartReg r5(5, "nativemaps", InstallNativeMapsPart);

}  // namespace

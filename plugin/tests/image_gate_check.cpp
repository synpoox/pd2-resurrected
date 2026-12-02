// The image gate (#2614): on a wrong-identity image (base 0, or a PE whose stamp is not 93847's) d2r::Bind() refuses it
// and image_gate::InstallAll keeps every part off and calls none of them, even one whose `uses` resolved or that is
// marked engine=false; the off-list word `image` refuses the expected image too (the control fixture). On the expected image it installs as plugin-common does, and the off list is named core-maps-off.txt.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

#include "build_guard.h"
#include "d2r.h"
#include "image_gate.h"
#include "off_switch.h"
#include "part_registry.h"

#include <cstdio>
#include <cstring>
#include <string>

namespace {

int g_failures = 0;
int g_installs = 0;

void Check(bool ok, const char* what) {
	std::printf("%s: %s\n", ok ? "ok  " : "FAIL", what);
	g_failures += ok ? 0 : 1;
}

void InstallProbe(const D2RL::PluginContext*, char* report, size_t size) noexcept {
	++g_installs;
	std::snprintf(report, size, "on");
}

void Log(const D2RL::PluginContext*, const char*) noexcept {}

sigscan::Entry g_resolved {"ProbeResolved", "test", sigscan::Kind::Code, 0, 0, ""};
sigscan::Entry* const ResolvedUses[] = {&g_resolved};

// One of each kind that installs on a refused image without the gate, plus a plain engine part.
PartReg g_uses(1, "usesprobe", InstallProbe, ResolvedUses);
PartReg g_engine(2, "engineprobe", InstallProbe);
PartReg g_listed(3, "offprobe", InstallProbe, ResolvedUses);
parts::Part g_ui[] = {{"uiprobe", false, InstallProbe}};

struct WrongImage {
	IMAGE_DOS_HEADER dos {};
	IMAGE_NT_HEADERS64 nt {};
};

auto AllOff(const parts::Part* list, size_t count) -> bool {
	for (size_t i = 0; i < count; ++i) {
		if (std::strcmp(list[i].report, "off: game image differs from the one this plugin was built for") != 0) {
			return false;
		}
	}
	return true;
}

void RefusedImage(const D2RL::PluginContext& context, uint64_t base, const char* name) {
	std::printf("%s\n", name);
	g_installs = 0;
	g_resolved.state = sigscan::State::Ok;  // the signatures resolved: the gate must still refuse
	const bool known = image_gate::Bind(base);
	size_t count = 0;
	parts::Part* list = Parts(&count);
	image_gate::InstallAll(list, count, &context, "core-maps", known);
	image_gate::InstallAll(g_ui, std::size(g_ui), &context, "core-ui", known);
	Check(!known && d2r::imageBase == 0, "Bind refuses the image");
	Check(d2r::Engine<void (*)()>(uint64_t {0x1000}) == nullptr, "a fixed RVA gives no address");
	Check(g_installs == 0, "no part is called");
	Check(count == 3 && AllOff(list, count) && AllOff(g_ui, std::size(g_ui)), "every part is reported off for the image");
}

}  // namespace

int main() {
	const D2RL::PluginApi api {.apiSize = D2RL::PluginApiSize, .logInfo = Log, .logWarn = Log, .logError = Log};
	const D2RL::PluginContext context {.contextSize = D2RL::PluginContextSize, .api = &api};
	plog::Init(&context, "image gate check");

	// The off list beside a core-maps.toml config: core-events reads core-maps-off.txt.
	wchar_t dir[MAX_PATH];
	GetTempPathW(MAX_PATH, dir);
	const std::wstring config = std::wstring(dir) + L"image_gate_check_core-maps.toml";
	const std::wstring offFile = std::wstring(dir) + L"image_gate_check_core-maps-off.txt";
	const auto writeOff = [&](const char* words) {
		FILE* f = nullptr;
		if (_wfopen_s(&f, offFile.c_str(), L"wb") == 0 && f != nullptr) {
			std::fputs(words, f);
			std::fclose(f);
		}
		off_switch::Read(config.c_str());
		_wremove(offFile.c_str());
	};
	writeOff("offprobe\n");

	RefusedImage(context, 0, "image base 0");
	WrongImage image;
	image.dos.e_magic = IMAGE_DOS_SIGNATURE;
	image.dos.e_lfanew = offsetof(WrongImage, nt);
	image.nt.Signature = IMAGE_NT_SIGNATURE;
	image.nt.FileHeader.TimeDateStamp = image_gate::GameStamp + 1;
	image.nt.FileHeader.SizeOfOptionalHeader = sizeof(IMAGE_OPTIONAL_HEADER64);
	image.nt.OptionalHeader.SizeOfImage = sizeof(WrongImage);
	RefusedImage(context, reinterpret_cast<uint64_t>(&image), "wrong image stamp");

	// An accepted image (empty coreStamps accept any D2RCore): the guard passes, but under a policy no fixed RVA is usable,
	// so every part stays off until M-PD-07/08 port it, and none is called.
	const uint64_t base = reinterpret_cast<uint64_t>(&image);
	image.nt.FileHeader.TimeDateStamp = image_gate::GameStamp;
	const build_guard::Policy accept {image_gate::GameStamp, {}};
	std::printf("accepted image\n");
	g_installs = 0;
	const bool known = image_gate::Bind(base, accept);
	size_t count = 0;
	parts::Part* list = Parts(&count);
	image_gate::InstallAll(list, count, &context, "core-maps", known);
	Check(image_gate::g_accepted && !known && d2r::ImageGuardFailure() == nullptr, "the guard accepts the image, no fixed RVA");
	Check(g_installs == 0, "no part is called");
	Check(std::strcmp(list[0].report, "off: 1.4.0: not yet ported") == 0 && std::strcmp(list[1].report, "off: 1.4.0: not yet ported") == 0, "every part is reported not yet ported");
	// plugin-common's own installer, to prove the off list is named core-maps-off.txt
	parts::InstallAll(list, count, &context, "core-maps", true);
	Check(std::strcmp(list[2].report, "off: left out by core-maps-off.txt") == 0, "the off list is named core-maps-off.txt");

	std::printf("accepted image with the word image in the off list\n");
	writeOff("offprobe image\n");
	Check(!image_gate::Bind(base, accept) && !image_gate::g_accepted && d2r::imageBase == 0, "the word refuses an accepted image");
	g_installs = 0;
	image_gate::InstallAll(list, count, &context, "core-maps", false);
	Check(g_installs == 0 && AllOff(list, count), "every part is reported off for the image");

	std::printf("%d failure(s)\n", g_failures);
	return g_failures == 0 ? 0 : 1;
}

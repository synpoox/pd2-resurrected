// Run the production startup path with a synthetic image and MutationService double.
// Replace only the warning dialog and process termination so all cases can run in one executable.
// Keep the Windows min/max macros out of the SDK headers.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

namespace {
int ShowMercGearWarning(HWND, LPCSTR, LPCSTR, UINT);
BOOL StopMercGearStartup(HANDLE, UINT);
}

#define MessageBoxA ShowMercGearWarning
#define TerminateProcess StopMercGearStartup
#include "../core-rules/merc_rules.cpp"
#undef TerminateProcess
#undef MessageBoxA

namespace {

using namespace D2RL::Mutations;

struct Probe {
	Result call;
	Result transaction;
	bool writeResult = true;
	int staged = 0;
	int commits = 0;
	int cancels = 0;
	bool warned = false;
	bool stopped = false;
	bool installed = false;
};

Probe g_probe {};
int g_failures = 0;

void Check(bool ok, const char* what) {
	if (!ok) {
		std::printf("FAIL: %s\n", what);
		++g_failures;
	}
}

int ShowMercGearWarning(HWND, LPCSTR message, LPCSTR, UINT) {
	Check(std::strstr(message, "will close") != nullptr, "warn about closing the game");
	g_probe.warned = true;
	return IDOK;
}

BOOL StopMercGearStartup(HANDLE process, UINT exitCode) {
	Check(process == GetCurrentProcess() && exitCode == 1 && g_probe.warned,
	      "terminate the current process with exit code 1 after warning");
	g_probe.stopped = true;
	return TRUE;
}

void LogInfo(const D2RL::PluginContext*, const char* line) noexcept {
	if (std::strstr(line, "merc gear installed") != nullptr) {
		g_probe.installed = true;
	}
}

constexpr TransactionHandle Transaction = 7;

Result Begin(const D2RL::PluginContext*, TransactionHandle* transaction) noexcept {
	*transaction = Transaction;
	return Result::Success;
}

Result Stage(const D2RL::PluginContext*, TransactionHandle transaction, const BytePatchRequest* patch,
             OperationHandle* operation) noexcept {
	Check(transaction == Transaction, "stage in the save protection transaction");
	Check(patch->rva == (g_probe.staged == 0 ? ServerArmorTest.rva : ClientArmorTest.rva),
	      "stage server and client protection in order");
	*operation = ++g_probe.staged;
	return Result::Success;
}

Result Commit(const D2RL::PluginContext*, TransactionHandle transaction, CommitResult* result) noexcept {
	Check(transaction == Transaction && g_probe.staged == 2, "commit both staged patches together");
	Check(result->structSize == CommitResultSize, "pass the SDK commit result size");
	++g_probe.commits;
	if (g_probe.writeResult) {
		result->result = g_probe.transaction;
	}
	return g_probe.call;
}

Result Cancel(const D2RL::PluginContext*, TransactionHandle transaction) noexcept {
	Check(transaction == Transaction, "cancel the save protection transaction");
	++g_probe.cancels;
	return Result::Success;
}

D2RL::ServiceQueryResult Query(const D2RL::PluginContext*, D2RL::ServiceId id, uint32_t version,
                               const void** service) noexcept {
	static constexpr D2RL::MutationService Mutations {
		.serviceSize = D2RL::MutationServiceSize,
		.serviceVersion = D2RL::MutationService::AbiVersion,
		.beginTransaction = Begin,
		.stageBytePatch = Stage,
		.commit = Commit,
		.cancelTransaction = Cancel,
	};
	Check(id == D2RL::MutationService::Id && version == D2RL::MutationService::AbiVersion,
	      "query the pinned MutationService contract");
	*service = &Mutations;
	return D2RL::ServiceQueryResult::Success;
}

struct TestImage {
	IMAGE_DOS_HEADER dos {};
	IMAGE_NT_HEADERS64 nt {};
	IMAGE_SECTION_HEADER section {};
	uint8_t server[sigscan::MaxPattern] {};
	uint8_t client[sigscan::MaxPattern] {};
};

void InitImage(TestImage& image) {
	image.dos.e_magic = IMAGE_DOS_SIGNATURE;
	image.dos.e_lfanew = offsetof(TestImage, nt);
	image.nt.Signature = IMAGE_NT_SIGNATURE;
	image.nt.FileHeader.NumberOfSections = 1;
	image.nt.FileHeader.SizeOfOptionalHeader = sizeof(IMAGE_OPTIONAL_HEADER64);
	image.nt.OptionalHeader.SizeOfImage = sizeof(TestImage);
	image.section.VirtualAddress = offsetof(TestImage, server);
	image.section.Misc.VirtualSize = sizeof(image.server) + sizeof(image.client);
	image.section.Characteristics = IMAGE_SCN_MEM_EXECUTE;
	bool fixed[sigscan::MaxPattern];
	Check(sigscan::Parse(ServerArmorTest.pattern, image.server, fixed) > 0, "prepare server signature");
	Check(sigscan::Parse(ClientArmorTest.pattern, image.client, fixed) > 0, "prepare client signature");
}

void Run(const D2RL::PluginContext& context, Probe probe, bool expectSuccess, const char* name) {
	std::printf("%s\n", name);
	g_probe = probe;
	InstallMercGear(&context);
	Check(g_probe.commits == 1, "commit once");
	Check(g_probe.cancels == (expectSuccess ? 0 : 1), "cancel on failure only");
	Check(g_probe.warned == !expectSuccess && g_probe.stopped == !expectSuccess,
	      "warn and stop startup unless both statuses succeed");
	Check(g_probe.installed == expectSuccess, "report protection only after both statuses succeed");
}

}  // namespace

int main() {
	TestImage image;
	InitImage(image);
	const D2RL::PluginApi api {.apiSize = D2RL::PluginApiSize, .logInfo = LogInfo, .queryService = Query};
	const D2RL::PluginContext context {.contextSize = D2RL::PluginContextSize, .api = &api,
	                                   .exeBase = reinterpret_cast<uintptr_t>(&image)};
	plog::Init(&context, "merc gear check");

	Run(context, {Result::Success, Result::Success}, true, "both statuses succeed");
	Run(context, {Result::Success, Result::CommitFailed}, false, "transaction fails");
	Run(context, {Result::CommitFailed, Result::Success}, false, "commit call fails");
	Run(context, {Result::CommitFailed, Result::CommitFailed}, false, "both statuses fail");
	Run(context, {Result::Success, Result::Success, false}, false, "commit call leaves transaction status unset");
	return g_failures == 0 ? 0 : 1;
}

// /set-home 0-5 (#1144): PD2's `.set-home` (ProjectDiablo.dll 0x10363e90; logic in common/set_home.h). The host keeps
// each character's home act in `<name>.home` beside its save (multispec's per-character file, d2r-tools), and when a
// joining character's save is read it moves the client's act there if the act is reached in that difficulty, so D2R's
// own join (93847 0x409305: load the act, then place in its town, 0x485350) starts in that town. PD2 did the same in its
// placement hook 0x10371d30.
#include "chat_commands.h"

#include "log.h"
#include "pd2_engine.h"
#include "set_home.h"
#include "sig_hook.h"

#include <windows.h>
#include <knownfolders.h>
#include <shlobj.h>
#pragma comment(lib, "shell32.lib")
#pragma comment(lib, "ole32.lib")

#include <cstdio>
#include <cstring>
#include <cwchar>

namespace {

using d2r::At;
using d2r::Game;
using d2r::Unit;
namespace home = pd2::sethome;

wchar_t g_saveDir[520] = L"";      // ...\Saved Games\Diablo II Resurrected[\mods\<savepath>]
wchar_t g_fallbackDir[520] = L"";  // <mod support or plugin dir>\set-home: a guest's character has no save here
Game* g_game = nullptr;

// The client's character name, if it is safe as a file name
auto ClientName(void* client, char (&name)[16]) noexcept -> bool {
	strncpy_s(name, reinterpret_cast<const char*>(client) + d2r::rva::ClientName, _TRUNCATE);
	return home::SafeName(name);
}

// <dir>\<name>.home: beside the .d2s when there is one, else in the fallback folder.
// shortcut: a guest whose character shares a name with one of the host's saves uses that save's file; split guests
// into the fallback folder if the client struct ever tells local from remote.
auto HomePath(const char* name, wchar_t (&path)[600]) noexcept -> bool {
	wchar_t d2s[600];
	std::swprintf(d2s, 600, L"%ls\\%hs.d2s", g_saveDir, name);
	if (g_saveDir[0] != L'\0' && GetFileAttributesW(d2s) != INVALID_FILE_ATTRIBUTES) {
		std::swprintf(path, 600, L"%ls\\%hs.home", g_saveDir, name);
		return true;
	}
	if (g_fallbackDir[0] == L'\0') {
		return false;
	}
	CreateDirectoryW(g_fallbackDir, nullptr);
	std::swprintf(path, 600, L"%ls\\%hs.home", g_fallbackDir, name);
	return true;
}

auto ReadHome(const char* name) noexcept -> int {
	wchar_t path[600];
	if (!HomePath(name, path)) {
		return 0;
	}
	const HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, 0, nullptr);
	if (file == INVALID_HANDLE_VALUE) {
		return 0;
	}
	char text[4];
	DWORD read = 0;
	const bool ok = ReadFile(file, text, sizeof(text), &read, nullptr) != FALSE;
	CloseHandle(file);
	return ok ? home::ReadStored(text, read) : 0;
}

// act 0 deletes the file; else one digit, written whole through a .tmp
auto WriteHome(const char* name, int act) noexcept -> bool {
	wchar_t path[600];
	if (!HomePath(name, path)) {
		return false;
	}
	if (act == 0) {
		return DeleteFileW(path) != FALSE || GetLastError() == ERROR_FILE_NOT_FOUND;
	}
	wchar_t tmp[610];
	std::swprintf(tmp, 610, L"%ls.tmp", path);
	const HANDLE file = CreateFileW(tmp, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr);
	if (file == INVALID_HANDLE_VALUE) {
		return false;
	}
	const char digit = static_cast<char>('0' + act);
	DWORD written = 0;
	const bool ok = WriteFile(file, &digit, 1, &written, nullptr) != FALSE && written == 1;
	CloseHandle(file);
	if (ok && MoveFileExW(tmp, path, MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != FALSE) {
		return true;
	}
	DeleteFileW(tmp);
	return false;
}

// PD2's 0x1037f110: act (1-5) reached in the game's difficulty, by its "traveled to" quest flag
auto ReachedAct(Game* game, Unit* player, int act) noexcept -> bool {
	using namespace d2r::rva;
	const int quest = home::ReachedQuest(act - 1);
	if (quest == -1) {
		return true;
	}
	const uint8_t difficulty = At<uint8_t>(game, GameDifficulty);
	const uint8_t* data = d2r::Engine<const uint8_t* (*)(Unit*) noexcept>(d2r::sig::UnitPlayerData)(player);
	void* quests = quest >= 0 && difficulty < 3 && data != nullptr ? At<void*>(data, PlayerQuests + difficulty * 8) : nullptr;
	return quests != nullptr && d2r::Engine<int32_t (*)(void*, int32_t, int32_t) noexcept>(d2r::sig::QuestFlag)(quests, quest, 0) != 0;
}

// 93847 0x41df40 (game, client, ?, player out): reads the joining character's save and sets the client's act from it
using SaveReadFn = uint64_t (*)(Game*, void*, void*, Unit**) noexcept;
SaveReadFn g_saveRead = nullptr;

auto SaveRead(Game* game, void* client, void* a3, Unit** player) noexcept -> uint64_t {
	const uint64_t result = g_saveRead(game, client, a3, player);
	if (game != g_game) {
		ClearHostChatCommands();  // unit ids restart in a new game: an old game's command must not reach its new owner
		g_game = game;  // read only by queued commands, which run in this game's updates
	}
	char name[16];
	if (static_cast<uint32_t>(result) == 0 && client != nullptr && player != nullptr && *player != nullptr &&
	    ClientName(client, name)) {
		const int act = ReadHome(name);
		if (act > 0 && ReachedAct(game, *player, act)) {
			auto* c = static_cast<uint8_t*>(client);
			c[d2r::rva::ClientPrevAct] = c[d2r::rva::ClientAct];  // as SetAct 0x4860c0
			c[d2r::rva::ClientAct] = static_cast<uint8_t>(act - 1);
		}
	}
	return result;
}

void InitPaths(const D2RL::PluginContext* context) noexcept {
	char json[8192] = "";
	char savepath[260] = "";
	if (context->activeMod != nullptr && context->activeMod[0] != '\0' && context->modDirectory != nullptr) {
		wchar_t candidates[2][520];
		std::swprintf(candidates[0], 520, L"%ls\\modinfo.json", context->modDirectory);
		std::swprintf(candidates[1], 520, L"%ls\\%hs.mpq\\modinfo.json", context->modDirectory, context->activeMod);
		for (const auto& path : candidates) {
			const HANDLE file = CreateFileW(path, GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING, 0, nullptr);
			if (file != INVALID_HANDLE_VALUE) {
				DWORD read = 0;
				ReadFile(file, json, sizeof(json) - 1, &read, nullptr);
				CloseHandle(file);
				json[read] = '\0';
				break;
			}
		}
	}
	const bool parsed = home::SavePath(json, savepath, sizeof(savepath));
	PWSTR saved = nullptr;
	if (parsed && SUCCEEDED(SHGetKnownFolderPath(FOLDERID_SavedGames, 0, nullptr, &saved)) && saved != nullptr) {
		std::swprintf(g_saveDir, 520, savepath[0] != '\0' ? L"%ls\\Diablo II Resurrected\\mods\\%hs" : L"%ls\\Diablo II Resurrected",
		              saved, savepath);
	}
	CoTaskMemFree(saved);
	const wchar_t* base = D2RL::GetModSupportDirectory(context) != nullptr ? D2RL::GetModSupportDirectory(context)
	                                                                       : D2RL::GetPluginDirectory(context);
	if (base != nullptr) {
		std::swprintf(g_fallbackDir, 520, L"%ls\\set-home", base);
	}
	plog::Info("set-home: saves in %ls, fallback %ls", g_saveDir[0] ? g_saveDir : L"?", g_fallbackDir[0] ? g_fallbackDir : L"?");
}

}  // namespace

void SetHomeCommand(Game* game, void* client, Unit* player, const char* args, char* reply, size_t replySize) noexcept {
	const int act = home::ParseAct(args);
	char name[16];
	if (act == home::Invalid) {
		std::snprintf(reply, replySize, "%s", home::BadArgument);
	} else if (act > 0 && !ReachedAct(game, player, act)) {
		std::snprintf(reply, replySize, "%s", home::NoAccess);
	} else if (!ClientName(client, name) || !WriteHome(name, act)) {
		std::snprintf(reply, replySize, "Could not save the home town.");
	} else if (act == 0) {
		std::snprintf(reply, replySize, "%s", home::Cleared);
	} else {
		std::snprintf(reply, replySize, "Set Act %d as home town.", act);
	}
}

auto SetHomeGame() noexcept -> Game* {
	return g_game;
}

auto InstallSetHome(const D2RL::PluginContext* context) noexcept -> bool {
	// mov rax,rsp / mov [rax+8],rbx / mov [rax+0x10],rbp / push rsi / push rdi / push r14
	static constexpr uint8_t SaveReadEntry[] = {0x48, 0x8b, 0xc4, 0x48, 0x89, 0x58, 0x08, 0x48,
	                                            0x89, 0x68, 0x10, 0x56, 0x57, 0x41, 0x56};
	InitPaths(context);
	return sigscan::HookBySignature(context, "SaveRead",
	                                "48 8b c4 48 89 58 08 48 89 68 10 56 57 41 56 48 83 ec 50 49 8b f9 48 8b f2 48 8b e9 4d 85 c9 75 12 48 8d 48 20 44 88 48 20 e8",
	                                0, SaveReadEntry, sizeof(SaveReadEntry), SaveRead, &g_saveRead);
}

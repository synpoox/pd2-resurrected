#include "player_store.h"

#include <sqlite3.h>

#include <chrono>
#include <cstdio>
#include <fstream>

namespace fs = std::filesystem;
using namespace pd2::persistence;

int main() {
	const auto stamp = std::chrono::steady_clock::now().time_since_epoch().count();
	const auto root = fs::temp_directory_path() / ("pd2r-player-store-" + std::to_string(stamp));
	if (!fs::create_directory(root)) {
		return 1;
	}
	const auto path = root / "profile.sqlite3";
	const auto backup = root / "profile.sqlite3.backup";
	const CharacterKey local {"local", "save-a"};
	const CharacterKey another {"local", "save-b"};
	const CharacterKey guest {"lan-guest", "save-a"};

	int failures = 0;
	const auto check = [&](const char* label, bool ok) {
		std::printf("%s  %s\n", ok ? "PASS" : "FAIL", label);
		failures += !ok;
	};
	const auto execute = [&](const char* sql) {
		sqlite3* db = nullptr;
		const bool ok = sqlite3_open(path.string().c_str(), &db) == SQLITE_OK &&
		                sqlite3_exec(db, sql, nullptr, nullptr, nullptr) == SQLITE_OK;
		sqlite3_close(db);
		return ok;
	};
	auto writer = OpenPlayerStore(path);
	check("version zero migrates to a writable schema", writer != nullptr);
	if (!writer) {
		return 1;
	}
	check("unset home", writer->ReadHome(local) == 0);
	check("commits by character and account", writer->WriteHome(local, 5) && writer->WriteHome(guest, 2) &&
	      writer->ReadHome(local) == 5 && writer->ReadHome(another) == 0 && writer->ReadHome(guest) == 2);
	{
		auto reader = ReadPlayerStore(path);
		check("read-only join sees committed data", reader && reader->ReadHome(local) == 5);
	}
	check("force failure between account and character writes",
	      execute("CREATE TRIGGER reject_character BEFORE INSERT ON character BEGIN SELECT RAISE(ABORT,'test'); END;") &&
	      !writer->WriteHome({"rollback", "save-a"}, 3) &&
	      execute("CREATE TRIGGER prove_rollback BEFORE INSERT ON account WHEN NEW.id='rollback' "
	              "AND EXISTS(SELECT 1 FROM account WHERE id='rollback') BEGIN SELECT RAISE(ABORT,'leaked'); END;"
	              "DROP TRIGGER reject_character;") &&
	      writer->WriteHome({"rollback", "save-a"}, 3));
	check("bad value leaves the committed row", !writer->WriteHome(local, 6) && writer->ReadHome(local) == 5);
	check("online backup sees committed data", BackupPlayerStore(path));
	auto snapshot = ReadPlayerStore(backup);
	check("backup opens on its own", snapshot && snapshot->ReadHome(local) == 5);
	snapshot.reset();
	auto second = OpenPlayerStore(path);
	check("two connections see committed updates", second && second->WriteHome(local, 0) &&
	      writer->ReadHome(local) == 0 && writer->ReadHome(guest) == 2);
	second.reset();
	writer.reset();
	auto reopened = ReadPlayerStore(path);
	check("clear persists across reopen", reopened && reopened->ReadHome(local) == 0);
	reopened.reset();
	check("future version is preserved", execute("PRAGMA user_version=999") && !OpenPlayerStore(path) &&
	      !BackupPlayerStore(path) && execute("PRAGMA user_version=1"));
	const auto unrelated = root / "unrelated.sqlite3";
	{
		std::ofstream file(unrelated, std::ios::binary);
		file << "preserve corrupt database";
	}
	check("corrupt file is preserved", !OpenPlayerStore(unrelated) && fs::file_size(unrelated) == 25);
	fs::copy_file(backup, path, fs::copy_options::overwrite_existing);
	auto restored = ReadPlayerStore(path);
	check("restored backup recovers the preference", restored && restored->ReadHome(local) == 5);
	restored.reset();
	fs::remove_all(root);
	return failures == 0 ? 0 : 1;
}

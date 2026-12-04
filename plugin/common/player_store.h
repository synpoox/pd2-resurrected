#pragma once

#include <filesystem>
#include <memory>
#include <optional>
#include <string_view>

namespace pd2::persistence {

struct CharacterKey {
	std::string_view account;
	std::string_view character;
};

// The caller supplies authoritative identity. A missing preference reads as 0,
// while an unavailable store reads as nullopt. Writes report committed state.
class PlayerStore {
public:
	virtual ~PlayerStore() = default;
	virtual auto ReadHome(CharacterKey key) noexcept -> std::optional<int> = 0;
	virtual auto WriteHome(CharacterKey key, int act) noexcept -> bool = 0;
};

// Create or migrate on the calling thread. The returned writer belongs to one thread at a time.
auto OpenPlayerStore(const std::filesystem::path& path) -> std::unique_ptr<PlayerStore>;
auto ReadPlayerStore(const std::filesystem::path& path) -> std::unique_ptr<PlayerStore>;
auto BackupPlayerStore(const std::filesystem::path& path) -> bool;

}  // namespace pd2::persistence

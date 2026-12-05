#pragma once

#include <charconv>
#include <cstdint>
#include <optional>
#include <string_view>

namespace pd2::playtime {

enum class GuestTimeReply : uint8_t { Played, Age, PlayedUsage, AgeUsage, Unavailable };
struct GuestTimeValue {
	GuestTimeReply kind;
	int64_t value;
};

inline auto ParseGuestTimeReply(std::string_view text) noexcept -> std::optional<GuestTimeValue> {
	if (text.size() < 3 || text[0] < '0' || text[0] > '4' || text[1] != ' ') return std::nullopt;
	const auto kind = static_cast<GuestTimeReply>(text[0] - '0');
	int64_t value = 0;
	const auto result = std::from_chars(text.data() + 2, text.data() + text.size(), value);
	if (result.ec != std::errc{} || result.ptr != text.data() + text.size() || value < 0) return std::nullopt;
	if (kind != GuestTimeReply::Played && kind != GuestTimeReply::Age && value != 0) return std::nullopt;
	return GuestTimeValue {kind, value};
}

}  // namespace pd2::playtime

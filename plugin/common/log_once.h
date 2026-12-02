// Log once per key (#2094): a line a retry loop reaches again and again (a tidy pass, a stuck item) is written the first time
// only. D2RLoader flushes each plugin line to disk (~5 ms) on the game thread, so a line per pass drops FPS. No engine types,
// so tests/log_once_check.cpp builds it on the host.
#pragma once

#include <cstddef>
#include <cstdint>

namespace pd2 {

// True the first time `key` is seen. Keeps the last 64 keys (the oldest is forgotten first, so a key may log again after
// 64 other keys): game thread only, one instance per call site.
class LogOnce {
public:
	auto First(uint64_t key) noexcept -> bool {
		for (const uint64_t seen : keys_) {
			if (seen == key) {
				return false;
			}
		}
		keys_[next_++ % Size] = key;
		return true;
	}

private:
	static constexpr size_t Size = 64;
	uint64_t keys_[Size] = {};  // shortcut: key 0 reads as seen at start, so callers never pass 0
	size_t next_ = 0;
};

// A retry set may hold more keys than LogOnce keeps, which then churns and logs every key every pass (#2631). LogCapped
// never forgets a key: the first Size keys log once each, any key after them is quiet, and the first such key returns
// Summary for one line that says the rest are not logged. Game thread only, one instance per call site.
class LogCapped {
public:
	enum class Say { Line, Summary, Quiet };

	auto First(uint64_t key) noexcept -> Say {
		for (size_t i = 0; i < count_; ++i) {
			if (keys_[i] == key) {
				return Say::Quiet;
			}
		}
		if (count_ < Size) {
			keys_[count_++] = key;
			return Say::Line;
		}
		if (summarized_) {
			return Say::Quiet;
		}
		summarized_ = true;
		return Say::Summary;
	}

private:
	static constexpr size_t Size = 64;
	uint64_t keys_[Size] = {};
	size_t count_ = 0;
	bool summarized_ = false;
};

constexpr auto Key(uint32_t a, uint32_t b) noexcept -> uint64_t {
	return (static_cast<uint64_t>(a) << 32) | b | (a == 0 && b == 0 ? 1u : 0u);
}

}  // namespace pd2

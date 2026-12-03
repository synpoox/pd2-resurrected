// Merge shipped model records into D2RLoader's cache before model preparation (#2732, #2736).
#pragma once

#include <charconv>
#include <cctype>
#include <cstddef>
#include <cstdint>
#include <map>
#include <string>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <vector>

namespace pd2::lod_records {

enum class Result { Merged, Current, BadRoot, BadShipped };

struct Changes {
	size_t added = 0;
	size_t replaced = 0;
};

inline auto Lower(std::string_view path) -> std::string {
	std::string out(path);
	for (char& c : out) {
		c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
	}
	return out;
}

// Read record boundaries without reserializing the loader's unrelated data.
class Reader {
public:
	explicit Reader(std::string_view text) : text_(text) {}

	auto Position() -> size_t {
		at_ = text_.find_first_not_of(" \t\r\n", at_);
		if (at_ == text_.npos) at_ = text_.size();
		return at_;
	}

	auto End() const -> size_t { return at_; }

	auto Take(char token) -> bool {
		if (Position() == text_.size() || text_[at_] != token) return false;
		++at_;
		return true;
	}

	auto String(std::string_view& value) -> bool {
		if (!Take('"')) return false;
		const size_t start = at_;
		while (at_ < text_.size()) {
			const unsigned char c = text_[at_++];
			if (c == '"') {
				value = text_.substr(start, at_ - start - 1);
				return true;
			}
			if (c < 0x20) return false;
			if (c != '\\') continue;
			if (at_ == text_.size()) return false;
			const char escaped = text_[at_++];
			if (escaped == 'u') {
				for (int i = 0; i < 4; ++i) {
					if (at_ == text_.size() || !std::isxdigit(static_cast<unsigned char>(text_[at_++]))) return false;
				}
			} else if (std::string_view("\"\\/bfnrt").find(escaped) == text_.npos) {
				return false;
			}
		}
		return false;
	}

	template <class ReadElement>
	auto Array(ReadElement read) -> bool {
		if (!Take('[')) return false;
		if (Take(']')) return true;
		do {
			if (!read()) return false;
		} while (Take(','));
		return Take(']');
	}

	template <class ReadMember>
	auto Object(ReadMember read) -> bool {
		if (!Take('{')) return false;
		if (Take('}')) return true;
		do {
			std::string_view key;
			if (!String(key) || !Take(':') || !read(key)) return false;
		} while (Take(','));
		return Take('}');
	}

	auto Unsigned(uint32_t& value, bool& seen) -> bool {
		if (seen || Position() == text_.size()) return false;
		const char* start = text_.data() + at_;
		const auto result = std::from_chars(start, text_.data() + text_.size(), value);
		if (result.ec != std::errc{} || (*start == '0' && result.ptr != start + 1)) return false;
		at_ += result.ptr - start;
		seen = true;
		return true;
	}

	auto SkipValue(unsigned depth = 0) -> bool {
		if (depth == 32 || Position() == text_.size()) return false;
		switch (text_[at_]) {
		case '{': return Object([&](std::string_view) { return SkipValue(depth + 1); });
		case '[': return Array([&] { return SkipValue(depth + 1); });
		case '"': {
			std::string_view unused;
			return String(unused);
		}
		case 't': return Literal("true");
		case 'f': return Literal("false");
		case 'n': return Literal("null");
		default: return Number();
		}
	}

private:
	auto Literal(std::string_view value) -> bool {
		if (text_.substr(at_, value.size()) != value) return false;
		at_ += value.size();
		return true;
	}

	auto Digits() -> bool {
		const size_t start = at_;
		while (at_ < text_.size() && text_[at_] >= '0' && text_[at_] <= '9') ++at_;
		return at_ != start;
	}

	auto Number() -> bool {
		Literal("-");
		if (!Literal("0") && !Digits()) return false;
		if (Literal(".") && !Digits()) return false;
		if (Literal("e") || Literal("E")) {
			if (!Literal("+")) Literal("-");
			if (!Digits()) return false;
		}
		return true;
	}

	std::string_view text_;
	size_t at_ = 0;
};

struct Record {
	std::string_view text;
	std::string_view path;
	std::map<uint32_t, std::pair<uint32_t, uint32_t>> lods;
};

inline auto ReadRecord(Reader& reader, Record& record) -> bool {
	bool hasLods = false;
	return reader.Object([&](std::string_view key) {
		if (key.find('\\') != key.npos) return false;
		if (key == "path") {
			return record.path.empty() && reader.String(record.path) && !record.path.empty() &&
			       record.path.find('\\') == record.path.npos;
		}
		if (key != "lods") return reader.SkipValue();
		if (hasLods) return false;
		hasLods = true;
		return reader.Array([&] {
			uint32_t lod = 0, size = 0, crc = 0;
			bool hasLod = false, hasSize = false, hasCrc = false;
			const bool fields = reader.Object([&](std::string_view field) {
				if (field.find('\\') != field.npos) return false;
				if (field == "lod") return reader.Unsigned(lod, hasLod);
				if (field == "file_size") return reader.Unsigned(size, hasSize);
				if (field == "file_crc") return reader.Unsigned(crc, hasCrc);
				return reader.SkipValue();
			});
			return fields && hasLod && hasSize && hasCrc && record.lods.emplace(lod, std::pair{size, crc}).second;
		});
	}) && !record.path.empty() && hasLods;
}

inline auto ReadRecords(std::string_view body, std::vector<Record>& records, size_t& insertAt) -> bool {
	Reader reader(body);
	std::string_view key;
	if (!reader.Take('{') || !reader.String(key) || key != "models" || !reader.Take(':')) return false;
	insertAt = reader.Position() + 1;
	const bool ok = reader.Array([&] {
		const size_t start = reader.Position();
		Record record;
		if (!ReadRecord(reader, record)) return false;
		insertAt = reader.End();
		record.text = body.substr(start, insertAt - start);
		records.push_back(std::move(record));
		return true;
	});
	return ok && reader.Take('}') && reader.Position() == body.size();
}

// Emit only after both inputs have been read. Current leaves the output untouched.
inline auto Merge(std::string_view root, std::string_view shipped, std::string* out, Changes* changes) -> Result {
	*changes = {};
	const std::string_view bom = "\xEF\xBB\xBF";
	const auto body = root.starts_with(bom) ? root.substr(bom.size()) : root;
	const bool absent = body.find_first_not_of(" \t\r\n") == body.npos;
	std::vector<Record> existing;
	std::vector<Record> incoming;
	size_t insertAt = 0, unused = 0;
	if (!absent && !ReadRecords(body, existing, insertAt)) return Result::BadRoot;
	if (!ReadRecords(shipped, incoming, unused)) return Result::BadShipped;

	std::unordered_map<std::string, const Record*> byPath;
	for (const auto& record : incoming) {
		byPath.try_emplace(Lower(record.path), &record);
	}
	std::vector<std::pair<std::string_view, std::string_view>> replacements;
	for (const auto& record : existing) {
		const auto it = byPath.find(Lower(record.path));
		if (it == byPath.end()) continue;
		if (record.lods != it->second->lods) replacements.emplace_back(record.text, it->second->text);
		// Only the first record for this path is used by the loader.
		byPath.erase(it);
	}

	std::string add;
	for (const auto& record : incoming) {
		const auto it = byPath.find(Lower(record.path));
		if (it == byPath.end()) continue;
		add += add.empty() && existing.empty() ? "\n\t\t" : ",\n\t\t";
		add.append(record.text);
		++changes->added;
		byPath.erase(it);
	}
	changes->replaced = replacements.size();
	if (add.empty() && replacements.empty()) return Result::Current;
	if (absent) {
		*out = "{\n\t\"models\": [" + add + "\n\t]\n}\n";
		return Result::Merged;
	}

	out->assign(root.substr(0, root.size() - body.size()));
	size_t cursor = 0;
	for (const auto& [before, after] : replacements) {
		const size_t start = before.data() - body.data();
		out->append(body.substr(cursor, start - cursor));
		out->append(after);
		cursor = start + before.size();
	}
	out->append(body.substr(cursor, insertAt - cursor));
	out->append(add);
	out->append(body.substr(insertAt));
	return Result::Merged;
}

}  // namespace pd2::lod_records

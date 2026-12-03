// The add-only merge of the mod's model records into D2RLoader's saved ones (#2732). No engine types, so
// tests/lod_records_check.cpp builds it on the host.
//
// `root` is <game>/d2rloader/data/model_lod_records.json as the loader writes it: { "models": [ {...}, ... ] }, maybe
// with a UTF-8 BOM ("" when the file is absent). `shipped` is tools/model_lod_records.py's output: one model object per
// line. The merge keeps `root` byte for byte and inserts only the shipped models whose path (any case: the loader keys
// a record by the lower-case path's hash, and the first one wins) root does not already have.
#pragma once

#include <cctype>
#include <cstddef>
#include <string>
#include <string_view>
#include <unordered_set>

namespace pd2::lod_records {

enum class Result { Merged, Current, BadRoot, BadShipped };

inline auto Lower(std::string_view s) -> std::string {
	std::string out(s);
	for (char& c : out) {
		c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
	}
	return out;
}

// The value of the first "path" key at or after `from` in `text`, or false (none, or an escape we do not read).
inline auto NextPath(std::string_view text, size_t& from, std::string_view* path) -> bool {
	for (size_t at; (at = text.find("\"path\"", from)) != std::string_view::npos;) {
		size_t p = at + 6;
		while (p < text.size() && std::isspace(static_cast<unsigned char>(text[p]))) ++p;
		if (p >= text.size() || text[p] != ':') {
			from = at + 6;
			continue;
		}
		++p;
		while (p < text.size() && std::isspace(static_cast<unsigned char>(text[p]))) ++p;
		if (p >= text.size() || text[p] != '"') {
			return false;
		}
		const size_t end = text.find('"', p + 1);
		if (end == std::string_view::npos || text.substr(p + 1, end - p - 1).find('\\') != std::string_view::npos) {
			return false;
		}
		*path = text.substr(p + 1, end - p - 1);
		from = end + 1;
		return true;
	}
	return false;
}

// Merged: `*out` is the new file and `*added` the models added. Current: nothing missing, `*out` untouched.
inline auto Merge(std::string_view root, std::string_view shipped, std::string* out, size_t* added) -> Result {
	*added = 0;
	const bool bom = root.substr(0, 3) == "\xEF\xBB\xBF";
	std::string_view body = bom ? root.substr(3) : root;
	auto skipWs = [](std::string_view s, size_t p) {
		while (p < s.size() && std::isspace(static_cast<unsigned char>(s[p]))) ++p;
		return p;
	};
	size_t open = 0, close = 0;   // the models array's '[' and ']' in body
	bool empty = true;
	std::unordered_set<std::string> have;
	if (skipWs(body, 0) < body.size()) {
		size_t p = skipWs(body, 0);
		if (body[p] != '{') return Result::BadRoot;
		p = skipWs(body, p + 1);
		if (body.substr(p, 8) != "\"models\"") return Result::BadRoot;
		p = skipWs(body, p + 8);
		if (p >= body.size() || body[p] != ':') return Result::BadRoot;
		p = skipWs(body, p + 1);
		if (p >= body.size() || body[p] != '[') return Result::BadRoot;
		open = p;
		size_t q = body.find_last_not_of(" \t\r\n");
		if (q == std::string_view::npos || body[q] != '}') return Result::BadRoot;
		q = body.find_last_not_of(" \t\r\n", q - 1);
		if (q == std::string_view::npos || q <= open || body[q] != ']') return Result::BadRoot;
		close = q;
		empty = skipWs(body, open + 1) == close;
		const std::string_view models = body.substr(open + 1, close - open - 1);
		size_t count = 0;   // every model object has a path
		for (size_t d = 0, depth = 0; d < models.size(); ++d) {
			if (models[d] == '"') {
				d = models.find('"', d + 1);
				if (d == std::string_view::npos) return Result::BadRoot;
			} else if (models[d] == '{' && depth++ == 0) {
				++count;
			} else if (models[d] == '}' && depth-- == 0) {
				return Result::BadRoot;
			}
		}
		std::string_view path;
		size_t paths = 0;
		for (size_t from = 0; NextPath(models, from, &path); ++paths) {
			have.insert(Lower(path));
		}
		// one readable path per model, else a path it stopped at (an escape) would come in again as a duplicate
		if (paths != count) return Result::BadRoot;
	}
	std::string add;
	for (size_t at = 0; at < shipped.size();) {
		size_t nl = shipped.find('\n', at);
		if (nl == std::string_view::npos) nl = shipped.size();
		std::string_view line = shipped.substr(at, nl - at);
		at = nl + 1;
		while (!line.empty() && (line.back() == '\r' || line.back() == ',' || line.back() == ' ')) line.remove_suffix(1);
		if (line.empty() || line.front() != '{' || line.substr(0, 9) == "{\"models\"") {
			continue;   // the {"models": [ and ]} lines
		}
		std::string_view path;
		size_t from = 0;
		if (line.back() != '}' || !NextPath(line, from, &path)) return Result::BadShipped;
		if (!have.insert(Lower(path)).second) continue;
		add += add.empty() && empty ? "\n\t\t" : ",\n\t\t";
		add.append(line);
		++*added;
	}
	if (*added == 0) return Result::Current;
	if (body.empty() || skipWs(body, 0) == body.size()) {
		*out = "{\n\t\"models\": [" + add + "\n\t]\n}\n";
		return Result::Merged;
	}
	// after the last model (or the '['), before the whitespace that closes the array
	const size_t cut = empty ? open + 1 : body.find_last_not_of(" \t\r\n", close - 1) + 1;
	out->assign(root.substr(0, (bom ? 3 : 0) + cut));
	out->append(add);
	out->append(body.substr(cut));
	return Result::Merged;
}

}  // namespace pd2::lod_records

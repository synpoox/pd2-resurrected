// Host self-check of plugin/common/lod_records.h.
#include "lod_records.h"

#include <cstdio>
#include <string>

using pd2::lod_records::Changes;
using pd2::lod_records::Merge;
using pd2::lod_records::Result;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

int main() {
	const std::string current = R"({"path":"data/hd/A.model","model_type":1,"lods":[{"lod":0,"file_size":10,"file_crc":4294967295},{"lod":2,"file_size":20,"file_crc":4}]})";
	const std::string loader = R"({
			"path": "data/hd/a.model",
			"lods": [
				{"file_crc": 4, "lod": 2, "file_size": 20},
				{"file_size": 10, "lod": 0, "file_crc": 4294967295}
			],
			"model_type": 256
		})";
	const std::string unrelated = R"({"path":"data/hd/stock.model","lods":[],"extra":"quote\" and braces {}"})";
	const std::string added = R"({"path":"data/hd/new.model","lods":[{"lod":0,"file_size":8,"file_crc":7}]})";
	const std::string prefix = "\xEF\xBB\xBF{\n\t\"models\": [\n\t\t";
	const std::string suffix = "\n\t]\n}\n";
	const std::string root = prefix + loader + ",\n\t\t" + unrelated + suffix;
	const std::string shipped = "{\"models\": [\n" + current + ",\n" + added + "\n]}\n";
	std::string out;
	Changes changes;

	CHECK("add only missing models, preserve matching LODs across case, whitespace and order",
	      Merge(root, shipped, &out, &changes) == Result::Merged && changes.added == 1 && changes.replaced == 0 &&
	      out == prefix + loader + ",\n\t\t" + unrelated + ",\n\t\t" + added + suffix);

	const std::string expected = prefix + current + ",\n\t\t" + unrelated + ",\n\t\t" + added + suffix;
	auto checkStale = [&](std::string stale) {
		return Merge(stale, shipped, &out, &changes) == Result::Merged && changes.added == 1 &&
		       changes.replaced == 1 && out == expected;
	};
	std::string stale = root;
	stale.replace(stale.find("\"file_size\": 20"), 15, "\"file_size\": 21");
	CHECK("replace the whole record on a size-only mismatch in a secondary LOD", checkStale(stale));
	stale = root;
	stale.replace(stale.find("\"file_crc\": 4"), 13, "\"file_crc\": 5");
	CHECK("replace the whole record on a CRC-only mismatch in a secondary LOD", checkStale(stale));
	stale = root;
	const std::string oldLod = "{\"file_crc\": 4, \"lod\": 2, \"file_size\": 20},";
	stale.erase(stale.find(oldLod), oldLod.size());
	CHECK("replace when an LOD is missing", checkStale(stale));

	const std::string onlyCurrent = "{\"models\":[" + current + "]}";
	const std::string rootWithoutNew = prefix + loader + suffix;
	CHECK("refresh a stale last record with no additions",
	      Merge(rootWithoutNew.substr(0, rootWithoutNew.find("\"file_size\": 20")) + "\"file_size\": 21" +
	                rootWithoutNew.substr(rootWithoutNew.find("\"file_size\": 20") + 15),
	            onlyCurrent, &out, &changes) == Result::Merged &&
	      changes.added == 0 && changes.replaced == 1 && out == prefix + current + suffix);

	out = "unchanged";
	CHECK("second merge is current and leaves output untouched",
	      Merge(expected, shipped, &out, &changes) == Result::Current && changes.added == 0 &&
	      changes.replaced == 0 && out == "unchanged");

	CHECK("missing cache: add all records", Merge("", shipped, &out, &changes) == Result::Merged &&
	      changes.added == 2 && out == "{\n\t\"models\": [\n\t\t" + current + ",\n\t\t" + added + suffix);
	CHECK("empty array keeps the BOM", Merge("\xEF\xBB\xBF{\"models\": []}", onlyCurrent, &out, &changes) == Result::Merged &&
	      changes.added == 1 && out == "\xEF\xBB\xBF{\"models\": [\n\t\t" + current + "]}");
	CHECK("duplicate shipped paths use the first record",
	      Merge("", "{\"models\":[" + current + "," + loader + "]}", &out, &changes) == Result::Merged &&
	      changes.added == 1 && out == "{\n\t\"models\": [\n\t\t" + current + suffix);

	out = "unchanged";
	CHECK("unknown top-level shape", Merge("{\"version\":2,\"models\":[]}", shipped, &out, &changes) == Result::BadRoot);
	CHECK("truncated root", Merge(root.substr(0, root.size() / 2), shipped, &out, &changes) == Result::BadRoot);
	CHECK("root model without a path", Merge("{\"models\":[{\"lods\":[]}]}", shipped, &out, &changes) == Result::BadRoot);
	CHECK("unreadable path after a good one",
	      Merge("{\"models\":[" + loader + ",{\"path\":\"data/hd/b\\u002emodel\",\"lods\":[]}]}", shipped, &out, &changes) == Result::BadRoot);
	CHECK("escaped schema key cannot alias a model path",
	      Merge(R"({"models":[{"path":"a","\u0070ath":"b","lods":[]}]})", shipped,
	            &out, &changes) == Result::BadRoot && out == "unchanged");
	CHECK("escaped schema key cannot alias a shipped CRC",
	      Merge(root, R"({"models":[{"path":"a","lods":[{"lod":0,"file_size":1,"file_crc":2,"file_\u0063rc":3}]}]})",
	            &out, &changes) == Result::BadShipped && out == "unchanged");
	CHECK("bad shipped fingerprint leaves output untouched",
	      Merge(root, "{\"models\":[" + current + ",{\"path\":\"bad\",\"lods\":[{\"lod\":0,\"file_size\":1,\"file_crc\":null}]}]}",
	            &out, &changes) == Result::BadShipped && out == "unchanged");
	CHECK("malformed root after stale record leaves output untouched",
	      Merge(stale.substr(0, stale.rfind(']')) + ",]}", shipped, &out, &changes) == Result::BadRoot && out == "unchanged");

	std::printf("%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

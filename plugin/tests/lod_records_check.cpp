// Host self-check of plugin/common/lod_records.h (#2732): the add-only merge of the mod's model records.
//   cmake -S plugin -B plugin/build-checks -A x64 && cmake --build plugin/build-checks --config Release --target lod_records_check
#include "lod_records.h"

#include <cstdio>
#include <string>

using pd2::lod_records::Merge;
using pd2::lod_records::Result;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

// As D2RLoader 1.4 writes it (tabs, one key per line)
static const std::string kRoot =
	"{\n\t\"models\": [\n\t\t{\n\t\t\t\"path\": \"data/hd/a.model\",\n\t\t\t\"model_type\": 256,\n\t\t\t\"lods\": [\n\t\t\t\t{\n"
	"\t\t\t\t\t\"lod\": 0,\n\t\t\t\t\t\"meshes\": [\n\t\t\t\t\t\t\"00ff\"\n\t\t\t\t\t]\n\t\t\t\t}\n\t\t\t]\n\t\t}\n\t]\n}\n";
// As tools/model_lod_records.py writes it
static const std::string kShipped =
	"{\"models\": [\n{\"path\":\"data/hd/A.model\",\"model_type\":1,\"lods\":[]},\n"
	"{\"path\":\"data/hd/b.model\",\"model_type\":2,\"lods\":[{\"lod\":0,\"meshes\":[\"11\"]}]}\n]}\n";
static const std::string kB = "{\"path\":\"data/hd/b.model\",\"model_type\":2,\"lods\":[{\"lod\":0,\"meshes\":[\"11\"]}]}";

int main() {
	std::string out;
	size_t added = 0;

	CHECK("adds only the missing model, keeps root's own (case-blind key)", Merge(kRoot, kShipped, &out, &added) == Result::Merged && added == 1);
	const size_t last = kRoot.rfind("\t\t}");
	CHECK("root kept byte for byte, model inserted after its last one",
	      out == kRoot.substr(0, last + 3) + ",\n\t\t" + kB + kRoot.substr(last + 3));

	std::string again;
	CHECK("a second merge is current (no write)", Merge(out, kShipped, &again, &added) == Result::Current && added == 0 && again.empty());

	CHECK("no root file: a new one with every model", Merge("", kShipped, &out, &added) == Result::Merged && added == 2 &&
	      out == "{\n\t\"models\": [\n\t\t{\"path\":\"data/hd/A.model\",\"model_type\":1,\"lods\":[]},\n\t\t" + kB + "\n\t]\n}\n");

	const std::string bom = "\xEF\xBB\xBF{\"models\": []}";
	CHECK("BOM kept, empty array filled", Merge(bom, kShipped, &out, &added) == Result::Merged && added == 2 &&
	      out == "\xEF\xBB\xBF{\"models\": [\n\t\t{\"path\":\"data/hd/A.model\",\"model_type\":1,\"lods\":[]},\n\t\t" + kB + "]}");

	CHECK("unknown top-level shape", Merge("{\"version\": 2, \"models\": []}", kShipped, &out, &added) == Result::BadRoot);
	CHECK("truncated root", Merge(kRoot.substr(0, kRoot.size() / 2), kShipped, &out, &added) == Result::BadRoot);
	CHECK("root model without a path", Merge("{\"models\": [{\"p\": 1}]}", kShipped, &out, &added) == Result::BadRoot);
	CHECK("unreadable path after a good one: no merge (no duplicates)",
	      Merge("{\"models\": [{\"path\": \"data/hd/x.model\"}, {\"path\": \"data/hd/b\\u002emodel\"}]}", kShipped, &out, &added) == Result::BadRoot);
	CHECK("escaped path",Merge("{\"models\": [{\"path\": \"a\\\\b\"}]}", kShipped, &out, &added) == Result::BadRoot);
	CHECK("bad shipped line", Merge(kRoot, "{\"models\": [\n{\"model_type\":1}\n]}\n", &out, &added) == Result::BadShipped);
	CHECK("duplicate shipped path added once", Merge("", "{\"models\": [\n{\"path\":\"x\"},\n{\"path\":\"X\"}\n]}\n", &out, &added) == Result::Merged && added == 1);

	std::printf("%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

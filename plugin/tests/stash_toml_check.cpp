// Host self-check of plugin/common/stash_toml.h (#1808): the add_shared_tabs rewrite.
//   cmake -S plugin -B plugin/build-checks -A x64 && cmake --build plugin/build-checks --config Release --target stash_toml_check
#include "stash_home.h"
#include "stash_toml.h"

#include <cstdio>
#include <filesystem>
#include <fstream>
#include <string>

using pd2::stash_toml::WithExtraTabs;
using pd2::stash_toml::WithStashKey;

static int g_pass = 0, g_fail = 0;
#define CHECK(name, cond) do { if (cond) { ++g_pass; std::printf("PASS  %s\n", name); } else { ++g_fail; std::printf("FAIL  %s\n", name); } } while (0)

// #2618: how many lines of `text` set `key` (bare or quoted) in `[d2rcore.stash]`; TOML rejects a file where that is above 1
static auto LiveKeys(const std::string& text, const char* key) -> int {
	int count = 0;
	bool inStash = false;
	for (size_t at = 0; at < text.size();) {
		const size_t nl = text.find('\n', at);
		const std::string line = text.substr(at, nl == std::string::npos ? std::string::npos : nl - at);
		at = nl == std::string::npos ? text.size() : nl + 1;
		if (const int32_t section = pd2::stash_toml::SectionOf(line.c_str()); section >= 0) {
			inStash = section == 1;
		} else if (inStash && pd2::stash_toml::IsKeyLine(line.c_str(), key)) {
			++count;
		}
	}
	return count;
}

// `text` written to a temp file and read back with ReadKey
static auto ReadBack(const std::string& text, const char* key) -> int32_t {
	const std::filesystem::path path = std::filesystem::temp_directory_path() / "pd2r_stash_toml_check.toml";
	std::ofstream(path, std::ios::binary) << text;
	const int32_t value = pd2::stash_toml::ReadKey(path.wstring(), key);
	std::filesystem::remove(path);
	return value;
}

int main() {
	// #1854: the extra tabs the self-heal writes reach every reserved page in every game mode (3 stock pages Classic/LoD, 5 RotW)
	CHECK("Classic/LoD reach Bossing", pd2::affinity::MinStockSharedPages + pd2::affinity::RequiredExtraTabs > pd2::affinity::BossingPage);
	CHECK("RotW reaches Bossing", pd2::affinity::VanillaSharedPages + pd2::affinity::RequiredExtraTabs > pd2::affinity::BossingPage);
	CHECK("commented key goes live", WithExtraTabs("[a]\nx = 1\n[d2rcore.stash]\n# add_shared_tabs = 0\nset_materials_limit = 9\n[b]\n",
	                                                15) == "[a]\nx = 1\n[d2rcore.stash]\nadd_shared_tabs = 15\nset_materials_limit = 9\n[b]\n");
	CHECK("live key gets the value", WithExtraTabs("[d2rcore.stash]\nadd_shared_tabs = 0\n", 15) == "[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("missing key is added under the header", WithExtraTabs("[d2rcore.stash]\nset_materials_limit = 9\n", 15) ==
	                                                   "[d2rcore.stash]\nadd_shared_tabs = 15\nset_materials_limit = 9\n");
	CHECK("missing section is appended", WithExtraTabs("[a]\nx = 1\n", 15) == "[a]\nx = 1\n\n[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("empty file", WithExtraTabs("", 15) == "[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("a key in another section is left alone", WithExtraTabs("[a]\n# add_shared_tabs = 0\n[d2rcore.stash]\n", 15) ==
	                                                    "[a]\n# add_shared_tabs = 0\n[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("CRLF is kept", WithExtraTabs("[d2rcore.stash]\r\n# add_shared_tabs = 0\r\nx = 1\r\n", 15) == "[d2rcore.stash]\r\nadd_shared_tabs = 15\r\nx = 1\r\n");
	CHECK("CRLF section appended", WithExtraTabs("[a]\r\nx = 1\r\n", 15) == "[a]\r\nx = 1\r\n\r\n[d2rcore.stash]\r\nadd_shared_tabs = 15\r\n");
	CHECK("one header only", [] {
		const std::string out = WithExtraTabs("[d2rcore.stash]\n", 15);
		return out.find("[d2rcore.stash]") == out.rfind("[d2rcore.stash]");
	}());
	CHECK("a string value is replaced, no duplicate key", WithExtraTabs("[d2rcore.stash]\nadd_shared_tabs = \"3\"\n", 15) == "[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("a hex or signed value is replaced", WithExtraTabs("[d2rcore.stash]\nadd_shared_tabs=0x0F\n", 15) == "[d2rcore.stash]\nadd_shared_tabs = 15\n" &&
	                                           WithExtraTabs("[d2rcore.stash]\nadd_shared_tabs = +15\n", 15) == "[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("a BOM stays and the section is found", WithExtraTabs("\xEF\xBB\xBF[d2rcore.stash]\n# add_shared_tabs = 0\n", 15) ==
	                                                  "\xEF\xBB\xBF[d2rcore.stash]\nadd_shared_tabs = 15\n");
	CHECK("a spaced header is left to the player", WithExtraTabs("[ d2rcore.stash ]\nx = 1\n", 15).empty());
	CHECK("an inline table is left to the player", WithExtraTabs("[d2rcore]\nstash = { add_shared_tabs = 0 }\n", 15).empty());
	CHECK("a comment mentioning stash is no block", !WithExtraTabs("# the stash\n[a]\n", 15).empty());
	CHECK("a commented set_materials_limit goes live (#2182)", WithStashKey("[d2rcore.stash]\nadd_shared_tabs = 17\n# set_materials_limit = 99\n", "set_materials_limit", 255) ==
	                                                               "[d2rcore.stash]\nadd_shared_tabs = 17\nset_materials_limit = 255\n");
	CHECK("a live set_materials_limit of 99 gets 255", WithStashKey("[d2rcore.stash]\nset_materials_limit = 99\n", "set_materials_limit", 255) == "[d2rcore.stash]\nset_materials_limit = 255\n");
	CHECK("add_shared_tabs is not mistaken for set_materials_limit", WithStashKey("[d2rcore.stash]\nadd_shared_tabs = 17\n", "set_materials_limit", 255) ==
	                                                                     "[d2rcore.stash]\nset_materials_limit = 255\nadd_shared_tabs = 17\n");
	// #2618: TOML's quoted keys ("key" and 'key') are the same key: read, and replaced in place, never a second bare copy
	for (const char* key : {"add_shared_tabs", "set_materials_limit"}) {
		for (const char* form : {"\"%s\"", "'%s'"}) {
			char quoted[64];
			std::snprintf(quoted, sizeof quoted, form, key);
			const std::string set = std::string("[a]\nx = 1\n[d2rcore.stash]\n") + quoted + " = 255 # kept\n[b]\ny = 2\n";
			const std::string low = std::string("[a]\nx = 1\n[d2rcore.stash]\n") + quoted + " = 3\n[b]\ny = 2\n";
			const std::string fixed = WithStashKey(low, key, 255);
			const std::string name = std::string(quoted) + ": ";
			CHECK((name + "read at the desired value").c_str(), ReadBack(set, key) == 255);
			CHECK((name + "read below it").c_str(), ReadBack(low, key) == 3);
			CHECK((name + "rewrite replaces the quoted line, one live key").c_str(),
			      fixed == "[a]\nx = 1\n[d2rcore.stash]\n" + std::string(key) + " = 255\n[b]\ny = 2\n" && LiveKeys(fixed, key) == 1);
			CHECK((name + "a commented quoted key goes live").c_str(),
			      WithStashKey(std::string("[d2rcore.stash]\n# ") + quoted + " = 0\n", key, 255) == "[d2rcore.stash]\n" + std::string(key) + " = 255\n");
		}
	}
	CHECK("a longer key with the same prefix is not the key", LiveKeys(WithExtraTabs("[d2rcore.stash]\nadd_shared_tabs2 = 1\n", 15), "add_shared_tabs") == 1);
	CHECK("mismatched quotes are not the key", ReadBack("[d2rcore.stash]\n\"add_shared_tabs' = 4\n", "add_shared_tabs") == -1);
	std::printf("%d passed, %d failed\n", g_pass, g_fail);
	return g_fail == 0 ? 0 : 1;
}

// Host self-check of common/set_home.h (#1144).
//   cmake -S plugin -B plugin/build -A x64 && cmake --build plugin/build --config Release --target set_home_check
#include "set_home.h"

#include <cstdio>
#include <cstring>

int main() {
	using namespace pd2::sethome;
	int fail = 0;
	const auto check = [&](const char* name, bool ok) { std::printf("%s  %s\n", ok ? "PASS" : "FAIL", name); fail += ok ? 0 : 1; };
	check("0-5 parse", ParseAct("0") == 0 && ParseAct("2") == 2 && ParseAct("5") == 5);
	check("spaces round it", ParseAct("  3 ") == 3);
	check("empty, 6, -1, 12, text and two numbers are invalid",
	      ParseAct("") == Invalid && ParseAct("6") == Invalid && ParseAct("-1") == Invalid && ParseAct("12") == Invalid &&
	          ParseAct("two") == Invalid && ParseAct("2 3") == Invalid && ParseAct(nullptr) == Invalid);
	check("PD2's reached-act quests", ReachedQuest(0) == -1 && ReachedQuest(1) == 7 && ReachedQuest(2) == 15 &&
	                                      ReachedQuest(3) == 23 && ReachedQuest(4) == 28 && ReachedQuest(5) == -2);
	check("names", SafeName("Lutbag") && SafeName("a_b-c") && !SafeName("x") && !SafeName("..\\x") &&
	                   !SafeName("a/b") && !SafeName("") && !SafeName(nullptr) && !SafeName("abcdefghijklmnop") && !SafeName("Con") && !SafeName("nUL") &&
	                   SafeName("Cone") && SafeName("Bob"));
	check("stored digit", ReadStored("2", 1) == 2 && ReadStored("5\r\n", 3) == 5 && ReadStored("0", 1) == 0 &&
	                          ReadStored("9", 1) == 0 && ReadStored("", 0) == 0);
	char path[64];
	check("savepath", SavePath("{\"name\":\"x\",\"savepath\": \"PD2R/\"}", path, sizeof(path)) && std::strcmp(path, "PD2R") == 0);
	check("savepath with a folder", SavePath("{\"savepath\":\"a/b\\\\c\"}", path, sizeof(path)) && std::strcmp(path, "a\\b\\c") == 0);
	check("no savepath is retail", SavePath("{\"name\":\"x\"}", path, sizeof(path)) && path[0] == '\0');
	check("too long or unterminated fails", !SavePath("{\"savepath\":\"abc", path, sizeof(path)) &&
	                                            !SavePath("{\"savepath\":\"abcdef\"}", path, 4) && path[0] == '\0');
	std::printf(fail == 0 ? "all passed\n" : "%d failed\n", fail);
	return fail == 0 ? 0 : 1;
}

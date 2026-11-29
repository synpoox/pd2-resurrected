// Placements of one encounter (#947): a private author edits this file only (docs/cartographer/contracts.md).
#include "placements.h"

#include <iterator>

namespace {
using placements::Source;
// Diablo Clone (#958): level 145 is Cartographer's 1x1 Wilderness (Swamp) arena (arenas.txt). Its
// spots (centre, the souls) are named in arenaspots.txt and read through cartographer.arena.v1 (core-events arena_spots.h),
// so it holds no places here.
// dclonefort (#2328): level 170, PD2's own Pandemonium Fortress (UberDiabloLvl.ds1, PD2 level 137) as a native level
// from PD2R's tables (levels.txt, lvlprest.txt), no Cartographer arena, so it is not Private: these places own its spots
// and its spawns (arg: merged monstats class). Fight units are PD2's DS1 monster presets at world subtile
// (15000 + x, 6500 + y), the same as PD2's (OffsetX/Y 3000/1300 as PD2 137): uberdiablonew at PD2's arena centre
// (15129, 6548, uber-bosses-dll.md section 5) and its nine ubertrappedsoul1-5. The DS1's own objects are cleared (#2321).
// `arrival` is the interior floor tile farthest from every fight unit (tile 27, 4).
const placements::Binding bindings[] = {
	{"dclone", 145, 145, Source::Private, true, true},
	{"dclonefort", 170, 170, Source::Vanilla, true, true},
};
const placements::Place places[] = {
	{"dclonefort", "centre", 15129, 6548, 0, 0, 806},
	{"dclonefort", "arrival", 15137, 6522, 0, 0, 0},
	{"dclonefort", "soul0", 15143, 6537, 0, 0, 807},
	{"dclonefort", "soul1", 15118, 6563, 0, 0, 808},
	{"dclonefort", "soul2", 15121, 6533, 0, 0, 809},
	{"dclonefort", "soul3", 15142, 6562, 0, 0, 810},
	{"dclonefort", "soul4", 15114, 6545, 0, 0, 811},
	{"dclonefort", "soul5", 15106, 6520, 0, 0, 808},
	{"dclonefort", "soul6", 15157, 6517, 0, 0, 808},
	{"dclonefort", "soul7", 15106, 6578, 0, 0, 808},
	{"dclonefort", "soul8", 15156, 6575, 0, 0, 808},
};
const placements::Reg reg(bindings, std::size(bindings), places, std::size(places));
}  // namespace

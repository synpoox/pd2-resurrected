// Placements of one encounter (#947): a private author edits this file only (docs/cartographer/contracts.md).
#include "placements.h"

#include <iterator>

namespace {
using placements::Source;
// Diablo Clone (#958): level 145 is Cartographer's 1x1 Wilderness (Swamp) arena (arenas.txt). Its
// spots (centre, the souls) are named in arenaspots.txt and read through cartographer.arena.v1 (core-events arena_spots.h),
// so it holds no places here.
// dclonefort (#2328): level 170, PD2's own Pandemonium Fortress (UberDiabloLvl.ds1, PD2 level 137) as a native level
// from PD2R's tables (levels.txt, lvlprest.txt), no Cartographer arena, so it is not Private: these places own its spots.
// Its fight units (uberdiablonew and nine ubertrappedsoul1-5) are the DS1's own monster presets (#2369, Act IV monpreset
// rows 29-34), at world subtile (15000 + x, 6500 + y) as PD2's (OffsetX/Y 3000/1300 as PD2 137): uberdiablonew at PD2's
// arena centre (15129, 6548, uber-bosses-dll.md section 5). `arrival` is the interior floor tile farthest from every
// fight unit (tile 27, 4).
const placements::Binding bindings[] = {
	{"dclone", 145, 145, Source::Private, true, true},
	{"dclonefort", 170, 170, Source::Vanilla, true, true},
};
const placements::Place places[] = {
	{"dclonefort", "centre", 15129, 6548, 0, 0, 0},
	{"dclonefort", "arrival", 15137, 6522, 0, 0, 0},
};
const placements::Reg reg(bindings, std::size(bindings), places, std::size(places));
}  // namespace

// core-ui's "palette" part: legacy graphics, a level entered without a load screen draws in its own palette (#296).
// level_palette is plugin-common's (toolkit), so its part registers here. A native hook: it needs the known image.
#include "../core-events/part_registry.h"
#include "level_palette.h"

namespace {

PartReg g_part(60, "palette", level_palette::Install);
CountersReg g_counters(30, level_palette::Counters);

}  // namespace

// Ubers: the parts and status counters this lane installs, registered by order (parts.h; #943).
// New parts register here or in a sibling file of this folder and never edit plugin.cpp. Orders are one global sequence.
#include "part_registry.h"

#include "altar_panel.h"
#include "arena_spots.h"
#include "dclone_ai.h"
#include "lucion.h"
#include "lucion_ai.h"
#include "lucion_chests.h"
#include "prime_minions.h"
#include "rathma.h"
#include "rathma_ai.h"
#include "rathma_life.h"
#include "uber_drops.h"
#include "uber_entry.h"
#include "uber_tristram.h"

namespace {

PartReg r70(70, "trist", InstallTristram);
PartReg r156(156, "uberkey", Reported<InstallUberKey>);
PartReg r157(157, "dclonefort", InstallDcloneFort);  // off: the Dclone key keeps level 145 (#2328)
PartReg r57(57, "arena", Reported<InstallArenaSpots>);
PartReg r80(80, "lucion", Counted<InstallLucion, 1>);
PartReg r81(81, "altar", Counted<InstallAltarPanel, 1>);
PartReg r90(90, "primes", Counted<InstallPrimeMinions, 1>);
PartReg r100(100, "temple", Counted<InstallLucionChests, 1>);
PartReg r120(120, "lucionai", Counted<InstallLucionAi, 1>);
PartReg r130(130, "rathmaai", Counted<InstallRathmaAi, 1>);
PartReg r140(140, "rathmalife", Counted<InstallRathmaLife, 2>);
PartReg r150(150, "dcloneai", Counted<InstallDcloneAi, 2>);
CountersReg c60(60, LucionCounters);
CountersReg c65(65, AltarCounters);
CountersReg c70(70, PrimeMinionsCounters);
CountersReg c80(80, LucionChestsCounters);
CountersReg c90(90, UberDropsCounters);
CountersReg c100(100, RathmaCounters);
CountersReg c110(110, TristramCounters);
CountersReg c160(160, LucionAiCounters);
CountersReg c170(170, RathmaAiCounters);
CountersReg c180(180, RathmaLifeCounters);
CountersReg c190(190, DcloneAiCounters);
CountersReg c196(196, UberKeyCounters);

}  // namespace

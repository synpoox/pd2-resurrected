// Generic rules (cube part): the parts and status counters this lane installs, registered by order (parts.h; #943).
// New parts register here or in a sibling file of this folder and never edit plugin.cpp. Orders are one global sequence.
#include "part_registry.h"

#include "cube_ops.h"

namespace {

PartReg r10(10, "cube", Counted<InstallCubeOps, CubeOpCount>);
CountersReg c10(10, CubeOpCounters);

}  // namespace

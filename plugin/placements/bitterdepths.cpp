// Placements of one encounter (#947): a private author edits this file only (docs/cartographer/contracts.md).
#include "placements.h"

#include <iterator>

namespace {
using placements::Source;
// Bitter Depths: level 220, PD2's own Tomb Event Map (PD2 207, BitterDepths.ds1) as a native level (#2369), the Void/Tomb
// event's area. Its monsters are the level row's own mon* columns and the DS1's presets, and its spots are none: the
// portal lands at the arrival. So this file holds no places.
const placements::Binding bindings[] = {{"bitterdepths", 220, 220, Source::Vanilla, false, false}};
const placements::Reg reg(bindings, std::size(bindings));
}  // namespace

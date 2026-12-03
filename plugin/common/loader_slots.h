// Loader 1.4 thunk-slot ownership (#2680), shared by core-rules and core-events.
#pragma once

// True while D2RLoader refuses plugin writes to its .maho thunk slots (1.4.0): no part writes one then.
inline auto LoaderOwnsThunkSlots() noexcept -> bool { return true; }

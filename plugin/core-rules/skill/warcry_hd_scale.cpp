// War Cry's HD ring sized to its hit radius (#2278). PD2's War Cry ring travels min(8 + lvl / 4, 16) subtiles
// (skilldesc's radius line; missile Vel + cltcalc1 min(lvl / 4, 8)), but warcry_shockwave.particles reads no radius
// attribute and its JSON scale is fixed, so it always draws Blizzard's stock ring: the vanilla War Cry, radius 7
// subtiles (vanilla skilldesc "7*2" / 3 yards, missile Vel 12, cltcalc1 0, no level scaling).
// D2R 93847 0x76ba70 (unit, kind, root transform, translation component, ...) rebuilds every HD unit's root entity
// transform each frame as TRS(position, rotation, translation +0x04..+0x0c); the effect entity inherits it
// (inheritOnlyPosition false). No SDK service sets an HD entity's scale: hook it and give the warcry missile's root
// a ground-plane (x, z) scale of radius / 7 before D2R composes the transform.
#include "common.h"
#include "registry.h"
#include "sig_hook.h"

#include <cstdio>

namespace {

using d2r::At;
using d2r::Unit;

using TransformFn = void (*)(void*, void*, uint64_t, void*, Unit*, int32_t, void*, uint8_t*, void*, void*, void*,
                             void*) noexcept;
TransformFn g_transform = nullptr;

constexpr int32_t UnitMissile = 3;
constexpr int32_t WarCryMissile = 235;  // missiles.txt warcry
constexpr int ScaleX = 0x04, ScaleZ = 0x0c;  // translation component's float x, y, z scale (y is up)
constexpr float StockRadius = 7.0f;

constexpr const char* TransformPattern =
    "48 89 5c 24 08 55 56 57 41 54 41 55 41 56 41 57 48 8d ac 24 20 ff ff ff 48 81 ec e0 01 00 00 "
    "48 8b 05 ?? ?? ?? ?? 48 33 c4 48 89 45 30 48 8b 85 68 01 00 00 4c 8b f2 4c 8b bd 40 01 00 00 "
    "48 8b 9d 50 01 00 00 48 8b bd 58 01 00 00";
// mov [rsp+8], rbx and seven pushes, before the frame setup.
constexpr uint8_t TransformEntry[] = {0x48, 0x89, 0x5c, 0x24, 0x08, 0x55, 0x56, 0x57,
                                      0x41, 0x54, 0x41, 0x55, 0x41, 0x56, 0x41, 0x57};

constexpr auto RingScale(int32_t level) noexcept -> float {
	const int32_t radius = 8 + level / 4;
	return static_cast<float>(radius < 16 ? radius : 16) / StockRadius;
}

static_assert(RingScale(1) == 8.0f / 7.0f && RingScale(16) == 12.0f / 7.0f && RingScale(32) == 16.0f / 7.0f &&
              RingScale(40) == 16.0f / 7.0f);

void Transform(void* a1, void* a2, uint64_t entity, void* a4, Unit* unit, int32_t kind, void* transform,
               uint8_t* translation, void* a9, void* a10, void* a11, void* a12) noexcept {
	using namespace d2r::rva;
	if (unit != nullptr && translation != nullptr && At<int32_t>(unit, UnitType) == UnitMissile &&
	    At<int32_t>(unit, UnitClassId) == WarCryMissile && At<void*>(unit, UnitData) != nullptr) {
		const float scale = RingScale(d2r::Engine<int32_t (*)(Unit*) noexcept>(d2r::sig::MissileLevel)(unit));
		std::memcpy(translation + ScaleX, &scale, sizeof(scale));
		std::memcpy(translation + ScaleZ, &scale, sizeof(scale));
	}
	g_transform(a1, a2, entity, a4, unit, kind, transform, translation, a9, a10, a11, a12);
}

}  // namespace

auto InstallWarCryHdScale(const D2RL::PluginContext* context, char* report, size_t reportSize) noexcept -> bool {
	const bool on = d2r::sig::MissileLevel.state == sigscan::State::Ok &&
	                sigscan::HookBySignature(context, "UnitRootTransform", TransformPattern, 0, TransformEntry,
	                                         sizeof(TransformEntry), &Transform, &g_transform);
	plog::Info("warcry-hd-scale: ring to radius %s", on ? "on" : "FAILED");
	const size_t used = std::strlen(report);
	if (used < reportSize) {
		std::snprintf(report + used, reportSize - used, "; warcry-hd-scale: ring to radius %s", on ? "on" : "FAILED");
	}
	return on;
}

PD2R_RULE(InstallWarCryHdScale, 480)

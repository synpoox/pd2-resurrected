# Upstream request drafts (D2RLoader, PluginSDK)

Drafts of requests to the D2RLoader and PluginSDK maintainers, kept here so they can be sent as one batch.
None are posted. The owner approves each before it goes upstream. Before posting, re-search the upstream trackers for
duplicates and refresh any numbers that changed.

| Draft | Target | Our issue | Status |
|-|-|-|-|
| Pet and summon services | D2RLoader/PluginSDK, new issue | #2701 | not posted |
| Chainable skill wraps, loader-owned functions | D2RLoader/PluginSDK #16, comment | #2701 | not posted |
| Model prep hangs past ~3 GiB | D2RLoader/D2RLoader, new issue | #2732 | not posted; stopgap merged (#2735) |

---

# Draft: PluginSDK requests from the Bind And Summon plugin (d2r-tools #599)

Two parts: one new issue, one comment on #16.

## Gap map

| # | What #599 does natively | Closest SDK service | Missing | Upstream |
|-|-|-|-|-|
| 1 | Inline hook on the pet table free `0x4feec0` (player leaves, pets still in the game) | `LifecycleService` `GameLeft` | `GameLeft` is the local client's event, has no player handle, and comes after the pets are gone | new |
| 2 | Inline hooks on the pet warp `0x500a40` (player changes act, at x/y) and the save loader's bound demon record `0x531510` (player enters a game) | `GameJoined`, `ActChanged`, `LocalPlayerReady` | not per player on the server, no arrival x/y | new |
| 3 | Reads the pet table (`PlayerData+0x98`), `FindUnit`, unit `+0`/`+4`/`+0x10`, player name | `handles.h` `PlayerHandle`, `stats.h` `ReadUnitStat(void* unit)` | no way to list a player's pets (unit, class, pet type, skill, level) | new |
| 4 | Calls the skill level function `0x33d1e0`, walks the unit skill list `+0x100` | `GameRuleService::getRuntimeMaxSkillLevel` | a unit's own skill level (base + bonus) | new |
| 5 | Reads skill record `+0x4c/+0x4e/+0x110/+0x112/+0x114` and the pet type table | `DataTableService` (`Skills`, `PetType`, `MonPet`) | nothing to ask: rows are there, offsets stay the plugin's | none |
| 6 | Calls the summon `0x4350e0`, pet level, skeleton bonus, skills-to-pet, pet AI, EvalCalc, RemoveUnit; calls a skill's srvdo from the live do table | `EncounterService::runTestSpawn`, `reimplementation_exports.h` | summon a pet for a player as a skill does, at a point | new |
| 7 | Inline hook on the summon `0x4350e0` to move the pet to the warp point | none | covered by 6 (position argument) | new |
| 8 | Bind Demon: SpawnMonster `0x492cf0` + 10 prep/post calls + bind `0x51ef90` | `EncounterService` (spawn only for tests) | bind a monster to a player as a pet | new |
| 9 | Wraps srvst slot 15 and srvdo slot 31 with `PatchWriteU64` (corpse-free Raise Skeleton) | `CombatService` `SkillCostListener` (cost only), `PatchWrite` | a chainable start/do wrap per skill function; two plugins on one slot chain only by load order | partly #16 (comment) |
| 10 | Three inline hooks by byte signature on functions a later loader may take over | `hooks.h` `InstallInlineHook` (used) | no way to know the loader owns a function | partly #16 (comment) |
| 11 | Own VEH crash guard, own pets file in the config folder | SDK not needed | | none |

---

## New issue

**Title:** Request: pet events and a pet service on the server (leave, arrive, list, summon, bind)

## Summary

Server-side pet support: events when a player leaves a game with pets and arrives in a new one, a way to list a player's
pets, and a call that summons or binds a pet the way the skill does. Today a plugin that keeps summons across games needs
four inline hooks and about thirty native calls.

This is a feature request. Nothing is broken.

## Use case

A Bind And Summon plugin (a clean-room remake of an older D2RLoader plugin) keeps a player's summons when they leave a
game or change act, and brings them back next to the player in the next game. It also keeps Bind Demon's demon and can
let Raise Skeleton work without a corpse.

## Current approach

Game: D2R 3.4.0, build 95032. Addresses are RVAs in the D2R.exe image as D2RLoader 1.3.1 rebuilds it (PE stamp `0x6ab3782c`); 1.4.0-beta rebuilds it as `0x69a774a9`, where every signature also matched in game. Everything is found by byte signature.

| What | How |
|-|-|
| Player leaves with pets | inline hook on D2Game's pet table free (`0x4feec0`, `PlayerPets.cpp`), before it frees each pet |
| Player arrives | inline hook after the pet warp (`0x500a40`, game, player, x, y) for act changes, and on the save loader's bound demon record (`0x531510`) for entering a game; pets come back on a later game update once the player has a room |
| List pets | raw reads of the player's pet table (`PlayerData+0x98`) and FindUnit |
| Skill level | direct call to the skill level function |
| Summon | the skill's own srvdo from the live do table, plus an inline hook on the summon (`0x4350e0`) to put the pet at x/y; or the summon, pet level, skills-to-pet and pet AI called one by one |
| Bind a demon | SpawnMonster, ten setup calls and the bind (`0x51ef90`) in Bind Demon's order |
| Corpse-free skeletons | srvst / srvdo table slots replaced with `PatchWrite` |

It works on that image, but every part is a native contract a loader update can move or take over (#16).

## Why the existing SDK does not cover it

- `GameplayEvent` `GameLeft` / `GameJoined` / `ActChanged` are the local client's events: no player handle, no arrival
  point, and `GameLeft` comes after the pets are freed.
- `EncounterService::runTestSpawn` spawns a test monster; it does not make a pet, and there is no bind.
- `CombatService` `SkillCostListener` can change a cost; it cannot let a skill start or replace what it does.
- `GameRuleService` gives the max skill level, not a unit's level.

## Proposal

```cpp
namespace D2RL::Pets {
struct PetInfo {
	uint32_t                structSize;
	uint32_t                flags;
	Lifecycle::UnitIdentity pet;
	uint32_t                petType;   // PetType.txt row
	int32_t                 skillId;   // the skill that made it, -1 when unknown
	int32_t                 skillLevel;
	uint32_t                reserved;
};

// Server thread. Leaving: the pets are still in the game; the player is leaving it (quit, drop, game end).
// Arrived: the player was placed at x/y on entering a game or an act; D2R has already moved its own warp pets.
struct PlayerPetsEvent {
	uint32_t       structSize;
	uint32_t       kind;     // 1 Leaving, 2 Arrived
	PlayerHandle   player;
	uint32_t       playerId;
	int32_t        x, y;     // Arrived only
	const PetInfo* pets;     // valid until the listener returns
	uint32_t       petCount;
	uint32_t       reserved;
};

// Server thread, from a game callback.
using ListPetsFn  = Result(__cdecl*)(const PluginContext*, PlayerHandle player, PetInfo* pets, uint32_t capacity, uint32_t* count) noexcept;
using SkillLevelFn = Result(__cdecl*)(const PluginContext*, void* unit, int32_t skillId, bool withBonus, int32_t* level) noexcept;
// Summon as `skillId` at `level` does (pet type, petmax, pet level, skills to pet, AI), at x/y; -1 monster = the skill's.
using SummonPetFn = Result(__cdecl*)(const PluginContext*, PlayerHandle owner, int32_t skillId, int32_t level, int32_t monsterId, int32_t x, int32_t y, Lifecycle::UnitIdentity* pet) noexcept;
// Spawn `monsterId` at x/y and bind it as Bind Demon does after a successful roll.
using BindMonsterFn = Result(__cdecl*)(const PluginContext*, PlayerHandle owner, int32_t skillId, int32_t level, int32_t monsterId, int32_t x, int32_t y, Lifecycle::UnitIdentity* pet) noexcept;
}
```

Optional, for the corpse-free case: a chainable wrap of a skill's start and do function by Skills.txt `srvstfunc` /
`srvdofunc` id, like the command wrappers, so two plugins on one function chain safely.

## Alternatives considered

- Polling the player's units every frame: misses the leave (the game frees pets in the same call) and cannot place pets
  at the arrival point.
- Saving pets in the character file: D2R keeps only one bound demon and the Iron Golem there.

## Test notes

- Single player, Necromancer with skeletons, a golem and a bound demon: `Leaving` lists all of them on quit;
  `Arrived` fires on the next join and on an act change with the player's x/y.
- `SummonPet` for Raise Skeleton at x/y gives a skeleton with the same level, skills and AI as a normal cast.
- `BindMonster` gives a demon that follows and that the next save keeps, like a cast.
- TCP/IP host: each joining player gets their own events. Not tested by us.

---

## Comment on #16

Supplementary data: two more kinds of target for the registry, from a summon-keeping plugin.

- **Game functions hooked inline because no service covers them** (build 95032; RVAs in the 1.3.1-rebuilt image `0x6ab3782c`, all signatures also match under 1.4.0-beta): the pet table free
  (`0x4feec0`), the pet warp (`0x500a40`), the bound demon record load (`0x531510`) and the summon (`0x4350e0`). If a loader release takes one over, the plugin
  sees only an expected-bytes mismatch. The `kind` field and a `LoaderOwned` result from the earlier comment would cover
  these too.
- **Game function tables, not thunks:** the plugin wraps two slots of the server skill start / do tables (Raise
  Skeleton's start and do) with `PatchWrite`. Two plugins on the same slot chain only by load order, as with the `.maho`
  slots. The same chainable wrap (`Wrap` / `next` / `Unwrap`) keyed by table and index would cover them.

A separate request for server pet events and a summon call is in #<new>.

# Draft: loader 1.4 start-up hang in "Preparing new model files" (pd2-resurrected #2732)

Searched D2RLoader/D2RLoader (no issues yet) and D2RLoader/PluginSDK: no report of this step or the
Streamer assert. Closest is PluginSDK #14 (ModelAsset cache capacity), a different limit. So: a new issue in
**D2RLoader/D2RLoader** (its README sends bugs and crashes there, bug-report form). The body below uses #22's headings;
the form's fields map as noted.

**Title:** [Bug, 1.4.0-beta] "Preparing new model files" hangs with no error once prepared textures pass ~3 GiB (Streamer.cpp:524)

## Summary

On the first start after a mod is installed or updated, D2RLoader 1.4.0-beta prepares every `.model`/`.texture` asset
it has no saved record for ("Preparing new model files"). The step appears to keep each prepared model's textures in
Fog's Streamer and never free them. Once the total passes about 3 GiB, the Streamer asserts and start-up hangs with
no message to the player and nothing saying which file or why. 1.3.1-beta has no such step.

Any mod whose new or changed models add up to more than ~3 GiB of textures in one start hits this: a large first
install, or an update that touches many models. We hit it with our HD map assets; the numbers below are how to
reproduce it, not a request to support one unusually large mod.

This is a bug report.

*(Form: D2RLoader version = 1.4.0-beta; Where it happened = start-up, before the main menu; Mod = PD2-Resurrected.)*

## Setup

PD2-Resurrected, a D2R mod on D2RLoader. Its HD maps ship as about 26,500 `.model`/`.texture` assets under one folder of
the mod, installed as ordinary files. Game build 3.4.0 / 95032.

## Measured

- The step prepares the assets in path order and stops at the same file every time:
  `data/hd/env/texture/pd2r25d/wallsprite/m/kurastopenwide2_floor_alb.texture`.
- Blizzard log: `BC_ASSERT: Failed to find file to remove from Streamer!` (Fog `Streamer.cpp:524`), then
  `File failed to prepare but was opened!` (`Streamer.cpp:267`). Start-up does not continue.
- The file is not damaged. Its header, format, mip count and size (89,473,116 bytes, 8192x8192) equal those of 95 other
  floor textures, several of which the step prepared before it.
- It is a memory limit, not this file. Taking the textures of the models prepared before it in path order: 52 distinct
  `.texture` files, 3,176,307,924 bytes before it and 3,265,781,040 bytes with it. 3 GiB (3,221,225,472) falls
  between the two. After we removed the models of one earlier floor (caldeum, 89 MB), `kurastopenwide2_floor_alb`
  prepared fine and the step stopped at the next floor, `kurastopenwide3_floor_alb.texture`, again where the sum
  passes 3 GiB. So the step seems to keep every prepared model's textures in the Streamer and fail at about 3 GiB.
  The mod has about 21 GB of such textures.
- `d2rloader/data/model_lod_records.json` from earlier starts made no difference (no file, 2 records, 839 records):
  none of them covered these assets. A file with a record for every asset (same size and CRC) skips the step, and the
  game reaches the title screen.
- When the same assets folder is a directory junction instead of real folders, the step does not list them
  ("Prepared 9 of 9 new or changed model files") and the game reaches the main menu.
- 1.3.1-beta has no "Preparing new model files" step and starts the same install.

## Steps to make it happen again

1. Install a mod that ships ~26,500 `.model`/`.texture` assets as real files.
2. Start the game once with D2RLoader 1.4.0-beta (no `model_lod_records.json`, or one without those assets).
3. Start-up stops in "Preparing new model files" with the Streamer assert above.

## Expected

- The step never hangs. If an asset cannot be prepared, it logs the file and the reason, and start-up continues.
- The step finishes regardless of total size. It streams each model's textures and frees them once its mesh description is saved, or it does
  not load textures at all to describe a mesh, or it raises the cap. At the least it logs the file it cannot prepare
  and continues instead of hanging.
- For large mods: a setting to skip the step, or a supported way for a mod to ship the prepared records (precomputed
  at build time) so players do not pay for the step on first start.

## Alternatives considered

- Shipping the assets folder as a junction: avoids the step, but a release archive installs real files.
- Shipping a complete `model_lod_records.json`: skips the step, but the loader reads it only from the game folder's
  `d2rloader/data/`, which a mod package does not install into. Our current stopgap: the mod ships the records it
  generates at build time, and one of its plugins adds the missing ones to that file at plugin load (add-only, atomic
  write). We would rather drop this once the step itself is fixed or the loader reads records from the mod folder.

## Test notes

- Real-file install, no records file: the first 1.4.0-beta start reaches the main menu; the second start prepares nothing.
- A deliberately broken `.texture`: the log names it and start-up continues.
- Not tested by us: whether the cap depends on VRAM (this PC: 16 GB VRAM, texture heap 7168 MiB, native 3584 MiB).

*(Form: Log and crash files = the Blizzard log excerpt with both asserts and the D2RLoader log of the same start.)*

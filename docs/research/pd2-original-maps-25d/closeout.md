# 2.5D original PD2 maps: closeout evaluation (#2331)

Part of #2319, 2026-11-29. Sources: PR bodies, review and game-check comments on GitHub, and the notes in this folder.
Nothing was re-run for this note. Stage folders are under `%USERPROFILE%\source\repos\pd2r-25d-stage\` (outside Git).

## Verdict

- **Go for the fixed-layout route at 1x, with a plain-install fallback.** Level 170 (PD2 `UberDiabloLvl`) renders, collides, opens from the normal Dclone key and fights correctly. One map-item route (`fixed_layout`, Ruined Cistern) works end to end.
- **4x art passes visually. 4x frame time is unproven (n=1).**
- **Native HD lighting failed** (2.8x darker than stock): #2336 is not merged and #2324 is `ready-for-human`.
- **Not ready:** 171 Imperial Boss crashes, level 170 walls are absent on the minimap, and only 3 of the unique/T4 maps were tried.
- Further testing is justified only for lighting (owner call on #2324), the 4x frame-time rerun and #2350. Wider layout rollout is not justified until the owner decides rights and the lighting path.

## Tested commits and hashes

| Item | Value |
|---|---|
| Base branch | `pd2-original-maps-25d-test`, cut from main `ff9d7450`. Tip at this note: `6966a808` (#2351) |
| Merged PRs (head tested / merge commit) | #2332 `32ecd3d2` / `0d732e2a`; #2333 `42aae8aa` / `dc9ff53e`; #2340 `b9285614` / `7d926769`; #2337 `d46bd93c` / `245723a2`; #2343 `2cf999f1` / `0a7e3aa4`; #2347 `fb2acae2` / `3dbc5b11`; #2348 `0cf58ee8` (game check ran on `a6d0bd4c`, then rebased) / `9e6980fe`; #2351 `c0299594` / `6966a808` |
| MXL2012-D2R (MIT) | `71a840313da4530f2bc4bf92b6513706fcf2364d` |
| ds1-hd-compiler (readers only) | `f02a041e` |
| D2R build | 93847 data; game 3.4.0, D2RLoader 1.3.1-beta |
| Real-ESRGAN ncnn-vulkan | v0.2.5.0; exe, vcomp140.dll and x4plus model hashes pinned in `PINS` (`tools/pd2_25d_upscale.py`) |
| PD2 `pd2maps.mpq` | `e42428e61f67bfdcbe180032bd2864d8fbacf61067c88e79ec69a4fe1fb60061` |
| PD2 `pd2assets.mpq` | `6945dc862f2360df61ce9d21652a5587b4637b1251ae51d0d1e2ce1713588cd9` |
| `UberDiabloLvl.ds1` (v18) | `4d51c26470d5c6d5beb48028be7834d59f6acebc42cc0eaab198bfeddf612880` |
| Act 4 palette | `4f179e231870ec49b242752fc388d0a307d9f8bab2c9c2157a31665e22c41bf7` |
| Cartographer in the test branch | 0.1.3, pin `release-2026.11.29.1` (no `fixed_layout` handler) |
| Cartographer seam build | d2r-tools#594, head `40daf782`; DLL sha256 `67DE736C4358C950CA226E90D8075CB637A32326057D358CC6BAAA245C5F2539` (#2351 body). #594 merged into `pd2-original-presets-test`; base `release-2026.11.29.1` at `ac4b552b` |
| Toolkit | #341 (game_ctl fix, toolkit main; not an experiment change) |
| Table hashes (s14 raw) | Levels `0c9bdd53...3f31c2`, LvlPrest `d1e0bebe...5711`, LvlTypes `995a6ac8...07a7` (full values in `phase0-dclone.md`) |

Rights: all PD2 and Blizzard inputs are local authorized copies. Outputs stay outside Git and release packages. Distribution rights are **not cleared**; that remains an owner decision. MXL MIT attribution is in NOTICE.

## Staged overlay manifests (`manifest.json` sha256)

| Overlay | Used by | Manifest sha256 |
|---|---|---|
| `uberdiablolvl-1x` | #2322 r1 (FAIL) | `0b671bc281fb857db9426411569f9f106c0e843364bdf00240fd5cc8631c2985` |
| `uberdiablolvl-1x-r2` | #2322 r2 PASS, #2337, #2327 | `c044f44dec9ce19d36cdea472f433be5abb7b9237f238d23c8e0be703afb12ff` |
| `uberdiablolvl-4x` | #2323, #2343, #2327 | `fe5f826042299d1c2c449a97540e790fa1848cbc553a3213208cd00cfd8f7557` |
| `uberdiablolvl-1x-r3` | #2347 (no key specular) | `3b53d8ef3677e97b83a467d9ca7636a3c0c8b73ed24e929311626cc2ea813dba` |
| `uberdiablolvl-4x-r2` | #2347 | `370f2f0db1c8053b28e0aa85765dbc074981e2e829e9cf4765d615d07d1ab786` |
| `uberdiablolvl-automap` | #2337 | `d20d8c914208564c756a55c188c2579afb94362ddfa8269074bf49b20b0bb683` |
| `uberdiablolvl-1x-lit-r2` | #2336 (FAIL) | `82331e6a6d34bac333ac8ccc5491edcdcd6c354c27cea54702dd800197b8ad85` |
| `l2330-unique-1x` | #2348 (fix cycle 1) | `a736ad0ca0747a28bccb020da2c9008014c60537cdc7112d5c2c2b36858cbd89` |
| `ruinedcistern-1x-l2326` | #2351 | `b828b50b10e209439b5ef80c9af8d92dcd2f643d47430374c6e04c4e0186f972` |

Other staged folders (`-r1` builds, `arcanemap-*`, `riverofblood-*`, `siege1-1x`, `lava1-1x`, `ruinedcistern-1x/4x`) have no game result and are not cited as evidence.

## Observed results (one row per check)

| # | Check | Tested head | Slot | Result |
|---|---|---|---|---|
| 1 | #2322 gate r1: fort alignment | `71aca468` | 2 | **FAIL** (SW plateau cliff face missing in HD, void showed a bright diamond pattern) |
| 2 | #2322 r1: walkable edges, occlusion | `71aca468` | 2 | PASS |
| 3 | #2322 gate r2: black void, cliff at SW edge and south tip, edges, occlusion | `42aae8aa` | 2 | **PASS** (merged in #2333) |
| 4 | 4x sharpness, defects, regressions, load (#2323) | `b9285614` | 3 | PASS (frame timing judged by eye only) |
| 5 | Key specular off, blacks stay black, 1x and 4x (#2347): void mean 12 to 0, cliff 16 to 2.3 | `fb2acae2` | 2 | PASS (cliff silhouette readability left to the owner) |
| 6 | Automap r1: plain install starts | `96412083` | 5 | **FAIL** (TileProjects assert from an extra DT1 in lvltypes). Design dropped |
| 7 | Automap r2: plain start, floor lines, 103 unchanged, revisit (#2337) | `d46bd93c` | 5 | PASS (4 checks). Walls not drawn (#2346) |
| 8 | Dclone key on a plain install falls back to 145 (#2343) | `18828105`, `2cf999f1` | 3 | PASS |
| 9 | Dclone key with overlay: entry and souls | `18828105` | 3 | **FAIL** (arrival missed, `fort: 8 spawned`) |
| 10 | Overlay, cycle 2: entry, 10 spawns, pillar blocks missile, nova/waves, Annihilus drop, re-entry | `2cf999f1` | 3 | PASS (6 checks). Item confirmed from item data, not the tooltip |
| 11 | Unique/T4 overlay: 171 Imperial Boss warp | `efc04d37`, `a6d0bd4c` | 4 | **FAIL** (2/2, then 3/3 crashes; AV at D2R+0x21D111 after the path-length fix). #2350 |
| 12 | 173 Djinns Boss, 172 Black Abyss | `a6d0bd4c` | 4 | PASS (load, walk, black void, no flat cliff paint) |
| 13 | Plain-install start before the overlay (#2348) | `efc04d37` | 4 | PASS |
| 14 | Cistern `fixed_layout`: plain, overlay, refused without overlay, return portal (#2351) | `e43c80e2` | 5 | PASS (4 checks) |
| 15 | Cistern after fix: rare map keeps affixes (305% density), about 80 monsters, 120 packs | `c0299594` | 5 | PASS |
| 16 | Native HD lighting (#2336): world 18,14,11 vs stock 47,41,36 | `8cb43ff7` | 4 | **FAIL** (2.8x darker). Lamps and light pool visible. Open |
| 17 | Benchmark 1x (#2327): p50 13.27 ms vs control 14.46 ms, n=3 | `dc9ff53e` | 2 | PASS (no regression; about 70 fps ceiling, not a speed-up) |
| 18 | Benchmark 4x load, teardown, RAM | `dc9ff53e` | 2 | PASS (n=3) |

CI: `table-diff` and `unit` were green on every merged PR that touched code. Docs-only PRs have no CI.

## Missing evidence (not tested, not failed)

- 4x frame time: 1 of 3 reps in the comparable regime (n=1). Two uncapped reps had 173 and 101 ms frames, unexplained. A 10% trigger cannot be judged. VRAM growth cannot be attributed to 4x (session drift is larger).
- Pillar line of sight (check 10) is visual only, with a soul next to the pillar.
- The remaining #2328 arenas, 4x of other levels, and the rest of #2329/#2330 (regular-map and other unique layouts are staged only, never warped).
- Tooltips and name plates (the owner's).
- Distribution rights.
- Saves before and after, hashed (see Install and rollback).

## Repeatable build evidence

- #2333: two clean builds from identical inputs gave the same 39 files byte for byte. `DeterministicBuildTests` (env-gated on the local inputs) builds twice and compares manifests and every output hash. The reviewer ran it with MXL `71a8403`, ds1-hd-compiler `f02a041`, s14-alliance and the D2R extract: 7 tests OK, 47 objects cleared, 14312 of 14338 LOD entries.
- #2323: two cold Real-ESRGAN runs (new caches and folders) gave identical atlases, tables and `upscale.json`. The 4x builds matched file for file. `DeterministicUpscaleTests` is env-gated.
- #2348: two clean builds of the first set gave the same manifest.
- Gap: the final overlays (1x-r3, 4x-r2, automap, `l2330-unique-1x`) each have one manifest. Their determinism rests on the same tool and tests, not on a separate second build.

## Install and rollback behaviour exercised

- **Plain-install rule:** committed tables name no unshipped DT1 or DS1 that the game opens at start-up. Two failures set it: #2337 cycle 1 (lvltypes DT1) and the #2343 first review. `dcma` `len` stays 145. The core-events part `dclonefort` switches the key to 170 only when level 170's DS1 is found, and logs one line saying which level is used. Plain-install runs in checks 7, 8, 13 and 14 start and play. Cartographer refuses the `fixed_layout` route without the file and keeps the map.
- **Overlay removal:** each check removed the overlay files and reinstalled with `install.ps1 -NoValidate`. #2347 verified every installed output against its manifest (0 mismatches) and reinstalled the clean base before each switch. #2348 confirmed levels, lvlprest and lvltypes match `files/data` after removal. #2351 left no overlay files.
- **Slots:** Slot2 to Slot5 only. Each lock was released after its check.
- **Saves:** PdWarlock (level 99, Hell, no mercenary) was reused. One save-adjacent change is recorded: the explored-map file `.ma0` was moved aside for #2337. Unrelated saves and files were not hashed before and after, so "saves untouched" is reported by the checkers, not measured.
- **Player impact:** the first Act 4 entry logs `BC_ASSERT totalTiles == foundTiles` (`automap.cpp:671`), once per session, with and without the overlay. A player's saved Act 4 map may be dropped once. Tracked as #2345.
- **Pins and release:** no production pin or release, and no experiment change targeted main. The unrelated tooling pieces did: docs #2335 (local-tools list, merged to main) and toolkit #341 (game_ctl fix, toolkit main). Upstream d2r-tools#594 merged into `pd2-original-presets-test` only.

## Coverage

- **Tested:** level 170 at 1x and 4x (render, collision, light blacks, automap floors, entry, spawns, fight, rewards, re-entry, opt-out); three unique/T4 layouts at 1x (172 and 173 pass, 171 crashes); one map-item route through Cartographer `fixed_layout`; DS1 object clearing, hidden-bit blanking, DT1 shipping, and a 34-character path cap (inferred from the game, not read from code).
- **Known limit:** MXL draws the plateau cliff as flat paint (`lower_mesh`). It passed the 1x and 4x checks. True 3D cliffs would need generated terrain.

## Performance

From `phase4-bench.md` (#2344, open): control level 145, fixture level 108, 3 interleaved reps, Slot2, VSync off. 1x p50 13.27 ms against 14.46 ms (about 70 fps ceiling, so a small regression could hide). Load stall 32.9 vs 35.2 ms. RAM 3744 vs 3851 MB. 4x adds 40 MB of atlas (6.7 to 46.7 MB); its frame time is insufficient (n=1).

## Deferred and failed

| Item | State |
|---|---|
| #2336 lighting (#2324) | Open PR. Final check FAIL on brightness. #2324 is `ready-for-human` |
| #2350 171 Imperial Boss crash | Open issue |
| #2345 automap assert; #2346 level 170 walls on the minimap; #2341 narrow the automap deviation | Open issues |
| d2rAI-toolkit#342 | Deferred |
| #2328 other arenas; #2329 and #2330 remainder; 4x of other levels | Not started |
| Docs PRs awaiting the owner | #2339, #2344, #2349 |

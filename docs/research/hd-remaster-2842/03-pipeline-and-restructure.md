# #2842 research 03: the 2.5D pipeline, the restructuring, and where repaint art plugs in

Research for #2842 (remaster every PD2 map and variant). Read-only study on 2026-12-05 at `origin/next` `9a4628fe`
(toolkit pin `b49e7cd3`). Nothing was built, upscaled, launched, committed or written to the shared cache.
Each claim is marked **VERIFIED** (file:line, commit, issue comment or a measurement made for this note) or **ASSUMED**.
`stage`, `upscale`, `install`, `light` mean `tools/pd2_25d_<name>.py`. `MXL:` paths are in MXL2012-D2R at
`71a840313da4530f2bc4bf92b6513706fcf2364d` (local checkout ``mxl2012-d2r-71a8403` checkout`, HEAD checked).

## A. Restructuring (#2862)

### A1. State of each package (VERIFIED: `gh` sub-issue list, `git log origin/next`)

| Package | Issue | State | Commit on `next` |
|---|---|---|---|
| W3 layout ratchet + `tools/README.md` index | #2863 (+ #2892 follow-up) | closed | `09f247b0` |
| W1 agent rules, docs index, two runbooks to `docs/process/` | #2864 | closed | `7ae6b0b2` |
| W2a CMake lists in glob order | #2865 | closed | `d2b04e73` |
| W2b CMake folder globs + one check loop | #2866 | closed | `78fb793e` |
| W4 `core-rules` and `patch-table` ledgers split | #2867 | closed | `cdd7be5c` |
| W11 item-phase registry (`PD2R_ITEM_RULE`) | #2868 | closed | `ef30df89` |
| W5 toolkit folder reader, pin, `docs/deviations/` split | toolkit #414, #2869, #2870 | closed | pin `c4f0428d`, split `77c1c1fa` |
| W6 one release-notes tree (`release/notes/`) | #2871 | closed | `79aad031` |
| W9 `skill/common.h` split | #2872 | closed | `dc875944` |
| W10 CI pin helper (drops `tools/ci_toolkit.ps1`) | toolkit #416, #2876 | closed | `73b7b6ce`, `76cbcb97` |
| W10 companion prune (drops `tools/stray_companions.ps1`) | toolkit #333, #2875 | closed | `cb2c77b3` |
| W10 docs-only gate classifier (drops `tools/gate_docs_only.py`) | toolkit #417, #2877 | closed | pin `31d999c2`, `72c9690d` |
| W10 release helpers | toolkit #418 (closed), #2878 | **open, PR #2911** (MERGEABLE, CI running) | pin only: `9a4628fe` |
| W8 one part registrar, one PR per DLL | #2873 | **open**, branch `ticket/2873-registrar-core-rules` (23 files, all `plugin/core-rules/`), no PR yet | none |
| W10 layout ratchet to the toolkit | toolkit #415, #2874 | **open, parked**: waits one released version with W3 | none |
| W10 fork approval + runner guard | toolkit #419, #2879 | **open, parked**: waits maintainer word on A10 (#2607) | none |
| W10 shared part registrar | toolkit #420, #2880 | **open, parked**: waits one release with W8 | none |
| W7 move 23 `core-events` files | none | declined (plan.md:23, #2862 body) | none |

Finding: #2862 cannot close soon. #2874 and #2880 each wait for a future release. "Start #2842 when #2862 closes" would
block for at least one release cycle, so the gate in A4 is defined on named PRs instead. (VERIFIED: issue bodies.)

### A2. Final architecture (VERIFIED: `plan.md` sections 1-2, `findings.md` F12)

- Principle: "a new feature is a new file, and edits nothing shared". Paths D2R, D2RLoader or the toolkit read by name
  never move (plan.md:3-4).
- `tools/` stays flat; the prefix is the family; `tools/README.md` lists every script; every `tools/*.py` is named by
  a test (plan.md:59-61, rules 10-12). Enforced by `tools/tests/test_layout.py` in `unit`.
- Shared ledgers are folders (`docs/deviations/`, `docs/features/core-rules/`, `docs/pd2/patch-table/`).
- Markdown cap: 60 KB per file, 2,000 bytes per line (`test_layout.py:20-21`). `docs/research/` is exempt from the
  dangling-path and docs-index rules (`test_layout.py:33`, `:200`) but **not** from the size cap.
- Plugin: CMake globs, self-registering rules, one registrar (W8). Reusable helpers move to the toolkit (W10).
- F12 (findings.md:167-169): `files/data/`, flat `tools/`, `merge/`, root contract files stay; `pd2_25d_install.py` and
  `pd2_25d_stage.py` "are not split without a defect". plan.md:241: "No package touches `files/data/`, saves, slots,
  caches or `main`."

### A3. Moves that touch this work

| Area | Planned or possible change | Status |
|---|---|---|
| `tools/pd2_25d_*.py`, `tools/prune_25d_cache.py`, `tools/data/pd2_25d_lamps/`, `tools/tests/test_pd2_25d_*.py` | none in any package or in `migration-map.tsv` | stable (VERIFIED) |
| Cache layout (`PD2R_25D_CACHE`) | none (plan.md:241) | stable (VERIFIED) |
| `docs/research/**` | none; W1 moved only two `docs/agents/` runbooks | stable (VERIFIED) |
| `tools/install.ps1` | #2911 changes line 45: the slot gate becomes `<toolkit>\testing\install_target.py`. The 2.5D calls (lines 95-101, 146-152, 181-184) are not in its diff | **provisional** until #2911 merges |
| `.github/workflows/release.yml` | #2911 changes line 116 (`release_validate.py` from the toolkit). The 2.5D step (lines 82-86) is untouched | **provisional** until #2911 merges |
| `tools/install_target.py`, `tools/release_rehearsal.py`, `tools/release_validate.py`, `tools/tests/test_release_rehearsal.py` | deleted by #2911 | **provisional** |
| `tools/tests/test_install_target.py`, `test_release_packs.py`, `docs/process/maintainer-release.md`, `docs/process/release-rehearsal.md` | edited by #2911 | **provisional** |
| `tools/README.md` | edited by every W10 adoption; a new tool adds a line here | **provisional** (rebase hot spot) |
| `tools/tests/test_layout.py`, `layout_baseline.json` | #2874 replaces rules 3, 4, 13 with toolkit code | **provisional**, parked |
| `tools/fork_owner_approval.py`, `tools/ci_runner_guard.ps1` | #2879 replaces them | **provisional**, parked |
| `toolkit.version`, `hosted.yml` `uses:` ref | one bump per W10 item | **provisional** |
| `plugin/core-rules`, `core-events`, `core-ui`, `plugin/core-events/part_registry.*` | W8 (#2873), then #2880 | **provisional**, not on the art path |

### A4. Post-restructure reconciliation gate (run on `next` before implementation starts)

1. `git fetch -q origin next`; record the new head. Confirm #2911 is merged or closed, and that no W8 PR is open
   (W8 PRs touch only `plugin/`; they do not block a tools-only art PR, but the #2862 one-lane rule does).
2. Ask the owner whether the #2862 exclusive window still applies, given #2874, #2879 and #2880 are parked.
3. `git diff --stat 9a4628fe..origin/next -- tools/pd2_25d_*.py tools/prune_25d_cache.py tools/install.ps1
   .github/workflows/release.yml release.toml tools/tests/test_pd2_25d_*.py tools/data`. Any hit: re-read section B
   and D line refs below.
4. Re-check every file:line in sections B-D with `grep -n` for the function names (`build_map`, `cache_key`,
   `STEP_TOOLS`, `atlas`, `split_write_floor`, `pad_floor_edges`, `drawn_walls`, `scene_budget`, `to_bc1`).
5. `cat toolkit.version`; confirm lanes set `D2R_TOOLKIT` to that pin and `MODKIT_CASCLIB` to the main toolkit's
   CascLib (the pinned toolkit worktree has none).
6. `py -3 -m unittest tools/tests/test_layout.py` green; read its rules (they may have moved to the toolkit).
7. Confirm no 2.5D build is running and none is queued (`prune_25d_cache.py` dry run lists running builds) before any
   edit to a cache-keyed file.
8. Dry-run the installed key on `next` and confirm it names an existing `installed/<key>` tree (today: `229ef103...` and
   `52ecaea0...` are the 9.21 GiB trees; which one is `next`'s was **not** computed here: ASSUMED one of them).
9. Confirm `docs/README.md` needs no line for a research folder (rule 13 exempts `docs/research/`; plan rule 13 still
   asks for one line per research folder by convention).

## B. The 2.5D pipeline today

### B1. Flow (VERIFIED unless marked)

```
git: files/data/global/tiles/pd2r25d/*.ds1 (132) + PD2assets/*.dt1 + excel tables + tools/data/pd2_25d_lamps
D2R CASC (read only): stock DT1s, act palettes, biome/vis JSON, model_lod_desc.bin, donor model
   -> stage 1x   (MXL sprite_scene: DT1 pixels -> palette -> per-atlas pack; models, preset, LOD adds) + export atlases
   -> upscale    (MXL maps_upscale + pinned Real-ESRGAN x4plus, per tile; checks; redraw of failing floor cells)
   -> stage 4x   (same scene, --albedo = upscale output; floor padding; band split; BC3 write; BC1 + mip cap)
   -> light      (classic ambient + lamps; verify)
   -> lay all maps, rename wall groups per map, dedup atlases, merge LOD table, reference check, compare with git
   -> CACHE/installed/<key>  -> junction (dev install) or copy into files/data (release) -> modkit build -> 7z packs
```

- Map list: `install.py:106-135` `maps()`. One entry per DS1 in `tiles/pd2r25d/` named by `lvlprest` File1-6 for
  levels >= 170; its DT1s are the `lvltypes` row's files selected by `Dt1Mask` (`:129-130`). 132 DS1s and 132 presets
  are in git (counted).
- **Where legacy art enters:** `install.py:558-560` hands each DT1 to the stage: `pd2assets/` ones from git, the rest
  from the D2R CASC extract (`d2r_extract`, `:227-252`); palette `data/global/palette/act<n>/pal.dat` (`:555`).
  The stage copies them to a temp tree (`stage.py:731-736`), blanks hidden DS1 cells (`drawn_only`, `:126`, `:738`)
  and runs MXL `sprite_scene` in a subprocess (`:747-750`) with six wrappers (`:663-680`).
  MXL decodes DT1 pixels and packs them: `MXL:tools/sprite_scene.py:534-557` `make_atlas` (palette lookup, 4 px
  padding per tile `MXL:tools/walls_sprite.py:42`, colour bled into the padding).
- **Atlases.** Walls: one atlas per tile file and palette ("group"), written as `wallsprite/t/<group>_alb.texture`.
  Floors: one per map, `wallsprite/m/<stem>_floor_alb.texture` (`stage.py:49`). Each map builds alone, so install
  renames wall groups to `t/<group>-<stem>` (`install.py:585-596`, #2494).
- **Exchange format.** `--export DIR` writes `<name>_atlas.png` plus `<name>_atlas.json` (`atlas_xy`, `sprite_rect`
  per tile): `stage.py:474-479`, `:550-555`, `MXL:sprite_scene.py:569-575`. `--albedo DIR` reads a picture of the same
  layout at any whole multiple and keeps its alpha: `MXL:sprite_scene.py:560-583`. MXL's own docstring calls it "the
  owner-made picture". This is the existing seam for outside art.

### B2. 4x upscale (VERIFIED)

- Model and pins: Real-ESRGAN v0.2.5.0 `realesrgan-ncnn-vulkan`, model `realesrgan-x4plus`, tile size auto, GPU auto
  (`upscale.py:45-55`); four files pinned by sha256 and checked before every run (`:268-278`). Device on record:
  Vulkan 0 NVIDIA RTX 5070 Ti (`C:\pd2r-cache\25d\devices.json`, read).
- MXL calls: `upscale.py:425-443` imports `maps_upscale` from the MXL checkout, replaces `maps_upscale.mu._esrgan` with
  the per-tile cache wrapper (`:437`), and calls `maps_upscale.upscale_atlas(png, table, 4, METHOD, esr)` (`:440`).
  MXL crops each cell, sets floor diamonds in a lattice of themselves, runs the exe once per batch
  (`MXL:tools/monster_upscale.py:107-123`), takes alpha from Lanczos (`alpha_up`) or an exact diamond
  (`MXL:tools/maps_upscale.py:67-83`, `:105-126`), bleeds colour 8 texels outside the cells and back-projects colour to
  the classic pixels (`:146-185`).
- Our additions: cell checks on every atlas (`check_atlas`/`check_cell`, `upscale.py:210-264`): missing cell, alpha
  loss <= 2%, no alpha outside the art grown 2 px, edge halo <= 8 luminance levels, floor seam ratio <= 1.5.
  A failing floor cell is redrawn (`repair`, `:194-207`; `floor_cell`, `:171-191`) **after** the cache, on every run.
- Other MXL call sites: install uses `d2r_model` (`install.py:635-637`) and `model_lod_desc.add` (`:727-728`); light uses
  MXL `write_classic_biome` and `point_entity` (docstring `light.py:8-16`); automap uses MXL `hdkit.view.mapview`
  (`automap.py:279`, `:293`). Install does not use the local-tools checkout: it downloads the pinned zip to
  `CACHE/mxl-71a840313da4` and runs a renamed copy `CACHE/pd2r25d-71a840313da4` (`install.py:62-63`, `:202-224`,
  `:1053-1054`) unless `PD2R_MXL` is set. The local-tools checkout serves the gated tests and research.

### B3. Stage 4x: padding, split, BC1, mips (VERIFIED)

- Floor write, `split_write_floor` (`stage.py:458-515`): `solid_edges` grows alpha 2 texels (`:480`), then
  `pad_floor_edges` (`:423-455`, called `:483`), then a picture over 8192 (`TEX_MAX_SIDE`, `:57`) is cut into row bands
  (`floor_bands`, `:411-420`; a band is a plain crop with every tile's padding whole), one texture and one model set
  per band (`:487-513`).
- Wall write, `split_write_groups` (`:518-581`): same band cut for wall atlases over 8192 (`-b<n>` names).
- Texture write: MXL `write_texture` -> `d2r_texture.write_bc3` with `SET_MIPS + log2(scale)` = 7 mips
  (`MXL:sprite_scene.py:586-589`). Then `to_bc1` (`stage.py:372-398`, called `:755-757`) rewrites BC3 as BC1 (format
  58) block by block with integer arithmetic (`bc1_blocks`, `:336-369`). Floors keep mips 0-3 only (`floor_mips`,
  `:328-333`); walls keep 7.
- `atlas_textures` (`:290-325`) fails the build when an atlas has no `--albedo` picture ("would fall back to 1x"), when
  its table differs from this build's layout, or when a texture is not BC1 at the expected size and mip count.

### B4. Install, caches and keys (VERIFIED)

Cache root: `PD2R_25D_CACHE`, else `PD2R_CACHE\25d`, else `.cache\25d` (`install.py:71-78`).

| Path under the cache | Holds | Key | Invalidated by |
|---|---|---|---|
| `esrgan/tiles/<k[:2]>/<k>.png` | raw Real-ESRGAN output per picture sent to the exe | `upscale.py:333`: shape, model, pixel sha, env (pins, method, scale, runtime, devices, MXL upscale code) | a new picture, pins, Python/numpy/Pillow version, GPU list, 3 MXL files |
| `esrgan/objects/<key>.png/.json` | MXL's whole 4x atlas before the redraw | `upscale.py:300-301`: sha of the 1x atlas PNG, its table, env | any change of the atlas or its packing |
| `maps/<key>/out` (+ `.done`, `.sha`) | one map step's output: stage 1x, upscale, stage 4x, light | `map_key` `install.py:322-345`; `ku` `:565`; `k4` `:570`; `light_key` `:479-486` | see below |
| `installed/<key>/` | the checked image tree all slots junction to, read only, with `.manifest.json` | `cache_key` `:255-266`, called `:1044` | D2R `.build.info`, excel tables, LOD table, DS1s, PD2 DT1s, lamp tables, code, MXL rev, pins, map list |
| `devices.json`, `esrgan.lock`, `mxl-*`, `pd2r25d-*`, `realesrgan-v0.2.5.0` | probe result, GPU lock, tool downloads | | |

- Step chain (`build_map`, `install.py:549-579`): `k1` covers the DS1, PD2 DT1s, the map's table rows, the map's D2R
  files, stage code, MXL code, runtime, devices. `ku` covers the tree sha of `s1/export` and upscale code. `k4` covers
  `k1`, the tree sha of `s1/1x` and **the tree sha of the upscale output** (`atlas=kept_sha(up)`, `:570`). The light
  key covers the tree sha of the stage 4x output (`:577`).
- Code in a key is `code_used` (`:430-450`, #2505): the AST of each top-level def, class or assignment the step's tool
  can reach from its `__main__`, not whole files. `PD2R_25D_FINE_KEYS=0` rolls back to whole files.
  The installed key hashes `code_used` of install plus `STEP_TOOLS` (`:262-263`, `:349`).
- Reuse rule: `verify_installed` (`:838-872`) reuses a tree only when it holds every file its manifest lists and git's
  scene files are the ones it was checked against (#2621).
- Assembly on a new key (`build`, `:702-736`): `lay_map` (`:643-673`), `dup_atlases` (`:679-699`, drops byte-equal
  atlases and re-points models), `merge_lod`, `check_references` (`:739-768`), then `check_against_git` (`:775-795`):
  every non-image output must equal git's copy, else nothing is published.
- Dev install: `tools/install.ps1:95-101` clears stale image copies, `:146-152` unlinks, `:181-184` runs
  `pd2_25d_install.py --game --data --toolkit --link <mod data>`, which junctions the two image folders (`point`,
  `install.py:906-934`).
- Pruning: `prune_installed` keeps 4 trees plus any a slot junction points into (`:996-1019`).
  `tools/prune_25d_cache.py` computes live keys by running each checkout's own key code (`KEYS`, lines 40-80) and never
  touches `esrgan/objects` or `esrgan/tiles`.

**Measured size of `C:\pd2r-cache\25d` (this note, 2026-12-05, list-only `robocopy /L`, logical bytes):**

| Folder | Files | GiB |
|---|---:|---:|
| `maps` (4,174 entries) | 868,559 | 365.57 |
| `installed` (5 trees: 21.77, 9.21, 9.21, 9.09, 9.09) | 137,790 | 58.38 |
| `esrgan/tiles` (256 shard folders) | 23,765 | 28.37 |
| `esrgan/objects` (2,487 atlas entries) | 4,974 | 21.53 |
| tool downloads, `mismatch-*` | ~2,800 | 0.53 |
| **Total** | | **~474** |

Drive C: 364 GiB free. `KEEP_INSTALLED`'s comment "~22 GiB each" (`install.py:81`) predates BC1.

### B5. Release (VERIFIED)

- `release.yml:82-86` (self-hosted runner, `PD2R_CACHE` from a repo variable) runs
  `py -3 tools/pd2_25d_install.py --game <the 3.4 build>` before `modkit build`. Without `--link` it copies the tree
  into `files/data` (`lay`, `install.py:875-892`). The two image folders are gitignored (`.gitignore:16-18`).
- Packs: `release.toml` `[packs]` groups the staged tree: `layouts`, `pd2-tiles`, `shared-art`, one
  `art-<act>-<tileset>` per D2R tileset, `art-pd2assets`, `art-floors`, `art-other`; 1 GiB budget per pack; an
  unchanged pack is reused by URL from the release that first shipped it.
- Sizes on record: installed tree 21.77 GiB at BC3, 9.09 GiB after BC1 + dedup; download 1.20 GB then 0.87 GB
  (`texture-footprint.md:10-15`, `:149`). Measured now: current trees 9.21 GiB, 27,854 files. `v0.4.0-alpha`:
  `PD2Resurrected-0.4.0-alpha.7z` 996,390,927 bytes; 50 assets, 1.83 GiB in all (`gh release view`).
- Players never run the pipeline or Real-ESRGAN (`install.py:9-10`).

### B6. Tests and CI (VERIFIED)

- `tools/tests/test_pd2_25d_stage.py` (38 tests), `_install.py` (36), `_upscale.py` (15), `_light.py` (19),
  `_automap.py` (21), `test_prune_25d_cache.py` (12). Fixture tests run in CI. The MXL, Real-ESRGAN and extract tests
  are gated on `PD2R_MXL`, `PD2R_S14`, `PD2R_D2R_EXTRACT`, `PD2R_ESRGAN` and skip in both CI tiers
  (`docs/agents/ci-tiers.md:30-39`).
- No workflow except `release.yml:86` calls a `pd2_25d` tool (grep). `table-diff` and `unit` never build images.
- `test_pd2_25d_upscale` injects its own `upscale` and `redraw` callables (`upscale.py:407-409`): the pattern for
  testing an art path with no GPU, network or key.

### B7. Speed rules (#803 `docs/research/process/pd2-merge-speed.md`, restated in `docs/agents/maintainer.md:68-80`)

The #803 note measured a 23-minute merge: 97% was one rule on one core of pure Python; 28% of commits invalidated it
because its key covered whole imported modules. Its lessons, as the maintainer rules state them (VERIFIED):

1. Measure first (process CPU and IO, `cProfile`) before naming a cause or a fix.
2. A cache key covers only the code and inputs the step runs, not whole modules (#2505).
3. While a build runs, defer every edit to a file a key covers (`pd2_25d_*.py` and what `code_of` reaches).
4. Build a shared output once and point consumers at it (shared cache, `installed/<key>`); no per-lane caches or copies.
5. A prewarm calls the install's own path with the same tables and export; prove 100% hits on one DS1 before going wide.
6. Never hand-assemble an install tree; use `install.ps1 -Data .`.
7. Parallelise per-DS1 work (#803 item 2; install does: `jobs()`, `install.py:515-517`).

### B8. Timing on record (VERIFIED as quoted; none re-measured)

| What | Figure | Source |
|---|---|---|
| Full regeneration, cold, 132 maps, 143 GPU tile misses | 39 min 20 s | PR #2845 body |
| Repeat on a warm cache, all 132 maps cached | 136 s; parity re-run 278 s | PR #2845 body |
| New installed key with steps cached / repeat install | 199 s / 0.45 s | #2493 (owner memory note) |
| One large map (fortress1), upscale cached | 152 s alone, ~2 min in the pool | PR #2847 body |
| 7 maps rebuilt cold, 14 jobs, no GPU | ~2 min | PR #2846 body |
| Clean CPU per map, all four steps, tile cache warm | 9 s to 60 s | `25d-fine-cache-keys.md` |
| Key hashing, 132 maps x 3 steps | 4.48 s whole-file, 0.21 s fine | same |
| A mis-keyed prewarm | 5+ hours of GPU partly redone | #2353 (owner memory note) |
| First 2.5D build on a fresh machine | "several hours" | `docs/process/contributor-qualification.md:24-26` |

### B9. Inventory figures useful for costing (VERIFIED as quoted)

- 1,087 albedo atlases before dedup (939 wall, 148 floor); 386 were byte copies (`texture-footprint.md:26-27`, `:64`).
- 125 maps / 141 floor textures hold 20,905 floor tiles, 16,035 of them full diamonds (#2841 audit comment).
- 68% of 1x tile area repeats a tile already seen across the 132 maps (`texture-footprint.md:75-76`).
- `esrgan/tiles` holds 23,765 pictures. ASSUMED upper bound on distinct tile pictures: it also holds lattice canvases,
  redraw variants and entries of older env keys.

## C. Invariants from the geometry fixes

All four fixes merged to `migration/loader-1.4.0`, which reached `next` in `97b356d0`.

| Fix | What was wrong | What it changed | A repaint path must |
|---|---|---|---|
| #2843 (`a5d9ecdf`, closes #2840) then #2845 (`1c673213`, closes #2841 and #2838) | MXL gives a full floor diamond `diamond_alpha(79, 160, 4)`, inscribed in the 79-row sprite. The mesh draws the 80-row diamond. Alpha ends 0.5-1.25 classic px short of the two lower edges; BC1 stores those texels as transparent black; bilinear taps draw a dark line on every join. All 125 maps were affected alike | `pad_floor_edges` (`stage.py:423-455`) extends each complete diamond's edge colour into its own 16-texel gutter; cuts deeper than `RIM_DEPTH` 3 px keep transparency. #2845 removed the two-map allow-list and capped floor mips at 0-3 (`floor_mips`), because mips 4-6 mix neighbours past the gutter | enter before the stage 4x write, so the padding still runs on it. Keep the cell's alpha as the pipeline makes it. Keep clean colour out to the diamond edge: the gutter copies the outermost opaque texel of each row. Paint nothing that relies on gutters or on mips 4-6 (#2850 is the open repack follow-up) |
| #2846 (`b12d13de`, part of #2844) | MXL capped a scene at D2R's largest stock scene (4,423 pieces) and silently dropped 8,159 upright pieces on market2, jungle1-2, tristmap/v2/v3, urehcity (7,034 orientation-14 trees) | `scene_budget` (`stage.py:637-644`) uses MXL's in-game-measured budget (8,620 pieces, 7,999,943 bytes); `budget_checked` (`:647-661`) fails the stage on any drop | leave stage 1x alone. The 1x atlases are built before the cap, so export tables already list every tile: take the art inventory from export tables, not from preset placements |
| #2847 (`cd1255d9`, part of #2838; other 117 maps regenerated in #2845 commit `a48fcd05`) | A DS1 stores a north corner once, as orientation 3. Classic also draws the orientation-4 left face (1.13c D2Common rva 0x68f00). MXL listed only stored orientations: black triangles on frozenriver1; 7,652 cells in 121 of 132 DS1s | `drawn_walls` (`stage.py:587-608`) follows each orientation-3 wall with its orientation-4 face of the same style, sequence, cell and layer, unless the DS1 authors it | cover the orientation-4 companion tiles: they are in the wall atlases only since this fix (up to 384 new pictures, 106 keys). Any export or repaint made before `1c673213` lacks them. The #2838 issue text says the gaps "appear with the repaint" too |
| Pillars (#2844, closed) | Ancestral Trial's free-standing ice pillars are orientation-3 corners, style 1, sequence 3/4. They were the #2847 class, not a separate one | fixed by #2847; final audit at `1c673213`: frozenriver1/2/3 upright pieces legacy = converter = preset (1031, 1021, 1316) | same as above; verify pillar cells (53,74), (56,76), (54,84), (71,101), (27,74), (41,18) in HDKit after any art change |

Other stage wrappers a repaint must not disturb (VERIFIED, `stage.py:663-680`): hidden cells not drawn (#2452),
special tiles 10/11 of style < 8 drawn (#2569), tile variants pooled across DT1s by rarity (#2565).

**"jungle1: 398 floor tiles across two atlas bands"**: source is the #2841 audit comment by the owner account,
<https://github.com/synpoox/pd2-resurrected/issues/2841#issuecomment-7436319581>, table row
`| jungle1 | 2 | 398 | 396 | ...` (bands, tiles, full diamonds). PR #2845's body cites "jungle1 2 bands" in its
replica check. It is not in any repo file (grep).

## D. Integration point for pre-authored 4x art

### D1. Recommended: one optional step in `build_map`, between upscale and stage 4x

Plug in at `tools/pd2_25d_install.py:569-570`, after `up = cached_step(...)` and before `k4 = step_key(...)`:

```python
art = art_for(s1 / "export", ART)   # {cell content sha: art png sha} for this map's cells; {} for most maps
if art:
    ka = step_key(step="art", atlas=kept_sha(up), export=kept_sha(s1, "export"), art=art, code=code_of(ART_TOOL))
    up = cached_step(store, ka, w / "art", lambda o: run(TOOLS / ART_TOOL, "apply", "--mxl", mxl,
                     "--export", s1 / "export", "--up", up, "--art", ART, "--out", o), hits)
```

The new tool (one new file under `tools/`, with a fixture test and a `tools/README.md` line) reads the upscale output
folder and writes the same exchange format: `<name>_atlas.png`, the unchanged tables, and a manifest. For each cell
that has an override it replaces the cell's colour, keeps the pipeline's alpha, bleeds colour outside the cells again
(as `MXL:maps_upscale.py:183`), and runs `upscale.check_atlas` on the result. A map with no override skips the step.

Why this is the smallest change (VERIFIED from the key code unless marked):

- **Stage, upscale and light files are not edited**, so `k1`, `ku`, the light key, `esrgan/objects` and `esrgan/tiles`
  keys do not move. `code_of` of those tools never reaches `pd2_25d_install.py` (they do not import it).
- `k4` already hashes the albedo folder (`atlas=kept_sha(up)`, `:570`) and the light key hashes the stage 4x output
  (`:577`). Override content therefore re-keys stage 4x and light **only for maps that have overrides**.
- Everything after the albedo folder runs unchanged on the repaint: `pad_floor_edges`, band split, BC3 write, `to_bc1`,
  floor mip cap, `atlas_textures`, light, `dup_atlases`, the LOD merge and the git comparison. The 4x and 1x builds
  differ only in `*_alb.texture` files (`phase2a-4x.md:19-21`), so no file in git changes and `check_against_git` holds.
- Real-ESRGAN stays the base layer and the fallback for every cell without an override.

Three key edits are required, all in `install.py`:

1. The new step key `ka` (above) carries the per-cell art hashes.
2. **The installed key must carry the art manifest.** `cache_key` (`:255-266`) today knows nothing about art, and
   `verify_installed` checks only git's scene files, so a stale `installed/<key>` tree would be reused after an art
   change. Add the manifest to the hashed `files` list at `:257-258` (the `LAMPS` precedent), and add the tool to
   `STEP_TOOLS` (`:349`) so its code is in the installed key.
3. `tools/prune_25d_cache.py` `KEYS` (lines 62-78) must compute `ka` and derive `k4` from the art output, or
   `--delete` treats art, stage 4x and light entries of overridden maps as orphans.

Cost of landing it (ASSUMED from the B8 figures, not measured): editing `install.py` changes the installed key once for
every checkout on the new code: one assembly and publish (136-278 s warm) and one new 9.2 GiB tree. No map step re-runs
and no GPU work. It must land while no build runs.

### D2. Identity of an override

- **Per tile, by content** (recommended): sha256 over the cell's width, height, alpha mask and the RGB of its opaque
  pixels, read from the install's own `s1/export` atlas with its table (`cells()`, `upscale.py:80-84`). The same legacy
  tile in v2/v3 variants and sibling maps then gets the same art, so `dup_atlases` keeps deduplicating and one paid
  generation serves every reuse (68% of tile area repeats). ASSUMED: masking transparent pixels is enough to make the
  hash independent of atlas neighbours (bleed is 4 px and tiles own 4 px of padding each side,
  `MXL:walls_sprite.py:42`, `:237`); prove it on one DS1 by counting hash collisions across two maps of one tileset.
- **Per atlas** (possible, brittle): `--albedo` is per atlas, and `upscale.json` already records `in_png` and `in_json`
  shas (`upscale.py:474`). But any change of a map's tile set repacks the atlas (#2847 did so for 121 maps) and
  orphans the art. Use whole-atlas pictures for authoring and HDKit join review only; store per tile.
- Art store: content-addressed blobs outside git with a small manifest in git (cell sha -> art sha, size, provenance).
  Precedents: MXL's own store and manifest (`MXL:maps_upscale.py:188-246`), and install's pinned downloads
  (`fetch_zip`, `install.py:161-185`, `:1053-1058`). Art is immutable: a new picture is a new sha and a manifest edit.

### D3. Alternative considered: paste inside `pd2_25d_upscale.atlas()`

Between `upscale.py:466` and `:467` (after the cache copy, beside `repair`). Same pixels, smaller diff, but it edits a
step tool: `ku` re-keys for all 132 maps (one CPU pass of the upscale step each), `ku` must then carry art hashes, and
`repair` must be taught to skip overridden cells. Rejected: wider re-key and an edit to a cache-keyed step file.

### D4. What must not change

- `esrgan/tiles` and `esrgan/objects` keys and contents; `PINS`, `MXL_REV`, `MXL_CODE`, `runtime()`, `devices`.
- `map_key`, the `ku` formula, `light_key`, `code_used`; `STEP_TOOLS` only grows by the new tool.
- `stage.py` wrappers and constants: `drawn_walls`, `pooled_variants`, `scene_budget`, `budget_checked`,
  `pad_floor_edges`, `RIM_DEPTH`, `ATLAS_PAD`, `floor_mips`, `TEX_MAX_SIDE`, `floor_bands`, `to_bc1`, `bc1_blocks`.
- Atlas layout: `make_atlas`, padding, table format, atlas and texture names, wall group renames, release pack groups.
- The check gates (`ALPHA_LOSS_MAX`, `HALO_MAX`, `SEAM_MAX`): art that fails is fixed offline, never waived per cell.
- No DS1 object edits; no file under `files/data` changes for art.
- No edit to any cache-keyed file while a build runs. Any prewarm of art steps goes through `install.ps1 -Data .` /
  `pd2_25d_install.py` itself and is proven on one DS1 (100% hits) before going wide.

### D5. Keeping CI and ordinary installs free of paid generation

- Generation is a separate offline authoring tool that only writes blobs and manifest rows. Install, release and CI
  read blobs by sha. No API key, client library or network call to a model sits on the install path.
- A manifest row whose blob is missing fails the install with the sha and the fetch location. It never falls back to
  Real-ESRGAN for that cell: the keys already name the art, and a silent fallback would publish a different tree
  under the same key.
- CI: `table-diff` is untouched (no `files/data` change). `unit` runs fixture tests only: the art tool's tests pass
  fake cells and a temp art folder, as `test_pd2_25d_upscale.py` passes its own `upscale` callable. Tests that need
  MXL stay behind `PD2R_MXL` and skip in CI.
- Players get textures from release packs. A changed atlas changes only its pack; `art-floors` holds every floor, so
  any floor repaint re-ships that group's packs.

## Not checked

- Which `installed/<key>` is `next`'s current key (no key code was run).
- Whether repaint pixels pass `HALO_MAX` and `SEAM_MAX` (the pilots' art is not in the repo or the cache paths read).
- 7z size of repainted atlases; cross-tile joins (the seam check tests a tile only against itself, `upscale.py:103-121`).
- The pinned toolkit's HDKit commands for join comparison (toolkit not read here).

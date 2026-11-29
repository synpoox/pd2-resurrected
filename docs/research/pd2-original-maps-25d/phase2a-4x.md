# Phase 2A: deterministic 4x tile atlases (#2323)

Part of #2319. Follows the 1x proof of #2321 (`phase0-dclone.md`, PASS in #2322). It changes the tile art only: the
level's DS1, scene, models and `model_lod_desc.bin` are the 1x build's, byte for byte.

## Pipeline

1. `tools/pd2_25d_stage.py build ... --export DIR` is the 1x build. It also writes each atlas in MXL's exchange format,
   `<name>_atlas.png` plus its tile table `<name>_atlas.json` (`atlas_xy` and `sprite_rect` per tile). With `--export`
   the 1x outputs stay the same as the tested `uberdiablolvl-1x-r2` overlay (all 37 hashes match).
2. `tools/pd2_25d_upscale.py atlas --export DIR --cache C --out UP` checks the pins, then runs MXL
   `maps_upscale.upscale_atlas` on each atlas. That step does Real-ESRGAN x4plus tile by tile, sets each floor diamond
   in a 3x3 lattice of itself, takes alpha from Lanczos with a soft threshold (the floor diamonds get an exact diamond
   alpha), and back-projects colour to the classic pixels. Our tool adds the cache and the cell checks. It writes
   `UP/<name>_atlas.png` at 4x, a copy of each table and `upscale.json`.
3. `pd2_25d_stage.py build ... --albedo UP` builds from those atlases. MXL `sprite_scene` writes each atlas through its
   shared writer, `write_texture` -> `d2r_texture.write_bc3`, with `SET_MIPS + log2(scale)` mips. The stage then checks
   three things for each atlas: the `--albedo` table equals this build's own layout, the texture is format 62 (BC3 sRGB)
   at the picture's size, and the mip count is 7 at 4x. LOD registration is unchanged. The `model_lod_desc` merge and
   its audit are the 1x ones, and the 4x and 1x builds differ only in the three `*_alb.texture` files (checked in the
   gated test).

`pd2r-25d-stage\l2323_build.ps1 -Out <dir>` runs all three steps (cache: `pd2r-25d-stage\l2323-cache`).

**Exchange format and 1x fallback.** Both are unchanged MXL behaviour. Without `--albedo` the build is the 1x one. With
`--albedo`, any atlas whose picture is missing falls back to 1x in `sprite_scene`. The stage reports that case as a
problem ("would fall back to 1x"), so a 4x overlay is never partly 1x without anyone noticing.

## Pins

| What | Value |
|---|---|
| Tool | realesrgan-ncnn-vulkan, Real-ESRGAN v0.2.5.0 (`realesrgan-ncnn-vulkan-20220424-windows.zip`, 45,474,481 bytes; file dates 2022-04-24) at `%USERPROFILE%\source\repos\realesrgan-ncnn-vulkan` |
| `realesrgan-ncnn-vulkan.exe` | `07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c` |
| `vcomp140.dll` | `8f72ef2e483465444b2059fc6744d6cb22cd8d8a27f6fa56befd2a42dcd0f78b` |
| Model `realesrgan-x4plus.bin` | `713ee713b0353afaa27976f0563a64a5043bd70b9bd8936c2e26e25ebcdbcddf` |
| Model `realesrgan-x4plus.param` | `35330ececcea33b6c397a72548e788d5d53becee4734c50b7fada36e89f10a86` |
| Method | MXL `esrgan:realesrgan-x4plus`, scale 4, back-projection on; tile size auto (`-t 0`), GPU auto (`-g` default) |
| Licences | realesrgan-ncnn-vulkan MIT (Xintao Wang); models BSD-3-Clause (Real-ESRGAN); ncnn BSD-3-Clause (Tencent); vcomp140.dll VC++ redistributable |
| MXL2012-D2R | `71a840313da4530f2bc4bf92b6513706fcf2364d`, MIT; `maps_upscale.py`, `monster_upscale.py` and `projtemp.py` are hashed into the manifest and cache key |
| Device / runtime | Vulkan device 0 NVIDIA GeForce RTX 5070 Ti (driver 610.88), also lists 1 AMD Radeon Graphics; Python 3.13.6, numpy 2.5.4, Pillow 13.0.0, Windows 11 |

`pd2_25d_upscale.py` refuses to run when any pinned file's sha256 differs. The upstream release publishes no digests,
so these hashes are the local unpacked files.

## Determinism and cache

- Two cold runs (new caches and new output folders) gave identical atlases, tables and `upscale.json`. The 4x builds
  from them were identical too, file for file. Real-ESRGAN on the pinned exe and device gave the same bytes on every
  run. `DeterministicUpscaleTests` checks this. It runs when `PD2R_MXL`, `PD2R_DHC`, `PD2R_S14`, `PD2R_D2R_EXTRACT`
  and `PD2R_ESRGAN` are set (about 2 minutes), and it passed.
- Cache key: the sha256 of the atlas, its table, the pins, the method, the MXL code, the runtime and the device list.
  A warm hit is used only when the cached picture's sha256 equals the one recorded when it was stored. Otherwise the
  atlas is upscaled again (a unit test tampers with an entry to check this). The cell checks run on every hit too.
- MXL `projtemp`, on import, moves the process temp folder into the MXL checkout. The tool undoes that and gives the
  upscaler its own work folder, so the MXL checkout stays read-only.

## Cell checks (`check_atlas`)

These run on every cell of every atlas. Unit fixtures cover each check. The fixtures are a seamless floor diamond,
whose texture repeats on the floor grid, and a wall cell.

| Check | Rule | Fixture defect caught | UberDiabloLvl 4x |
|---|---|---|---|
| Missing cell | a cell with classic alpha has some alpha at 4x | cell zeroed | 0 |
| Alpha loss | at most 2% of the classic opaque pixels fall under half alpha (4x4 mean). In a `_floor` atlas the 2 texels of grown alpha (`solid_edges`) are left out, since the exact diamond replaces them | half the alpha cut | 0 |
| Alpha outside | no 4x alpha beyond the classic art grown by 2 pixels, and none outside every cell | a block between the cells | 0 |
| Halo | the mean luminance shift of the 4x edge band against its classic pixels stays within 8 levels | edge band darkened to a third | max 0.62 |
| Seam (floor) | in a lattice of the tile on the floor grid, the mean step across joins at 4x is at most 1.5 times the classic art's | a +-30 brightness ramp | max 1.16 |

How the limits were set, on the 25 real floor tiles:
- The shipped pipeline's seam ratio is 0.92-1.16 (median 1.02). A +-15 ramp gives a median of 1.85. A dark ring
  (edge band 30% darker) gives a halo of -8.6 to -12.6 levels, against at most 0.25 for the shipped pipeline.
- Upscaling each tile alone without the lattice gives a seam ratio of 0.68-1.00 on this art. MXL bleeds colour outward
  before the upscale, so this art shows no seam even without the lattice. The seam check therefore finds steps and
  drift at the joins. It does not prove the lattice is needed.

## The 4x overlay

`%USERPROFILE%\source\repos\pd2r-25d-stage\uberdiablolvl-4x` has 37 data files (52.9 MB, against 12.9 MB at 1x),
`manifest.json` and `upscale.json`. It has 3 atlases at 4x: `act4-fort-foregate-a4` (4096x4096), `act4-mesa-inv_wall-a4`
and `uberdiablolvl_floor` (2048x4096 each). Each is BC3 with 7 mips. The 1x overlay `uberdiablolvl-1x-r2` is untouched.

Install for a game check (owner slot, after the usual `tools\install.ps1 -Game <slot> -Data . -NoValidate`):
`Copy-Item %USERPROFILE%\source\repos\pd2r-25d-stage\uberdiablolvl-4x\data\* <slot>\mods\PD2Resurrected\PD2Resurrected.mpq\data -Recurse -Force`.
Expected: the same layout, collision and occlusion as the 1x PASS. Fort walls, foregate stone and the mesa floor
should look sharper, with no stair-stepped edges at 4K and no seam lines between floor diamonds. Colour and painted
light should match 1x, since back-projection holds the 4x4 averages to the classic pixels. No dark fringes should
appear on wall cut-outs.

## Gaps (new code, each for a demonstrated gap)

1. **Passing `--export` and `--albedo` through the stage.** `pd2_25d_stage` had no way to reach these `sprite_scene`
   options. Two arguments, plus `atlas_textures()`. MXL has no path-free check that an albedo build used every
   picture with a matching layout and wrote BC3 with the right mips.
2. **Pin and cache layer.** MXL's `maps_upscale.py atlas` takes the exe from env or a default path without checking
   it, and it caches nothing locally. Its art store (`store` and `fetch`) needs `/d2work/mxl2012-art`. Our tool keys
   by content and checks hashes on reuse.
3. **Cell checks.** MXL measures whole maps (`maps_audit.py`, `maps_rounds.py`, both need its map server). It has no
   per-cell gate for missing cells, alpha, halos or seams.
4. **Temp folder.** MXL's CLI writes its work files into its checkout (`projtemp`). The tool calls
   `upscale_atlas` in-process with its own work folder instead.

## Not covered

- Determinism was proved on one machine and one device. Another GPU or driver changes the device list and with it the
  cache key, but whether its output is identical is not tested.
- No game run here. The game check goes through main (Slot3).
- BC1 for the atlases (MXL notes it would halve the texture size) was not tried. The textures stay on the shared
  BC3 writer.

## #2342: grey blacks

Mean of the classic near-black pixels (palette max channel 24 or less), per atlas, sRGB 0-255. The 4x stages are 4x4
averages. The textures do not lift black:

| Atlas | 1x PNG (palette) | 1x BC3 | ESRGAN raw | back-projected | 4x BC3 mip 0 / 2 |
|---|---|---|---|---|---|
| foregate | 13.17 | 12.61 | 12.85 | 13.20 | 11.96 / 12.62 |
| inv_wall | 7.12 | 6.39 | 5.95 | 7.17 | 5.76 / 6.40 |
| floor | 16.80 | 16.16 | 15.75 | 16.84 | 15.95 / 16.19 |

Every 1x pixel is an exact act4 palette colour, and D2R's `pal.dat` matches PD2's `Pal.PL2`. The formats match stock
D2R (`act4_fort_marble01`: ALB 62, sRGB BC3; NRM/ORM 61, linear). The black ground (`black_alb`) is (0, 0, 0) at all 11
mips. act4_fort's fog densities are 0 and its LUT is `default.dds`. Its vis matches act4_diab except for particles.

The lift comes from the light. The stock act4_fort key light (power 25, `specularContribution` 1.0) reflects off every
dielectric surface (F0 0.04). On black or near-black albedo that grey sheet is brighter than the diffuse light. MXL
found the same on its classic maps: the area off the floor read 33/255, and 3 or less with the key's `spec` at 0
(`sprite_scene.py` `CLASSIC_LIGHT`, `docs/maps-hd.md`). Classic has no specular light. `pd2_25d_stage.py build` now
writes the biome's own day vis with the key specular at 0.

## #2418: built by the release and dev installs, not in git

Git keeps the 4x maps' DS1s, presets, biome and light files, the PD2 tile files and `model_lod_desc.bin`. The models and
textures (`files/data/hd/env/model/pd2r25d/`, `texture/pd2r25d/`, about 320 MB) are gitignored. As in MXL2012-D2R, players never
build them: the release workflow runs `tools/pd2_25d_install.py` before `modkit build` and the images go into the release
7z; dev installs (`tools/install.ps1 -Data`, agents and slots) run it the same way. The tool reads the D2R files it needs from the game folder's CASC (the
toolkit's CascLib), downloads MXL2012-D2R at its pinned commit and the pinned Real-ESRGAN once into
`%LOCALAPPDATA%\pd2r\25d`, runs stage 1x, upscale, stage 4x, light and verify for the three Cistern variants, and copies
the images into `files/data`. Every other output must equal git's copy (`model_lod_desc.bin`: every entry the same), so
a rebuild is the tested scene. The classic lamps come from `tools/data/pd2_25d_lamps/` (PD2's own lamp columns): the
merged tables carry D2R's column names and some of D2R's lamp values. On this PC a cold build gave all 410 images
byte for byte as the #2420 commit had them. A rebuild with unchanged inputs only copies.

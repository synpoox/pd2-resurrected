# 2.5D texture footprint: baseline and candidates (#2507)

Research for #2507, 2026-12-03. Measured on the installed tree `C:\pd2r-cache\25d\installed\5cd3b6225f57370b7473c216`
(the build the 1.4.0 migration slots link to). Nothing here changes the pipeline: the owner picks a configuration, and
the lane that owns `tools/pd2_25d_*.py` implements it. Scripts, candidate trees, composites and screenshots stay outside
Git, in `C:\pd2r-cache\scratch-2507\` (scripts named below) and `C:\D2RTestSlots\runs\lane-2507\screenshots\`.

## Verdict

- **Installed today: 21.77 GiB** (27,618 files), not ~13 GB. Albedo atlases are 95.6% of it; models are 0.95 GiB.
- **Download today: 1.20 GB** (1.19 GB of atlases, 4 MB of models) (7z with the toolkit's `package_release.py` settings). The atlases compress to
  about 5%: most of an atlas is empty, cut-out space, and copies compress away in a solid archive.
- **Recommended: BC1 albedo + exact-duplicate dedup, full resolution.** Installed 21.77 to **9.09 GiB** (-58%), download
  1.20 to **0.87 GB** (-27%). Loads with no crash on two 2.5D levels; in-game screenshots differ from today's by
  a mean of 1.0-1.4 levels out of 255. Both steps are deterministic.
- **Not recommended: dropping the top mip.** The largest saving (to 6.15 GiB, or 2.99 GiB with BC1 + dedup), but the
  game samples the top mip at 1080p: walls and floors are visibly softer.

## Baseline

The tree is one albedo atlas texture per tileset and map, plus the shared `black_*` / `flat_*` maps. Every albedo is
format 62 (BC3 / DXT5, sRGB), 7 mips. The top mip is 75.0% of the bytes, mip 1 18.75%, mips 2-6 together 6.25%.

| Part | Files | Installed |
|---|---:|---:|
| Wall and object atlases (`wallsprite/t/*_alb`) | 939 | 12.60 GiB |
| Floor atlases (`wallsprite/m/*_alb`) | 148 | 8.22 GiB |
| Models (`*.model`) | 26,525 | 0.95 GiB |
| Shared maps (`black_*`, `flat_*`) and the manifest | 6 | < 0.01 GiB |
| **Total** | 27,618 | **21.77 GiB** (23.38 GB) |

Atlas sizes: 2048x4096 (246), 4096x4096 (217), 2048x2048 (182), 1024x2048 (105), 8192x8192 (96), 4096x8192 (93), smaller.
The other three cached build keys are the same size (21.77 GiB each).

**Compressed** (7z, LZMA2, `-mx=7`, solid, the toolkit's `SEVENZ_ARGS`; `-mmt=4` instead of `on` to spare the shared PC):

| Set | Raw | 7z | Ratio |
|---|---:|---:|---:|
| Whole texture tree | 20.82 GiB (22.36 GB) | 1.19 GB | 5.3% |
| Every 8th albedo atlas (136 files, the sample below) | 2.80 GB | 272.8 MB | 9.7% |
| All models | 1.02 GB | 4.1 MB | 0.4% |

The release splits these into content-addressed packs per tileset (`release.toml` `[packs]`), so a pack's 7z is close to
the sum of its files' share above.

## Candidates

Installed is exact (the built candidate trees). Download "x% of today" is the 136-atlas sample's 7z against today's sample;
"full" is the whole tree compressed.

| Configuration | Installed | Saving | Download | Visual risk | In-game |
|---|---:|---:|---:|---|---|
| Today (BC3, full size) | 21.77 GiB | - | 1.20 GB (full) | - | baseline |
| 1. Exact-duplicate dedup | 17.23 GiB | -4.54 GiB | see 1 | none (same bytes) | loads (with 3 and 2+3) |
| 3a. Floors to BC1 | 17.66 GiB | -4.11 GiB | -  | as 3 | not run alone |
| 3. All albedo to BC1 | 11.36 GiB | -10.41 GiB | 84% of today | edge blocks only | loads, matches (run with 1) |
| **1 + 3 (recommended)** | **9.09 GiB** | **-12.68 GiB** | **0.87 GB (full)** | edge blocks only | **loads, matches** |
| 2. Top mip dropped | 6.15 GiB | -15.62 GiB | 28% of today | visibly softer | loads, softer |
| 1 + 2 + 3 | 2.99 GiB | -18.78 GiB | 23% of today (2 + 3, before dedup) | softer | loads, softer |
| 2b. Lower mips (2-6) dropped | 20.47 GiB | -1.30 GiB | - | aliasing, shimmer | not run |

### 1. Exact-duplicate dedup

- 386 of the 1,087 albedo atlases are byte copies of another (205 groups, up to 7 copies: the `v2`/`v3` DS1 variants of
  a level and the same tileset in sibling maps), 4.54 GiB. Models are already near-unique (1,525 copies, 0.06 GiB).
- **Sharing a path works.** A model names its albedo by game path (`data/hd/env/texture/pd2r25d/wallsprite/t/<name>_alb.texture`
  in its material map's `FromFileName`). Every 2.5D map's models already share `flat_nrm` / `flat_orm` this way.
  `dedup.py` repoints the 5,748 models whose albedo is a copy to the first path of its group (sorted), through MXL
  `d2r_mesh` (`load_model` / `write_model`, which re-reads what it writes; an unchanged model round-trips byte-exact),
  and drops the copies. Every variant below that includes it loaded both levels with all art present.
- **Download:** smaller than its share of bytes. A solid 7z already finds a copy within its 64 MiB window. On the
  `act4-mesa` + `act1-monastry` atlases (94 files, 48 copies) dedup cut raw bytes by 52% and the 7z by 27%.
- **Near duplicates are not shareable.** 227 more pairs of same-size atlases differ by a mean under 3/255 at a 128 px
  mip, but their tile tables differ (`ruinedcisternv2` and `v3` floors: same 188 tile keys, other layout), so one
  cannot stand in for the other. Sharing at tile level would need a new atlas layout (shared per-tileset atlases). Upper
  bound from the 1x export atlases of the 132 maps: **68% of tile area repeats a tile already seen** (66% for floors).
  That is a pipeline redesign (and its 4x tiles are not byte-equal, since Real-ESRGAN sees each tile's atlas
  neighbours), not a setting: filed as a follow-up option, not measured further.

### 2. Dropping mips

- **Top mip:** a texture of half width and height with mips 1-6 (`convert.py drop1`), -75% of albedo bytes. At 1080p the
  game samples the top mip: in-game, wall stone and floor detail is visibly softer (screenshot mean difference
  2.4-2.7/255, three times BC1's, and 1.5-3.2% of pixels change by more than 16). Not recommended unless download size
  outweighs detail.
- **Lower mips:** mips 2-6 are 6.25% of the bytes (mips 3-6: 1.6%). Without them the GPU has no small levels when a
  surface is minified (shimmer). Not worth it.

### 3. Albedo to BC1

- **Alpha is used** in every atlas, floors included (cut-out diamond edges and empty atlas space: 56% to 99.9% of
  each floor's pixels are below 128). So "floors have no alpha" is false; but the alpha is **binary**: in the 25 atlases measured below only 0.34% of
  pixels (at most 0.71% in an atlas) are neither 0 nor 255, and the material is D2R's `AlphaThresholdMaterial`. BC1's
  1-bit alpha keeps it.
- **D2R takes format 58.** Every 7th of its 22,382 env textures (read through CascLib) includes 42 BC1 (format 58) albedo textures (`*_alb$rgb`, e.g.
  `wildtemple_straw01_alb$rgb.texture`). The game check below loaded
  701 format-58 atlases (BC1 + dedup).
- **Conversion without re-encoding** (`convert.py bc1`): a BC3 block is an alpha block plus a BC1 colour block. Opaque
  blocks keep their colour block bit-exact (endpoints swapped and indices flipped where BC1's 4-colour mode needs
  `c0 > c1`). Blocks with cut-out pixels use BC1's 3-colour mode: both endpoints exact, the 1/3 and 2/3 colours move to
  the midpoint, and cut pixels (alpha < 128) become transparent. Fully cut blocks become transparent black, as their
  BC3 colour already almost is (mean RGB 1-4).
- **Measured on mip 0 of 25 atlases** (every 10th floor, every 40th wall): cut/kept agreement 100%; 1.1% of kept pixels
  change (the edge blocks), mean error 0.04/255, worst 41/255 on single texels at the cut edge. Applies to walls too
  (12.60 GiB, the larger half).
- **Download:** BC1 drops alpha data that compresses well, so the 7z shrinks less than the raw bytes (84% of today).

## Game check (Slot3, 2026-12-03)

Slot3 (D2R 1.4.0 migration, D2RLoader 1.4.0-beta), Hell paladin TestPal, `cheat god 1`, `cheat nogethit 1`. Each
variant was a junction swap of Slot3's two `pd2r25d` folders to a candidate tree (hard links to the cache key for
unchanged files; nothing written to the cache); afterwards the junctions point at the cache key again.
`goto 174` (Horazon's Memory, `arcanemap`, walls and floor at the entry) and `goto 172` (Arreat Battlefield, `siege`,
outdoor cut-outs), one screenshot each at the arrival spot.

| Variant | Launch and both levels | Screenshot vs today (mean abs, px > 16) |
|---|---|---|
| Today | loads | - |
| 1 + 2 + 3 | loads, all art present | 174: 2.97, 3.8%; 172: 3.01, 2.5%: softer |
| 2 | loads | 174: 2.66, 3.2%; 172: 2.35, 1.5%: softer |
| 1 + 3 | loads, all art present | 174: 1.05, 1.5%; 172: 1.43, 1.9%: matches (torch flicker and arrival effects) |

`game_checks.py run loader-reports --slot 3`: PASS (16 plugins). No crash report for any of the 4 launches. Not checked:
frame time and VRAM (shared PC, see `phase4-bench.md`), and load time (the full-size BC1 level took longer to show than
today's, but today's files were in the disk cache and the candidates' were not: not a measurement).

## Determinism

`convert.py` is integer and byte arithmetic on the installed BC3 data: a rerun of `bc1` and `drop1` on 44 atlases gave
byte-equal files. `dedup.py` run twice gave byte-equal model trees. Both read only the cache. In the pipeline the
conversion would run after the BC3 write (or the writer would emit BC1), so its output stays a function of the same
inputs and the cache key need not change for unchanged maps.

## Recommendation and owner decisions

1. **Adopt BC1 for all 2.5D albedo atlases** (walls and floors), converted from the BC3 output as above (exact except cut-edge blocks).
   Needs: the stage check (`pd2_25d_stage.py` `atlas_textures`, which requires format 62) to accept format 58.
2. **Adopt exact-duplicate dedup**: one file per distinct atlas, models pointing at it. Release packs group by path: check that
   each kept atlas still lands in a pack every map using it gets.
3. **Keep the top mip.** Revisit only if download size outweighs detail.
4. **Optional, larger:** shared per-tileset atlases (68% repeat of 1x tile area). A redesign, its own issue.

Owner decision (2026-12-03): 1, 2 and 3 adopted. In the pipeline: `pd2_25d_stage.py` `to_bc1` converts each 4x atlas
after MXL writes it (stage 4x step; `atlas_textures` now requires format 58), and `pd2_25d_install.py` `dup_atlases`
drops the exact copies once all maps are laid and re-points their models (renamed wall models and laid floor models);
the stage audit fails the build if a model still names a dropped atlas. Release packs: `group_files` puts every file of
the tree in exactly one pack and the launcher installs every pack, so each kept atlas ships whatever pack it lands in.

Together 1 + 2: installed 21.77 to 9.09 GiB, download 1.20 to 0.87 GB.

## Scripts (scratch, not in Git)

`C:\pd2r-cache\scratch-2507\`: `inventory.py` (per-file format, mips, hash), `alpha.py` (alpha use per atlas),
`vanilla_fmt.py` (D2R's own env texture formats), `convert.py` (`bc1` / `drop1` / `bc1drop1`, with `selftest`),
`fidelity.py`, `dedup.py`, `neardup.py`, `tiledup.py`, `variants.py` (slot trees of hard links), `swap.ps1` (Slot3
junction swap), `composite.py` and `ingame_pair.py` (OLD|NEW crops), `z7.sh` / `zfull.sh` (7z).

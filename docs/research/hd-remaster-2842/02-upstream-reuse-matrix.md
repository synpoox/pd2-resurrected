# Upstream "Reimagined Maps" and what PD2R can reuse (#2842 research, 2026-12-05)

Read-only analysis. Nothing here was run against a game, a GPU or a paid API.

**Tags used below.** `V` = verified in a file I read (cited `file:line @ commit`). `A` = assumption or inference.
`ABSENT` = verified absence (searched, not found).

## 1. Sources

| Short name | What | Where |
|---|---|---|
| MXL HEAD | `Nugwa628/mxl2012-d2r` at `af17598` (tag `v0.1.31`, 2026-12-05) | clone: local research folder `upstream/mxl2012-d2r` |
| MXL pin | same repo at `71a8403` (tag `v0.1.30`, 2026-11-23) | `local `mxl2012-d2r-71a8403` checkout` (untouched) |
| PD2R | `origin/next` `9a4628fe` | this worktree |
| Toolkit pin | `synpoox/d2rAI-toolkit` at `b49e7cd3` (`toolkit.version:2`) | `local toolkit checkout` (`git show` only) |
| Upstream toolkit | `Nugwa628/d2rAI-toolkit` at `4029d2d` (all 17 branches) | clone: `...\pd2r-2842-research\upstream\nugwa-d2rAI-toolkit` |

Upstream repository shape (V):

- One branch (`main`), 30 tags, 110 commits. No LFS, no image of any map in Git (`git ls-files` has no map PNG).
- `71a8403..af17598` is **one squashed commit**: 329 files, +52,622 / -1,435. There is no per-feature history to
  read, and its message covers only the launcher ("docs(changelog): 0.1.31 ships Launcher 0.1.8, signed by Wyrd").
- Most of that commit is unrelated to maps: `tools/hdkit/fx/` (HD particle tools), the launcher rename, plugin
  harness commands, effects data.
- GitHub release `v0.1.31` carries one asset, `D2R-XL-2012-Launcher.exe`. The mod itself is on the author's download
  host. No public issue or PR mentions the repaints (issue search returned nothing; wiki and discussions are off).

## 2. The upstream workflow, end to end

The feature is small in code. It is an **import path for owner-made atlases**, plus four corrections applied at build
time. The step that makes the pictures is not in the repository.

### 2.1 Reference preparation (V)

`sprite_scene.py build --classic --export DIR` writes, per atlas, `<name>_atlas.png` (1x, palette colours, colour bled
into the padding) and `<name>_atlas.json` with `atlas_xy` and `sprite_rect` per tile:

- wall, prop, tree and roof groups: `tools/sprite_scene.py:694-739 @ af17598` (`write_groups`; table at 714-717);
- the map's floor atlas: `tools/sprite_scene.py:840-857 @ af17598` (`write_floor`);
- the atlas packer: `tools/sprite_scene.py:576-599 @ af17598` (`make_atlas`: power-of-two sides, `ws.PAD` gutters).

This is the "exchange format". It is the only reference the generator is known to receive.

### 2.2 Repaint authoring (ABSENT)

No script, prompt, model name or API client. See section 3.

### 2.3 Registration back onto tile geometry (V for the contract, ABSENT for the method)

The contract is positional. A repaint is one PNG per atlas, **in the exported layout, at a whole multiple of its size**:

- `tools/sprite_scene.py:602-608 @ af17598` (`albedo_file`: `<name>_atlas.png` in the `--albedo` folder);
- `tools/sprite_scene.py:626-633 @ af17598` (`read_albedo`: rejects anything that is not a whole multiple with equal
  x and y factors);
- `tools/sprite_scene.py:611-623 @ af17598` (`texture_pixels`: "its alpha is kept").

So the art's own alpha becomes the sprite's silhouette, and meshes and UVs still come from the classic DT1 rectangles.
Nothing in the repository measures or corrects misregistration. The READMEs say where that work lives:
"Source guides, raw paintings, registration measurements and captures are in `/d2work/mxl2012-runs/belial-repaint/`"
(`tools/data/reimagined/belial/README.md:5 @ af17598`; same wording for Tran Athulua in `desertpeak/README.md:5`).
Those folders are on the author's machine.

### 2.4 Atlas assembly and naming (V)

- `tools/reimagined_map.py:30 @ af17598` sets `sprite_scene.OWN_GROUP[stem] = stem` before the build. Every wall group
  of the map becomes map-private (`<group>-<stem>`), which is why the manifests list names such as
  `act2-arcane-sanctuary-a2-belial_atlas.png`. A repaint therefore never touches another map's atlas.
- Tiles drawn only because of later rule fixes go into `<group>-extra` so the painted atlases keep their layout:
  `tools/sprite_scene.py:96-100, 388-390 @ af17598`; rationale in `docs/maps-hd.md:739-744 @ af17598`.
- An `-extra` atlas with no art of its own is recoloured from classic to the repaint's tone, tile by tile, then
  Lanczos-upscaled: `tools/sprite_scene.py:741-780 @ af17598` (`tone_stats`, `extra_art`), called at 719-720.

### 2.5 Floor variants (V)

New since the pin. The floor atlas now has one slot per `(key, variant n)`, not one per key:

- `tools/sprite_scene.py:844-848, 868 @ af17598` (`selected = {(*v.key, v.n): v ...}`, atlas name
  `<stem>_floor_variants`, chunk quads keyed by `(*v.key, v.n)`);
- `tools/sprite_scene.py:811-837 @ af17598` (`floor_texture`: an older one-picture-per-key `<stem>_floor` repaint is
  remapped into the variant layout);
- test: `tools/tests/test_sprite_scene.py:578-618 @ af17598`.

At the pin the floor atlas was built from `{v.key: v.pixels ...}` (`tools/sprite_scene.py:712 @ 71a8403` onward), so
**every cell of a floor key drew the same picture, the last variant placed**. PD2R copied that body
(`tools/pd2_25d_stage.py:472, 501 @ 9a4628fe`), so PD2R has the same behaviour today. See gap G2.

### 2.6 Colour correction (V)

| Step | What it does | Where |
|---|---|---|
| Floor tone match | Per complete floor variant (160 x 79), shifts the art by the difference of interior means, classic minus box-reduced art, when any channel differs by more than 2. Detail and alpha kept. | `tools/maps_upscale.py:55-74 @ af17598` (`match_paving_tone`); map list `tools/sprite_scene.py:168-170` (`TONE_MATCH`, all 17 maps); call at 857-858 |
| Extra-tile tone transfer | Mean and spread per channel, ratio clamped to `walls_sprite.SPREAD_RANGE` | `tools/sprite_scene.py:750-780 @ af17598` |
| Per-map light gains | Key and player light gains re-measured in game against legacy frames, midtones fitted to 1.15 | `tools/sprite_scene.py:147-163 @ af17598` (`CLASSIC_LIGHT`) |
| Key-light specular | Default share 0, so black ground stays black | `tools/sprite_scene.py:141, 1030 @ af17598` |
| Duncraig lamps | Ad hoc per-map script: key colour and power, lamp power, radius, saturation | `tools/data/reimagined/epicwhiners/apply.py`, `profile.json`; special-cased by name at `tools/reimagined_map.py:33-41` |

Walls get **no** tone match, only the shadow lift below. The stated reason for the floor step: ESRGAN floors came out
"a mean 1-7 display values darker than classic", Duncraig's repaint "a mean 6 darker and cooler"
(`tools/sprite_scene.py:164-167 @ af17598`).

### 2.7 Shadow lift (V)

`tools/maps_upscale.py:77-102 @ af17598` (`lift_shadows`). Per sprite with at least 50 opaque DT1 pixels: lift =
classic 2nd-percentile luma minus the art's, clamped to 0..6 and to half the classic lower quartile; applied with a
quadratic toe that fades out at the lower quartile. Only for own wall groups of maps in `SHADOW_LIFT`, which holds
Duncraig alone (`tools/sprite_scene.py:171-173, 722-724 @ af17598`).

### 2.8 Void handling (V)

- `tools/maps_upscale.py:105-119 @ af17598` (`VOID_DARK = 12`, `void_floors`): a complete floor diamond whose every
  opaque DT1 pixel is under 12 in all channels is void fill.
- `tools/maps_upscale.py:122-135 @ af17598` (`clear_void_floors`): such a tile and its padding become plain black in
  the albedo, unless the art was repainted brighter (then it is art and stays).
- `tools/sprite_scene.py:268-271, 392-411 @ af17598` (`hidden`): a wall cell with prop1 byte 0 or bit 31 draws nothing.

### 2.9 Edge padding for mips (V)

`tools/maps_upscale.py:138-185 @ af17598` (`pad_floor_edges`): fills each complete diamond's free packing space from
the DT1 guide colours, out to `max(pad, 2 * largest mip texel)`, blends back to the art 3 to 5 classic px inside the
diamond, and re-opens DT1 cutouts that imported alpha covered.

### 2.10 Storage and provenance (V)

- Objects: `<store>/objects/sha256/<2 hex>/<sha256>`, written once, hash checked. `tools/maps_upscale.py:338-378 @
  af17598` (`store`, `fetch`); `tools/hdkit/store.py:42-84` (`put`, `offload`). **Both unchanged since the pin.**
- The store is a private folder: `MXL_ART_STORE`, documented as `/d2work/mxl2012-art`
  (`tools/maps_upscale.py:31-32, 321-326 @ af17598`).
- Git holds one manifest per map: `tools/data/reimagined/<stem>/atlases.json` with `files: [{path, sha256, size}]`.
  17 maps, 108 PNGs, 555 MB in total (computed from the manifests).
- Provenance recorded: `origin: {map, slots, scale: 4}` and nothing else. Duncraig's manifest has no `origin` at all.
  No tool, model, prompt, date or input hash.
- `assets.lock` (`asset_pack.py`) is a different mechanism, for Median XL's classic files; it did not change.

### 2.11 Compile to `.model` / `.texture` (V)

`tools/reimagined_map.py:13-41 @ af17598`: fetch the manifest into a temp folder, then
`sprite_scene.main(["build", stem, OUT, "--classic", "--base", BASE, "--albedo", TEMP])`. Output is a per-map overlay
"ahead of that release". Textures are BC3 with `SET_MIPS + log2(scale)` mips
(`tools/sprite_scene.py:636-639 @ af17598`). BC1 is "Not yet tried" (`docs/maps-hd.md:806 @ af17598`). There is no
texture size cap or atlas split.

### 2.12 Validation (V)

Nothing new was added for repaints. The tools that exist are from the 4x ESRGAN work and are **unchanged since the
pin**:

- `tools/maps_audit.py` (`measures` :94, `audit_map` :145): whole-map parity score from pixel-aligned classic and HD
  renders (missing, extra, edges F1, floor correlation, floor dE, void).
- `tools/maps_rounds.py` (`crop_metrics` :32, `render_set` :58): the same frame as classic, shipped HD and new builds
  at the 4K camera (scale 3.6), with `fidelity_de` and `sharpness`, shown on the map server's `/rounds` page.
- `tools/hdkit/view/mapview/` (`api.render_sheet` :113): classic and HD on the same pixels.
- `tools/hdkit/signoff/` is "In-game sign-off of a 3D unit" (`signoff/__init__.py:1`). It does not cover maps.

Approval is the owner's eye: "approved" in `tools/reimagined_map.py:1` and the READMEs, and in-game frames named in
`docs/maps-hd.md:731-754 @ af17598`. No approval record is stored in the repository.

### 2.13 Release packaging (V, with one gap)

`tools/reimagined_map.py` is called by nothing (`git grep reimagined` over `tools/build.py`, `release.sh`,
`package_release.py`, `docs/release.md`, CI: ABSENT). `docs/release.md:328-335 @ af17598` still describes the 12-map
raw ESRGAN build. How the 17 overlays were laid into 0.1.31 is not scripted in the repository (A: by hand, or by an
unpublished script).

## 3. How the pictures were generated: verified against assumed

### Verified

1. Player-facing wording: "new HD paintings made piece by piece over the classic art, with the same shapes and
   colours" (`CHANGELOG.md:28-29 @ af17598`).
2. "Raw generation history is retained under `/d2work/mxl2012-runs/hdmapgen2/`"
   (`tools/data/reimagined/epicwhiners/README.md:5 @ af17598`). The lane name is `hdmapgen2`.
3. "Source guides, raw paintings, registration measurements and captures" exist, off-repo (2.3).
4. `origin.slots` equals the map's painted sprite count: Belial 36 = 17 floor variants + 6 walls + 13 lower walls
   (`belial/atlases.json:5`, `belial/README.md:5`).
5. The art arrives per atlas at exactly 4x in the exported layout, with its own alpha (2.3).
6. Known defects the build corrects after the fact: floors darker and cooler, mortar and ironwork 2 to 4 values too
   dark, void painted black inside but with the DT1's (8, 4, 4) at the edges (2.6 to 2.8). "Some thin details (bare
   branches, ropes) still look close to classic" (`CHANGELOG.md:32 @ af17598`).
7. Timing: pin 2026-11-23, correction lanes dated 2026-12-01 and 2026-12-02, release 2026-12-04.
8. Coding agents are used: "Much of the code is written by AI coding agents" (`docs/code-signing-policy.md:43`);
   `tools/check_public.py:41` allows `noreply@anthropic.com` and `noreply@openai.com` commit addresses. This is about
   code, not pictures.
9. ABSENT, searched at `af17598`, with `git log --all -S/-G`, and in every branch of the upstream toolkit: `openai`,
   `gpt-image`, `dall-e`, `midjourney`, `stable diffusion`, `sdxl`, `comfyui`, `img2img`, `inpaint`, `controlnet`,
   `flux`, `gemini`, `imagen`, `prompt` (as a generation term), `hdmapgen` (beyond the one README line),
   `registration`. No hit that concerns map art.
10. The 108 PNG objects are not downloadable, so their metadata (tEXt chunks, C2PA) could not be inspected.

### Assumed

| Assumption | Basis | Confidence |
|---|---|---|
| An image-generation model made the pictures | "generation history", "raw paintings", lane `hdmapgen2`, 17 maps in about 11 days | high |
| Which vendor or model | none | unknown |
| Prompts, reference inputs, seeds, settings | none | unknown |
| Generation ran per sprite slot, not per whole atlas | "piece by piece", `slots: N`, the per-sprite and per-variant corrections | medium |
| Thin sprites fell back to classic or ESRGAN art | changelog item 6 above | low |
| Registration was measured per piece and fixed outside the build | "registration measurements" | medium |
| 0.1.31 was assembled by overlaying 17 `reimagined_map.py` stages | the tool's `--base` / `--out` contract | medium |

**Conclusion for #2842.** Upstream publishes the *receiving end* (layout contract, corrections, store, compile) and
none of the *producing end*. PD2R must design reference preparation for the model, the generation driver, registration
and its gate from scratch. Upstream's corrections are a useful list of what to expect to go wrong.

## 4. What changed between the pin and HEAD, per relevant tool

| File | Change | Needed for #2842? |
|---|---|---|
| `tools/reimagined_map.py`, `reimagined_duncraig.py` | new, 45 + 10 lines | no: a wrapper over `--albedo`; PD2R's stage already takes `--albedo` |
| `tools/data/reimagined/*` | new: 17 manifests, 3 READMEs, Duncraig `apply.py` + `profile.json` | layout only (section 8) |
| `tools/maps_upscale.py` | +133: `match_paving_tone`, `lift_shadows`, `VOID_DARK`, `void_floors`, `clear_void_floors`, `pad_floor_edges`. Everything else byte-identical | yes: the first five |
| `tools/sprite_scene.py` | +237 / -41: floor variants, `-extra` groups, corner left parts, `hidden`, doorways, `extra_art`, specular default 0, re-measured `CLASSIC_LIGHT`, `refresh_classic_light`, `read_albedo` | floor variants yes; the rest PD2R already has or does not need |
| `tools/walls_sprite.py` | corner left parts and hidden cells in the old gap-sprite path | no |
| `tools/hdkit/view/mapview/*` | hard-coded `/d2work/...` paths and the `mxl2012` preset folder moved behind a site adapter (`mapview/config.py`, `hdkit_site.mapview_settings`) | no: the toolkit's HDKit already has its own config (`hdkit/site.py @ b49e7cd3`) |
| `tools/hdkit/view/tone.py`, `shadow.py`, `assao.py`, `ibl.py` | viewer lighting work | no |
| `tools/maps_rounds.py`, `maps_audit.py`, `maps_calib.py`, `maps_overlay.py`, `hdkit/store.py`, `hdkit/signoff/*`, `monster_upscale.py`, `d2r_texture.py`, `model_lod_desc.py`, `ds1_remap.py`, `maps_hd.py`, `walls_hd.py`, `projtemp.py` | **unchanged** | already at the pin |

Dependencies of the five wanted functions: numpy, Pillow (inside `pad_floor_edges` only) and `is_diamond`, which the
pin already has (`tools/maps_upscale.py:78 @ 71a8403`). They are pure array functions with no I/O.

## 5. How PD2R uses MXL today (what a change must not break)

- `tools/pd2_25d_install.py:62-63 @ 9a4628fe`: `MXL_REV` pinned, fetched as a codeload zip, then copied with text
  renames (`RENAMES`, :191-193: `mxl/` to `pd2r25d/`, `mxl2012_classic_` to `pd2r25d_`).
- `tools/pd2_25d_stage.py:663-680`: imports MXL `sprite_scene` and **replaces** `write_floor`, `write_groups`,
  `MapHandle.walls`, `MapHandle.__init__`, `limits`, `build` and `Models.write_index` in memory.
- `tools/pd2_25d_upscale.py:425-443`: imports MXL `maps_upscale` and calls `upscale_atlas`.
- `tools/pd2_25d_automap.py:279, 293`: imports MXL `hdkit.view.mapview.world` and `classic`.
- Cache keys include MXL code: every `tools/**/*.py` of the MXL copy (`pd2_25d_install.py:277-281`, `map_env`), and
  `maps_upscale.py`, `monster_upscale.py`, `projtemp.py` for the Real-ESRGAN tile cache (`pd2_25d_upscale.py:56,
  396-403`).
- Built files that Git also holds must come out equal to Git's copy (`pd2_25d_install.py:775`, `check_against_git`).

PD2R already has, independently, several things upstream added after the pin:

| Upstream after the pin | PD2R equivalent | PD2R ref |
|---|---|---|
| Corner left parts (orientation 4 with every 3) | `drawn_walls` | `pd2_25d_stage.py:587-608` (#2838) |
| Hidden cells draw nothing | `drawn_only` | `pd2_25d_stage.py:126` |
| Doorway specials | `drawn_walls` (style < 8 rule from 1.13c) | `pd2_25d_stage.py:584-607` (#2569) |
| Key-light specular 0 | `no_key_specular` | `pd2_25d_stage.py:261` (#2342) |
| Floor edge padding for mips | `pad_floor_edges` (own algorithm) | `pd2_25d_stage.py:423-455` (#2840, #2841) |

And things upstream does not have: BC1 albedo (`to_bc1` :372, #2507), atlas band splitting at 8192
(`floor_bands` :411, `split_write_floor` :458, `split_write_groups` :518; #2438, #2482), per-cell atlas checks
(`pd2_25d_upscale.py:210-266`, `check_atlas`, `check_cell`), tile variants pooled across DT1 files
(`pooled_variants` :611, #2565), scene budget check (:637-661, #2844), content caches and step keys.

## 6. The toolkit pin already carries a generalised HDKit

`b49e7cd3:hdkit/` is a snapshot of `Nugwa628/d2rAI-toolkit @ 4029d2d` (`docs/hdkit.md` "Upstream synchronization";
upstream's `main` is still at `4029d2d`, so there is nothing newer to sync). Relevant parts:

| Module @ b49e7cd3 | Use for #2842 |
|---|---|
| `hdkit/store.py` (`put`, `offload`, plus a `Manifest` class upstream MXL lacks) | immutable sha256 object store |
| `hdkit/site.py` + `hdkit.example.toml` (`[paths] art_store`, `rounds`; `[mod] classic`, `data`, `preset_subdir`) | configuration without MXL's `/d2work` paths |
| `hdkit/view/mapview/` (`python -m hdkit.view map classic|hd|sheet|cell|serve`) | classic and HD on the same pixels; `/rounds` review page |
| `hdkit/view/metrics.py`, `tiling.py`, `sheets.py` | numbers, large renders, contact sheets |
| `hdkit/maps/overlay.py` | pack one map's HD files as an overlay |
| `hdkit/formats/d2r_texture.py`, `model_lod_desc.py` | texture and model index readers and writers |
| `hdkit/gpugate.py` | "no GPU job during a game check" gate |
| `hdkit/signoff/` | 3D units only; not for maps |

Not in the toolkit: `sprite_scene`, `maps_upscale`, `maps_rounds`, `maps_audit`. Those exist only in the MXL repo.

## 7. Reuse matrix

Classification: **AA** already available, **RU** reusable unchanged, **AD** requires adaptation, **NEW** requires new
implementation. Upstream refs are `@ af17598`; PD2R refs are `@ 9a4628fe`.

| # | Capability | Upstream source | At pin 71a8403 | PD2R equivalent | Class | Why | Adoption |
|---|---|---|---|---|---|---|---|
| 1 | Reference preparation (1x atlases + tile tables) | `sprite_scene.py:texture_pixels:611`, `write_groups:694`, `write_floor:840` (`--export`) | present (`:569`, `:644`, `:712`); floor atlas has one slot per key | `pd2_25d_stage.py build --export` (`:458`, `:518`) | AA | Same exchange format, already produced for the ESRGAN step | call as-is; add variant slots (row 5) |
| 2 | Prompt and generation driver | none (ABSENT) | none | none | NEW | Unpublished upstream | new PD2R tool; inputs per doc 05 |
| 3 | Registration of a generated picture onto tile geometry | contract only: `sprite_scene.py:read_albedo:626` (whole multiple, alpha kept). Method ABSENT | contract present (`:569-583`) | layout check in `pd2_25d_stage.py:atlas_textures:290`; cell checks in `pd2_25d_upscale.py:check_atlas:210`, `check_cell:236` | NEW (gate: AD) | No alignment code exists anywhere. PD2R's cell checks (alpha lost, alpha outside cells, edge halo, floor seam) fit as the acceptance gate, with thresholds re-tuned for repaints | new aligner; reuse `check_atlas` |
| 4 | Atlas reconstruction (per-slot pictures back into a 4x atlas) | pattern: `maps_upscale.py:upscale_atlas:295` (cut by table, process, paste at scale, `mu.bleed`), `diamond_alpha:200`, `is_diamond:211` | identical (`:162`, `:67`, `:78`) | calls `upscale_atlas` (`pd2_25d_upscale.py:439`) | AD | `upscale_atlas` is wired to `up_tiles` (ESRGAN). The helpers and the table format serve a generated-tile source directly | small assembler in PD2R calling the pin's helpers |
| 5 | Floor variants (one slot per key and variant) | `sprite_scene.py:write_floor:844-848, 868`; `floor_texture:811` | absent: last variant wins per key | absent: `pd2_25d_stage.py:472, 501` copies the pin's body | AD | About six changed lines, but in a function PD2R already replaces; `_floor` name checks at `:310-320` follow | port into `split_write_floor`; no pin bump |
| 6 | Colour correction | `maps_upscale.py:match_paving_tone:55`; `sprite_scene.py:extra_art:750`; `maps_upscale.py:backproject:279` | only `backproject` (`:146`) | `backproject` via `upscale_atlas` | RU (floors), NEW (walls) | Pure numpy, no I/O. Upstream has no wall tone match. PD2R's reference is "the current 4x", so pass that box-reduced as `source` | vendor the function; write the wall version |
| 7 | Shadow lift | `maps_upscale.py:lift_shadows:77`; call `sprite_scene.py:722-724` | absent | none | RU | Pure numpy; per sprite; bounded (0 to 6 levels) | vendor the function; call from `split_write_groups` and the unsplit path |
| 8 | Void handling | `maps_upscale.py:void_floors:108`, `clear_void_floors:122`; `sprite_scene.py:hidden:268` | absent | hidden cells: `drawn_only:126`; specular: `no_key_specular:261` | RU | PD2R covers hidden cells and specular. The albedo-level black for void diamonds is missing and a generator will paint into void | vendor the two functions |
| 9 | Floor edge padding for mips | `maps_upscale.py:pad_floor_edges:138` | absent | `pd2_25d_stage.py:pad_floor_edges:423` | AA | PD2R's is in game and tuned (#2841). Upstream's differs (DT1 guide colours, wider reach). Do not swap mid-project | keep PD2R's |
| 10 | Immutable storage and provenance | `maps_upscale.py:store:338`, `fetch:368`; `hdkit/store.py:put:42` | identical (`:205`, `:235`; `store.py` same) | `pd2_25d_upscale.py:store:315` is a keyed cache, not a record | AA (store), AD (provenance) | Toolkit `hdkit/store.py @ b49e7cd3` is the same store plus `Manifest`. Upstream's `origin` records almost nothing; #2842 requires inputs and settings | call toolkit `hdkit.store`; own manifest fields |
| 11 | Compile to `.model` / `.texture` | `reimagined_map.py:13-41` -> `sprite_scene build --classic --albedo` | `--albedo` present | `pd2_25d_stage.py build --albedo` (`:713`); `pd2_25d_install.py:build_map:549` | AA (stage), AD (install) | The stage takes any whole-multiple atlas folder. Install must choose "fetch repaint" in place of "upscale" per atlas | call as-is; one new branch in `build_map` |
| 12 | BC1 and mips | BC3 only: `sprite_scene.py:write_texture:636`; BC1 "Not yet tried" (`docs/maps-hd.md:806`) | same | `to_bc1:372`, `bc1_blocks:336`, `floor_mips:328` | AA | PD2R is ahead | call as-is |
| 13 | Atlas splitting | none | none | `floor_bands:411`, `split_write_floor:458`, `split_write_groups:518`, `oversized:401` | AA | PD2R only | call as-is |
| 14 | Caching | `fetch` skips a file whose hash already matches (`maps_upscale.py:376`) | same | `pd2_25d_upscale.py:cache_key:300`, `tile_cache:322`; `pd2_25d_install.py:cached_step:528`, `map_key:322`, `code_used:430`; `prune_25d_cache.py` | AA (build), AD (generation) | Build caches exist. Paid generation results need the same treatment, keyed by reference sha, prompt, model and settings, and never recomputed | reuse the `tile_cache` pattern |
| 15 | Audit and validation | `maps_audit.py:measures:94`, `audit_map:145` | identical | not run (`docs/research/pd2-original-maps-25d/phase0-dclone.md:187`); `pd2_25d_light.py verify`; `check_atlas` | AD | Default map list and output paths are MXL's; needs the map viewer's HD render (GPU, CASC) and MXL's `hdkit_site` | vendor into toolkit `hdkit.maps` against `hdkit.site`, or run from the pin with explicit maps and `--out` |
| 16 | Matched-camera comparison rendering | `maps_rounds.py:render_set:58`, `crop_metrics:32`; `hdkit/view/mapview/api.py:render_sheet:113` | identical | none in PD2R; toolkit `python -m hdkit.view map sheet|serve` | AA (sheet, rounds page), AD (`maps_rounds` CLI) | The toolkit renders classic and HD on the same pixels today. `maps_rounds.py` (214 lines) adds the 4K crops and two metrics; its imports match the toolkit's module names | call toolkit as-is; vendor `maps_rounds.py` into the toolkit |
| 17 | Sign-off | `hdkit/signoff/` is for 3D units (`__init__.py:1`). Map approval is unrecorded | same | game checks through `game_ctl`; owner's side-by-side rule | NEW | Nothing to reuse. Needs only an approval record per atlas sha in the manifest | manifest field, no tool |
| 18 | Release packaging | manifests in Git, private store, overlay per map; wiring ABSENT; `asset_pack.py` + `assets.lock` for classic files | same minus the manifests | release workflow runs `pd2_25d_install.py` and packs the images (`pd2_25d_install.py:9-12`) | AD | CI cannot regenerate paid, non-deterministic art. It must fetch stored objects by sha256 from a host the workflow can reach | `fetch` by manifest in install; hosting is an owner decision |

## 8. Cherry-pick or pin bump

**Recommendation: do not bump the pin for #2842. Vendor five functions and port one change.**

Minimal set, all from `tools/maps_upscale.py @ af17598`, lines 55-135:

1. `match_paving_tone` (55-74)
2. `lift_shadows` (77-102)
3. `VOID_DARK`, `void_floors` (105-119)
4. `clear_void_floors` (122-135)

Optional: `tone_stats` and `extra_art` (`tools/sprite_scene.py:741-780`), only if a repainted map later gains tiles
its atlases lack. Port, not copy: the floor-variant keying (`tools/sprite_scene.py:844-848, 868`) into PD2R's
`split_write_floor`. Tests to port with them: `tools/tests/test_sprite_scene.py:431-552` and `:578-618 @ af17598`.

Put the vendored functions in one new PD2R module with the MIT header (section 9). They must **not** be applied by
replacing the pinned `maps_upscale.py`: its hash is part of the Real-ESRGAN tile key (`pd2_25d_upscale.py:56`).

What a full bump to `af17598` would cost:

| Effect | Evidence |
|---|---|
| Every map's stage, 4x and light step rebuilds | `map_env` hashes every MXL `tools/**/*.py` (`pd2_25d_install.py:277-281`); 329 files changed |
| Every Real-ESRGAN tile is drawn again | `maps_upscale.py` is in `MXL_CODE` (`pd2_25d_upscale.py:56`) and changed |
| PD2R's 4x floor path stops matching | upstream's floor atlas is now `<stem>_floor_variants`; PD2R looks up `<stem>_floor` (`pd2_25d_stage.py:467, 473`) and tests `name.endswith("_floor")` (`:310-320`). The art would not be found, the build would fall to upstream's unsplit `write_floor`, and floors over 8192 would fail (#2438) |
| Wall atlases and model paths move | upstream now puts corner left parts into `<group>-extra`; PD2R adds them to the base group (#2838) |
| Committed scenes and `model_lod_desc.bin` no longer equal the build | `check_against_git` (`pd2_25d_install.py:775`); every 2.5D map regenerated and re-validated |
| Nothing gained that vendoring does not give | section 4 |

A bump may still be right later, for its own reasons (the `-extra` scheme, upstream's light gains). It should be its
own issue, outside the remaster, and outside any running build (owner rule: freeze the cache key during a build).

## 9. Licence and attribution

- MXL2012-D2R is MIT, "Copyright (c) 2026 mxl2012-d2r contributors" (`LICENSE @ af17598`). `NOTICE.md:5-7` says the
  licence covers `tools/` and `docs/`. It does **not** cover Median XL's content (`NOTICE.md:9-24`).
- Obligation for vendored code: keep the copyright line and the permission notice with the copy. In practice: a header
  in the new module naming the repository, the commit `af17598`, the source file and lines, "MIT, Copyright (c) 2026
  mxl2012-d2r contributors"; and one more sentence in PD2R's `NOTICE.md` entry (lines 20-22), which today says PD2R
  *runs* the tools and now would also *contain* a part of them.
- Code added to the toolkit's `hdkit/` follows `hdkit/LICENSE.upstream` ("Copyright (c) 2026 Nugwa628 and
  contributors") and gets a line in `hdkit/THIRD_PARTY.md`.
- The repaint **pictures** are not ours to use: they derive from Median XL's art, are not published, and are not under
  the MIT licence. Only code and the manifest shape are in scope.
- Real-ESRGAN's terms (already in PD2R's `NOTICE.md:23-24`) do not apply to generated art. The image API's output
  terms are doc 05's subject.

## 10. Should PD2R adopt `tools/data/reimagined/` verbatim?

**Adopt the manifest's `files` shape and the sha256 object layout. Do not adopt the rest.**

| Part | Verdict | Reason |
|---|---|---|
| `files: [{path, sha256, size}]` | adopt as is | `maps_upscale.fetch(out, manifest, root)` at the pin reads exactly this, and `hdkit.store` writes the same object layout |
| `objects/sha256/<2 hex>/<sha256>` | adopt as is | same as toolkit `hdkit/store.py` |
| `origin: {map, slots, scale}` | extend | #2842's done-criteria need inputs and settings. Minimum: reference atlas and table sha256, model id, request settings, prompt text or its sha256, generation date, post-process versions, approver |
| One folder per map stem | do not adopt | PD2R's DS1 variants share tile sets and PD2R keeps one file per distinct atlas (`dup_atlases`, `pd2_25d_install.py:679`; shared tile cache #2440). Key a repaint by the exported atlas's content (png + table sha256), so a tile set is painted and paid for once |
| `<group>-<stem>` file names from `OWN_GROUP` | do not adopt | upstream's way to keep maps apart; PD2R has its own (`own_group`, `retexture`, `pd2_25d_install.py:585-640`) |
| `apply.py` + `profile.json` | do not adopt | a one-map script special-cased by name (`reimagined_map.py:33`); PD2R's light step is `pd2_25d_light.py` |
| Per-map `README.md` pointing at private folders | do not adopt | the evidence it points to is not reproducible by anyone else, which is the gap #2842 wants closed |

## 11. Gaps that need new work

| # | Gap | Notes |
|---|---|---|
| G1 | Generation driver | reference picture per request, prompt set, model call, retries, cost log, result cache. Nothing upstream |
| G2 | Floor variants in PD2R | verified by reading both code paths, not seen in game: floor cells sharing a key draw one variant. Fix before the reference export, or the repaint paints one variant per key and the others are lost |
| G3 | Registration and its gate | align each generated piece to its `sprite_rect`; derive alpha from classic, not from the model, unless the gate passes; re-tune `check_atlas` thresholds |
| G4 | Wall tone match | upstream corrects floors only; walls rely on light gains tuned per map by hand, which does not scale to every PD2 map |
| G5 | Provenance schema | section 10 |
| G6 | Hosting for stored objects | the release workflow must fetch them; upstream uses a private folder |
| G7 | Map approval record | per atlas sha256 |
| G8 | Thin sprites | upstream ships them "close to classic"; decide a fallback rule (keep the 4x ESRGAN picture) up front |
| G9 | `maps_audit` / `maps_rounds` on PD2R data | never run here; needs the toolkit's map viewer configured (`hdkit.toml`) for PD2R's classic files and built data |

## 12. Not checked

- The shipped 0.1.31 textures were not downloaded or decoded (they are Median XL derived art, and BC3 keeps no
  metadata).
- No upstream tool was executed; all findings are from reading code, tests and docs.
- Whether upstream's `maps_audit` / `maps_rounds` run unmodified against the toolkit's `hdkit` was judged from
  imports only.
- G2 was not confirmed in game or by a build.

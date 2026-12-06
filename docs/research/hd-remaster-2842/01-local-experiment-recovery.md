# 01 - Local experiment recovery (Ancestral Trial and Ruined Cistern repaint pilots)

Read-only forensic recovery for #2842, done 2026-12-05. Nothing outside the recovery folder and this doc was changed.
No game launch, no GPU work, no paid API call, no GitHub write.

Every claim is marked **VERIFIED** (with the path or quote it rests on) or **ASSUMED**.

## Path shorthand

| Short | Path |
| --- | --- |
| `<S>` | `<codex-home>\visualizations\2026\12\05\01a244c2-874b-7d20-85a6-541b61ecf9d8` (session scratch root) |
| `<T>` | `<S>\mxl-repaint-research` (research tree) |
| `<G>` | `<codex-home>\generated_images\01a244c2-874b-7d20-85a6-541b61ecf9d8` (image tool outputs) |
| `<X>` | `<codex-home>\sessions\2026\12\04\rollout-2026-12-04T22-52-09-01a244c2-874b-7d20-85a6-541b61ecf9d8.jsonl` (transcript, 391 MB) |
| `<R>` | `the recovered archive (see README)` (copies made by this recovery) |

Times are UTC (`Z`) from the transcript; local time is UTC-7.

## 1. What exists and where

- **VERIFIED** One session did all the repaint work: Codex Desktop session `01a244c2-874b-7d20-85a6-541b61ecf9d8`
  (cli 0.171.0-alpha.13.2, model `gpt-6.2-sol`), 2026-12-05 05:52Z to 09:52Z (22:52 to 02:52 local), cwd the
  pd2-resurrected checkout on `next` @ `bdbbb7b6`. Source: session header and timestamps in `<X>`; 43 owner messages.
- **VERIFIED** No other repaint work was found. Searched: all Codex sessions (225 mention the image tool name only in
  tool listings; the ones that mention `mxl-repaint-research` are auto-approval reviewer sub-sessions of the same
  run), 139 archived `.jsonl.zst` Codex sessions (pattern scan through `7z e -so`), Claude Code transcripts, AO lane
  data, every worktree, the 3 git stashes (all #2796 combat work), the reflog, sibling repos, Downloads, Pictures,
  Desktop, Documents, Temp and `C:\pd2r-cache`. The only other `generated_images` session (`01a1fbf3`, 2026-11-20) is
  item art for #1584/#1585.
- **VERIFIED** Scratch root `<S>`: 47,356 files, 90.6 GiB. 88 GiB of that is model weights, Python deps, MXL release
  archives and #2840 seam-lane working folders. The repaint evidence itself is under 1 GiB.
- **VERIFIED** Curated archive `<S>\pd2-openai-remaster-pilots.zip`: 170,283,816 bytes, SHA-256
  `da43bde61eec5853eabddef445c8cc9edec1bbd1baa02fdaae1daed7975e90b7` (hashed during this recovery). It was built by
  `<S>\pd2-openai-remaster-bundle.py`.
- **VERIFIED** Pushed handoff: branch `origin/handoff/orchestrator-2026-12-05` @ `80b5f12a`, orphan, one file
  `HANDOFF.md`, committed 2026-12-05 02:51:44 -0700. **Its printed zip SHA-256 is wrong**: it reads
  `...baa02fdaa02fdaed7975e90b7`; the real tail is `...baa02fdaae1daed7975e90b7`. Size matches.
- **VERIFIED** 29 raw image-tool outputs in `<G>` (about 57 MB, mtimes 2026-12-04 23:23 to 2026-12-05 01:09 local).
  Each one is mapped to its named copy in the research tree in
  `<R>\codex-01a244c2\transcript-extracts\generated-image-map.tsv`.

### Research tree layout (`<T>`)

| Folder | Contents |
| --- | --- |
| `report.md`, `public-provenance.md`, `follow-up.md` | MXL2012-D2R v0.1.30 vs v0.1.31 study that started the session |
| `cistern-pilot\` | Ruined Cistern: guide, mask, layout, 3 OpenAI passes, Klein and Qwen passes, `README.md` pass history |
| `cistern-pilot\full-room\` | Klein repaint of the whole pilot room (16 sheets, 69 floor + 22 wall/prop variants) |
| `cistern-pilot\flux-local\`, `qwen-local\` | local model runners, settings, weights (23 GiB and 21 GiB; pointers only) |
| `ancestral-trial\` | Klein room pass (13 sheets), `README.md`, `export.py`, `scene_inventory.py` |
| `ancestral-trial\openai\` | OpenAI room pass: 3 guides, 3 raws, valid `prompts.json`, `preview-openai.py` |
| `ancestral-trial\openai-full\` | 9 floor-extension sheets, registration and comparison reports |
| `ancestral-trial\map-pilot\` | whole `frozenriver1` layout: 14 sheets, `pack.py`, `build-report.json`, overlay zip, `TESTING.md`, Slot 3 scripts and backup |
| `ancestral-trial\seam-fix\`, `seam-review\`, `gap-review\` | seam analysis and an untested repaint seam repair |
| `torajan-seam-check\` | stock seam probe on another map (not repaint art) |
| `evidence\` | MXL source snapshots (`af175983` = v0.1.31, `71a84031` = v0.1.30), release archives, HDKit viewer deps |

## 2. How the pilot repaints were generated

### 2.1 Tool and model

- **VERIFIED** Tool: the Codex Desktop built-in image tool, called from a script cell as
  `tools.image_gen__imagegen({prompt, referenced_image_paths:[<guide.png>], transparent_background:false})`.
  Source: 6 tool cells in `<X>`, extracted verbatim to
  `<R>\codex-01a244c2\transcript-extracts\openai-image-calls-verbatim.txt`.
- **VERIFIED** The backend model id is not exposed. `<T>\cistern-pilot\README.md`: "That tool does not report the
  exact backend model in this session." `<T>\ancestral-trial\README.md`: "The model identifier is unavailable in this
  interface."
- **VERIFIED** The owner first picked the API ("GPT Image Gen 2.5 for the first run") and the session prepared a
  guide, an API edit mask and a prompt for `gpt-image-2.5-sunburst` (`cistern-pilot\sunburst-prompt.md`,
  `sunburst-edit-mask.png`). The API was never called: `cistern-pilot\README.md`: "The current process has no
  `OPENAI_API_KEY`." Owner then: "Can we use the built in image tool for the first pass?" No API key appears anywhere
  in the transcript or tree.
- **ASSUMED** The built-in tool is a gpt-image family model. Nothing on disk confirms which one.
- **VERIFIED** No explicit size, quality or seed parameter was passed. All 29 outputs came back 1536x1024, matching
  the guide.
- **VERIFIED** Local comparison models (Cistern, then one Ancestral room pass): FLUX.2 Klein 4B distilled BF16 through
  ComfyUI nodes on an RTX 5070 Ti (seed 410612, 4 Euler steps, weights hash-checked against Comfy-Org revision
  `5b3abca5`), and Qwen-Image-Edit-2511 Q4_K_M GGUF (20 Euler/simple steps, CFG 3.4, denoise 0.86, 3 min 27 s).
  Source: `cistern-pilot\README.md`, `flux-local\generation.json`, `qwen-local\generation.json`.

### 2.2 Granularity and reference-image prep

- **VERIFIED** Unit of work is a **registered guide sheet**: 1536x1024, 3 columns by 2 rows of 512 px slots, up to 6
  atlas regions per sheet, each region Lanczos-fitted into 448 px, on flat grey (104,104,104). Floor pieces are
  clipped to their diamond. Every sheet has a `-mask.png` silhouette twin. Source: `cistern-pilot\export-guide.py`,
  `assemble-guide.py`, `ancestral-trial\map-pilot\export.py`.
- **VERIFIED** A layout JSON maps each slot back to its texture and atlas rectangle (`box`), its rectangle in the
  guide (`guide_box`) and, for walls, the `model` name: `cistern-pilot\sunburst-layout.json`,
  `ancestral-trial\openai\art-layout.json`, `ancestral-trial\map-pilot\art-layout.json`.
- **VERIFIED** Regions come from a scene inventory of the 2.5D preset (`ancestral-trial\scene_inventory.py`,
  `map-pilot\map-inventory.json`): 150 regions in `frozenriver1` (149 painted, 1 flat fill kept), 153 in
  `frozenriver2`, 149 in `frozenriver3`.
- **VERIFIED** The source pixels are the installed PD2R 4x atlases
  (`data/hd/env/texture/pd2r25d/wallsprite/m/<map>_floor_alb.texture` and `.../wallsprite/t/..._alb.texture`), decoded
  with the MXL v0.1.31 `d2r_texture` module.
- **VERIFIED** Generated art has **less** native resolution than the atlas region it replaces. In
  `map-pilot\build-report.json` a 640x320 floor region maps to a generated rectangle about 447x222: generated/atlas
  width ratio is 0.69 to 0.70 for all 80 floor regions and 0.58 to 1.43 (median 0.66) for the 69 wall regions. The
  repaint adds authored structure, not pixels.

### 2.3 Prompts (verbatim)

All six cells are in `<R>\codex-01a244c2\transcript-extracts\openai-image-calls-verbatim.txt`. The three that
produced the approved Ancestral Trial art are quoted in full here.

**Call 4, 07:42:57Z, Ancestral room, 3 sheets** (same text as `ancestral-trial\openai\prompts.json`). Shared prefix:

> Edit the supplied registered texture guide for a playable isometric ice cavern. Strong HD repaint: make clearly visible authored, high-resolution material detail, replacing blurry noise with legible surface structure. Match the original palette and average brightness per piece, especially the dark blue-grey teal ice, charcoal rock, and muted frost. Maintain the exact pixel positions, sizes, orientation, sprite boundaries, object counts and internal material boundaries, using the reference as a locked footprint. Preserve neutral mid-grey background. Existing shading direction and contrast only, no glow, lighting effects, brightening, or saturation increase. No new objects, words, border or scenery. Return in the same 3:2 canvas and grid as the input.

`floor` suffix:

> There are exactly six separated diamond-shaped floor textures, with precisely the same four corners in each position. Redraw the dark frozen ground into readable fine fractured slate and overlapping clear ice plates with tiny matte frost seams, preserving its original darkness and teal-grey hue. On the pale ground variants, visibly resolve chipped low-relief shale and small crystalline frost without brightening. On the paving and two paving edges, preserve the original decorative carved circular stone pattern and exact edge position and orientation, but repaint the aged stone as clearly defined shallow carved grooves, compact stone grain, and frost trapped in the original crevices. Preserve seamless attachment around the outside of each diamond. No luminous cracks, blue panels, metal, or snow cover.

`masonry-01` suffix:

> Exactly six separate wall and prop sprites. Top left is the original upright dark wood post with slender tangled frosted roots. Keep every root position and its dark wood, paint unmistakable bark flaking and subtle rime. Top middle and lower right are ice spire groups, repaint with visibly articulated layers of translucent ice, fine internal fissures and cool matte frost, preserving all existing spire contours. Top right and bottom left are ice banks; redraw blurred surfaces as distinct angular icy facets at the same scale. Lower middle is a dark rocky overhang; clarify fissures and cold rock strata and preserve the black openings. Keep surface treatment strong without brightening or changing the hue.

`masonry-02` suffix:

> The three sprites are all on the top row. Leave the entire lower half empty neutral grey. Left sprite is a small existing frozen game prop, keep its silhouette and silhouette details and repaint its wood, cloth and surrounding ice without adding anything. Center and right are two dark rocky ice ledges. Clarify fractured ice surfaces, laminar rock fissures and rime edges, keeping the original overhang, dark shadow openings and grey-green ice colors exactly. Preserve darkness and the scale of every ledge; visibly improve surface structure.

**Call 5, 07:50:11Z, 9 floor-extension sheets.** Base:

> Edit this registered 3×2 isometric ice-cavern floor atlas sheet as a strong HD repaint. Exactly six separate diamond floor tiles on neutral mid-grey. Treat the supplied tile locations and four corners as locked, retain canvas size and same empty grey gutters. Retain the dark desaturated blue-grey/teal ice, silver-grey carving, weathered wood and original stain colors, with very similar average brightness and existing shading. Visibly replace blurry texture with legible small-scale fractures, shallow translucent ice lenses, matte frost, and distinct chipped stone where they already belong. Keep the proportions and depth readable at game scale. Preserve every segment of inset ornamental paving, every rim, object, shadow shape, and material transition in the same position. Where areas are flat, very dark, or empty inside a diamond, keep them equally flat and dark. Existing material boundaries and seamless edges are critical. No new motifs, seams at tile edges, new objects, brightening, glow, saturation boost, lettering, or extra lighting. Exact canvas composition and isometric projection.

One sentence was appended per sheet (01 to 09, in order):

> Keep the rock mound on the first tile and the raised ornamental steps in their original spots.
> Retain every ring and raised carved rail on the paving. Keep brighter original frost patches distinct from dark floor.
> Retain the original rock bank footprints and the angular carved steps. Improve weathering rather than replacing the architectural forms.
> Maintain the existing dark waterline or empty corner portions and the positions of irregular ice banks.
> Preserve the dark empty parts around cliffs and the original circular or crater-like depressions. Keep local foamy ice highlights at the same scale.
> Keep the rusty/brown stains where present and retain the raised little mounds. Use compact frost grain and restrained fracture size.
> Preserve weathered plank grain and orientation as wood, and stone and rime in their original parts of the tiles.
> Keep stepped silver carvings and the small ice or rock mound in place. Preserve the dark area surrounding the isolated mound.
> Preserve etched and web-like patterns where already visible, and frozen debris colors only where they already exist.

**Call 6, 08:02:14Z, whole `frozenriver1` layout, 4 `map-floor` + 10 `map-wall` sheets.** Shared prefix:

> UV-registered isometric video game texture sheet, strong HD repaint. Keep the exact original sprite slots, sizes, shapes, silhouettes, camera angle and dark blue-grey/teal palette at the same brightness. Keep the original material boundaries and important geometry in the same places. Visibly replace blurry surface noise with authored fine relief, fracture lines, layers and small frost seams. Preserve plain medium-grey sheet background and all empty slots. No light effects, color shift, glow, extra objects or text. Same 1536×1024 canvas and 3-column by 2-row grid.

Floor suffix (same for all 4):

> Keep every diamond's four corners fixed. Keep wood plank grain, paving borders, ice banks, rare existing stains and root patterns precisely in their own places. Keep flat dark voids flat and preserve tile joins. Visible remastered shale and fine translucent ice cracks inside the existing areas only.

Wall suffix (same for all 10):

> Retouch each separate ice bank, sheer cliff face, stalagmite, weathered prop or rock overhang in its own slot. Keep the exact silhouette, the horizontal rock top and vertical wall faces, and the holes and shadows as in the reference. Resolve overlapping thin ice facets and dark rock strata, preserving existing frost colors. Preserve existing wood posts or frozen props whenever present with their original materials. Clearer ice fracture detail and chipped rock faces at the original contrast.

**Calls 1 to 3, Ruined Cistern** (06:22Z, 06:26Z, 06:34Z; reference `cistern-pilot\sunburst-guide.png`, call 3 also
`builtin-paint.png`). Full text is in the verbatim file. The parts that explain the results:

- Call 1 told the model to recolour: "top left change the brown recorded paving to blue-grey worn basalt ... Top
  middle make the original sand a slightly lighter pale warm sand". The rejected blue floor was requested by the
  prompt; it was not model drift.
- Call 2 opened "Conservative restoration of THIS ORIGINAL registered six-piece texture sheet" and banned change:
  "NO art direction or color grading change. NO blue, teal, slate, metallic surfaces, gloss, new grid, grates, or new
  pavement."
- Call 3 used two references: "Reference 2 is an example of more readable material detail. Copy its natural
  muted-olive leaf repaint and clear limestone surface treatment as style cues; do not copy its floor recolors."

**VERIFIED defect**: `ancestral-trial\openai-full\prompts.json` and `ancestral-trial\map-pilot\prompts.json` contain
only the text `undefined`. The prompts for calls 5 and 6 survive only in the transcript (now in the verbatim file).

### 2.4 Registration (cutting the sheet back to atlas regions)

Source for all of this: `ancestral-trial\openai\preview-openai.py`, `openai-full\preview-openai.py`,
`map-pilot\pack.py`. **VERIFIED** by reading the scripts.

1. Find the painted piece in each 512 px slot: pixels that differ from the neutral grey by more than 13, binary
   closing, connected components.
2. Fit the generated bounding box onto the original alpha bounding box. The script asserts the scale ratio stays in
   0.68 to 1.42, so a moved or resized piece fails loudly.
3. Fill outside the generated mask with nearest generated pixels, then apply the **original** alpha. The generated
   image never changes a silhouette.

### 2.5 Colour and brightness correction

**VERIFIED** (same scripts):

- Luma: match mean and standard deviation to the source piece (std ratio clipped to 0.72 to 1.24), then restore 53% of
  the source's large-scale shading (Gaussian sigma 22) and remove the mean lift.
- Chroma: source chroma plus 0.24 of the generated chroma difference, the difference clipped to +/-15.
- Edge: feather back to the original rim. Floors `clip((dist-2)/10, 0, 1)` with amount 0.96; sprites
  `alpha * clip((dist-0.4)/6, 0, 1)` with amount 0.94.
- Flat dark void areas in floor sheets are protected and keep source pixels.
- Result (`map-pilot\build-report.json`, 149 regions): mean luma shift per region between -0.22 and +0.23 on a 0 to
  255 scale.

### 2.6 Packing to game format

**VERIFIED** (`map-pilot\pack.py`, `build-report.json`):

- Blend the registered art into each decoded mip of the stock BC1 atlas, re-encode DXT1, and accept only the 4x4
  blocks that changed and whose decoded alpha is identical. Untouched blocks are copied byte for byte.
- Asserts: 7 mips, same sizes, format 58 (BC1), base atlas SHA-256 as recorded.
- Output for `frozenriver1`, both 4096x8192:

| Atlas | Base SHA-256 | Pilot SHA-256 | Changed blocks at mip 0 |
| --- | --- | --- | --- |
| `wallsprite/m/frozenriver1_floor_alb.texture` | `f240d9e7...e1d0989d` | `6de61f47...22094f21` | 479,171 |
| `wallsprite/t/expansion-icecave-interior-a5-frozenriver1_alb.texture` | `58fe0427...4b56fb4f` | `1508ccc1...7ee77188` | 679,083 |

- Deliverable: `map-pilot\ancestral-trial-frozenriver1-overlay.zip` (albedo only; normal and ORM maps untouched).

### 2.7 Offline preview

- **VERIFIED** Every pass was reviewed in the MXL v0.1.31 HDKit viewer (`hdkit.view map`, run with `--no-gate` through
  each folder's `render.ps1`), same camera, VIS and preset lights on both sides. Validation files
  (`comparison-validation.json`) record matching placement counts (313 for the Cistern room) and a pixel-identical
  sample of the adjoining untouched passage (283,125 pixels in `seam-fix\verification.json`).
- **VERIFIED** All research scripts hard-code the 2.5D cache key `f6ad8f9dd57731a2f3737b2d`.

### 2.8 In-game install and check

- **VERIFIED** (`map-pilot\TESTING.md`) Only `frozenriver1` went in game. `slot3-overlay.py` checked the base atlas
  hashes, backed the two files up, and replaced them atomically in Slot 3. Automated check: "Passed on Slot 3 with
  Loader 1.4.0-beta, Hell, and an existing level 99 test character. The normal Ancestral Trial item opened a red
  portal to level 178." Evidence: `map-pilot\frozenriver1-in-game.png`, `comparison.png`.
- **VERIFIED** The run then restored both base hashes, re-staged the overlay for the owner under the manual lock
  `owner-ancestral-repaint-pilot`, and left `owner-slot3.ps1 restore` as the way back.
- **VERIFIED** Ruined Cistern never went in game: `cistern-pilot\README.md`: "This is an offline material preview with
  no in-game validation."
- **VERIFIED** A temporary Slot 5 overlay showed black floors. Cause was the test overlay itself, missing
  `flat_nrm.texture` and `flat_orm.texture` (`HANDOFF.md` step 3). Slot 5 was restored.

## 3. What worked, what failed, what the owner said

### Owner verdicts (quotes from `<X>`, in order)

| Pass | Owner said | Outcome |
| --- | --- | --- |
| Cistern, OpenAI pass 1 | "It replaced grey sand with a blue grates." Later: "The first pass looked ok, it was mostly the blue tiles that was bad. The tree in the first pass was actually an improvement" | floor rejected, palm liked |
| Cistern, OpenAI passes 2 and 3 | objects "being brightened a tad too much"; "Keeping the original floor colors is not necessary, it should remain close" | led to the luma cap in registration |
| Cistern, Klein | "Not bad"; then "The Flux pass was definitely the best, however, a little too much detail gets lost on the bricks/pillar" | best Cistern result |
| Cistern, 50/50 Klein blend | "I meant a fresh Klein run" | rejected as an approach |
| Cistern, Klein edge-tuned | "Looks fine now. Can you do the entire room" | **approved**, full room done with Klein |
| Ancestral room, Klein | "No difference. Try a strong pass of OpenAI Image Gen, keeping colors/brightness similar to current 4x" | rejected (too weak) |
| Ancestral room, OpenAI strong | "Much better. Do the entire room" | **approved** |
| Ancestral full room, OpenAI | "Proceed with a one-map variant pilot and in-game preview of Ancestral Trial" | **approved to go in game** |
| `frozenriver1` in game | "There's noticeable seams between the tiles in the openAI generation. It's most noticeable in the water, not so much in the ice, but I also saw these seams in Cistern" | open problem |

### Worked

- **VERIFIED** Registered 3x2 guide sheets plus original-alpha cut-back: all 149 regions of `frozenriver1` registered
  with no silhouette change (`pack.py` alpha assert passed at every mip).
- **VERIFIED** Brightness and palette lock in post-processing: region mean luma within +/-0.23 levels.
- **VERIFIED** "Strong HD repaint" wording with the palette named in the prompt gave the result the owner approved.
- **VERIFIED** Running sheets concurrently from one script cell (3, 9, then 14) with no failed generation.
- **VERIFIED** Block-selective BC1 packing loaded in game on Loader 1.4.0-beta.

### Failed, and why

- **VERIFIED** Cistern pass 1 recoloured the floor because the prompt asked for it (section 2.3). It also raised
  object mean luma by 36 to 54 levels (`cistern-pilot\README.md`).
- **VERIFIED** Weak local edits on dark ice: the Klein Ancestral pass was "No difference" to the owner.
- **VERIFIED** Tile seams. `seam-review\README.md`: "The OpenAI pass edits each diamond independently and fades to the
  original pixels near its boundary. That retains the source rim but does not make the generated surface continue
  across adjacent diamonds." Also `ancestral-trial\README.md`: "The larger fracture patterns make the repeated floor
  tiles easier to see in the room view."
- **VERIFIED** Part of the seam complaint was a stock bug, not the repaint: the flat-water crop holds "the same 34,500
  RGB pixels in stock 4× and the OpenAI repaint, including the dark grid" (`seam-review\README.md`). That became
  #2840 and was fixed by #2843 and #2845.
- **VERIFIED** `prompts.json` written as `undefined` twice (section 2.3).
- **VERIFIED** Wrong SHA-256 in the pushed `HANDOFF.md` (section 1).

### Not finished

- **VERIFIED** `seam-fix\stitch-floor.py` blends each floor rim toward one periodic, tileable detail field so opposite
  edges match. Offline numbers in `seam-fix\verification.json` (water std 1.43/1.72/1.75 down to 0.56/0.72/0.71;
  near-black ice pixels 43 down to 1). `seam-fix\README.md`: "These are offline checks with no game-slot operations
  for this repair." `frozenriver1-seam-repaired-overlay.zip` has never been seen in game.
- **VERIFIED** `frozenriver2` and `frozenriver3` are inventoried only. No OpenAI repaint of the Cistern beyond the six
  sample pieces; the Cistern full room is Klein.
- **VERIFIED** No owner verdict on the Slot 3 hand test is recorded apart from the seam complaint.

## 4. Compatibility with the corrected converter

The pilots were built before these merged (all into `migration/loader-1.4.0`, all ancestors of the current head):
#2843 (09:42Z, `a5d9ecdf`, pad floor edges for the two maps), #2846 (12:24Z, `b12d13de`, scene cap), #2847 (12:31Z,
`cd1255d9`, orientation-4 companion faces for orientation-3 north corners), #2845 (14:03Z, `1c673213`, pad every
floor atlas; floor atlases keep mips 0 to 3). Checks below were run read-only against the current installed cache.

| Recovered item | Status now | Evidence |
| --- | --- | --- |
| Pilot overlay atlases and both overlay zips | **Stale. Do not install.** | **VERIFIED** Slot 3 `pd2r25d` now points at cache key `229ef103e26b8aa7c00a3249`; its floor atlas hashes `eccb657b...` (22,282,308 bytes) and wall atlas `2cf18684...`, neither base nor pilot. The pilot is no longer installed anywhere. |
| `pack.py` as written | **Fails** on current stock | **VERIFIED** It asserts 7 mips, identical alpha and the old base hash. Current floor atlas has 4 mips and grown alpha. |
| Hard-coded cache key `f6ad8f9dd57731a2f3737b2d` | **Gone** | **VERIFIED** Keys present: `06bf5a0a...`, `229ef103...`, `52ecaea0...`, `68867b0c...`, `c5e90be8...`. The old base atlases survive only in `map-pilot\slot3-backup\data` (copied to `<R>`). |
| Floor art (80 registered regions, 13 raw floor sheets) | **Reusable after re-registration** | **VERIFIED** Atlas still 4096x8192; 81 of 81 old floor boxes still hold matching RGB at the same place; alpha coverage grew in all 81 (the new padding), 0 are pixel-identical. New work: paint or extend into the padding ring, pack 4 mips. |
| Wall and prop art (69 regions, 12 raw wall sheets) | **Reusable only by re-mapping** | **VERIFIED** Wall atlas still 7 mips but repacked: only 16 of 69 old boxes match, 12 of those with grown alpha. The `model` names in `art-layout.json` are the key to map old art to new boxes. |
| Companion faces (#2847) | **New, unpainted** | **VERIFIED** Current `frozenriver1` preset has 105 `wall_4_*` entities using 10 distinct models that did not exist in the pilot inventory. `ruinedcistern` preset is unchanged since `66f9e13a` (2 `wall_4` entities). |
| Scene cap (#2846) | No effect on these two maps | **VERIFIED** 0 entities dropped for either map. |
| Cistern floor art | Same padding risk as above | **ASSUMED** from #2843/#2845 touching `ruinedcistern_floor_alb`; boxes not re-checked. |
| Cistern wall atlas | Probably unchanged | **ASSUMED** from the unchanged preset; not hashed. |
| Seam-fix "tileable field" | Partly superseded | **VERIFIED** its stock-seam half is what #2843/#2845 shipped. **ASSUMED** its repaint-continuity half is still needed; untested against padded atlases. |
| Guides, masks, layouts, prompts, registration maths, HDKit render scripts | **Reusable as method** | Inputs must be re-exported from the current cache; nothing in them depends on the old packing. |

## 5. Economics (measured)

- **VERIFIED** 29 image generations in total: 3 Cistern, then 3 + 9 + 14 Ancestral. No failed or retried generation
  inside any cell (every job logged `saved`). The Cistern needed 3 prompt iterations and still lost to Klein.
- **VERIFIED** Single calls took 34.3 s, 26.0 s and 31.4 s wall time.
- **VERIFIED** Concurrent batches, start to last save: 3 sheets 3.5 min, 9 sheets 5.7 min, 14 sheets 8.8 min. Total
  generation wall time about 19.6 min for 29 sheets.
- **VERIFIED** Concurrency did not multiply throughput. Output file times in `<G>` are 20 to 37 s apart inside every
  batch (for example 14 files from 01:02:46 to 01:09:41 local), so the tool delivers about 2 sheets per minute
  whatever the fan-out.
- **VERIFIED** No per-image price. The tool ran on the ChatGPT plan (`prolite`, `credits.balance 0` in the session
  rate-limit records). The weekly Codex limit went from 33% to 40% across the whole 4 h session; it read 36% at 08:01Z
  just before the 14-sheet batch and 37% at 08:31Z.
- **VERIFIED** Thread tokens at session end: about 225.7M input (224.4M cached), 302K output.
- **VERIFIED** The session's own estimate (`ancestral-trial\README.md`): 452 regions across the three Frozen River
  layouts is "about 76 six-piece sheets"; "roughly 45–90 minutes of generation and 3–6 hours end to end including
  registration, seam review and touch-ups. Production packaging and in-game verification are outside that estimate."
- **ASSUMED** At the measured 2 sheets per minute, 76 sheets is about 40 min of generation, which agrees with that
  estimate. Plan-limit cost for a whole-mod run is unknown; only one map layout was ever measured.
- **VERIFIED** Local models: about 7 Klein passes on the Cistern before approval; Qwen denoise 3 min 27 s per sheet.
  Klein per-sheet time was not logged.

## 6. Reproducible recipe (as actually run)

1. Inventory the map's regions from its `pd2r25d` preset (`scene_inventory.py`).
2. Export guide sheets, masks and layout JSON from the current stock atlases (`map-pilot\export.py`).
3. One image-tool call per sheet with the guide as the only reference and the section 2.3 prompts.
4. Register and colour-lock each slot (`preview-openai.py`); read the luma report.
5. Render stock and repaint in HDKit with the same camera (`render.ps1`, `compare.py`); check placement counts and the
   untouched-area sample.
6. Pack into BC1 keeping alpha and untouched blocks (`pack.py`); record hashes.
7. Install only those atlases in a locked slot with a hash-checked backup (`slot3-overlay.py`), check, restore.

Before reuse: replace the hard-coded cache key and base hashes, pack 4 floor mips, handle the padding ring, re-map
walls by model name, and write the prompts file correctly.

## 7. Gaps

- The exact OpenAI model behind the built-in tool.
- Any owner verdict on the staged Slot 3 pilot other than the seam complaint.
- An in-game result for the seam-repaired overlay.
- Cistern atlas box and hash comparison against the current cache.
- Klein per-sheet timings; any cost figure in money.
- The 139 archived `.jsonl.zst` sessions (2026-11-28 and older) were pattern-scanned, not read.

## 8. Recovered copies

- `<R>\MANIFEST.tsv`: 867 rows (original path, copied path, SHA-256, size, mtime, what it is).
- 831 files copied, 928.6 MiB: `<R>\codex-01a244c2\mxl-repaint-research\`, `...\scratch-root\`,
  `...\pd2-openai-remaster-pilots.zip`, `...\generated_images\`, `...\transcript-extracts\` (timeline, verbatim image
  calls, image map, 3 owner seam screenshots), `<R>\git-handoff\HANDOFF.md`, `<R>\github\` (issue and PR JSON).
- 36 pointer-only rows, 88.0 GiB left in place: model weights and deps (`flux-local`, `qwen-local`), MXL release
  archives and source snapshots, duplicate Slot 3 backups, test saves, the #2840 lane folders (`l2840-hdkit`,
  `l2840-slot5-textures`, 21 GiB each) and the 391 MB transcript.
- The originals under `<codex-home>\` were not touched. They are Codex-managed scratch and may be cleaned by
  Codex at any time; the copies in `<R>` are the durable set.

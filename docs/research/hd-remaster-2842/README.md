# #2842 master execution plan: HD remaster of every native PD2 map

Research and planning (2026-12-05/06). Nothing was built, generated, installed or committed. Owner decisions are in
section 7; the epic's child issues were filed on 2026-12-06 (section 8).
Baseline: `next` at `07032f5e` (reconciled, section 10). Toolkit pin `b49e7cd3`. MXL pin `71a8403`; upstream head `af17598`.

Evidence (read these for refs; this file only concludes):

| Doc | Holds |
|---|---|
| [01-local-experiment-recovery.md](01-local-experiment-recovery.md) | the pilot session, verbatim prompts, registration maths, owner verdicts, staleness |
| [02-upstream-reuse-matrix.md](02-upstream-reuse-matrix.md) | MXL "Reimagined Maps" end to end, reuse matrix with file:line refs |
| [03-pipeline-and-restructure.md](03-pipeline-and-restructure.md) | 2.5D pipeline, cache keys, #2862 state, geometry-fix invariants, integration point |
| [04-map-artwork-inventory.md](04-map-artwork-inventory.md) | measured levels, layouts, tiles, families, exceptional classes |
| [05-openai-image-api.md](05-openai-image-api.md) | models, capabilities, pricing, batch, API requirements |

Local artifacts outside any worktree: the local research folder (`recovered\` 832 files, 929 MiB
with `MANIFEST.tsv`; `inventory\` script and TSVs; `upstream\` clones at `af17598` and toolkit `4029d2d`; `docs\` a copy of this folder).

Recovered pilot archive (kept outside git in the art store `C:\pd2r-cache\art`): `pd2r-2842-recovered-pilot.tar`, 974796800 bytes, sha256 `645c79ba932e7b4649d9653ef979d15ca6a73e2e99e34b05e6c5327da35b9b87` (the `recovered\` folder, 832 files incl. `MANIFEST.tsv`).

## 1. Executive summary

- **The work is 13,058 unique tile pictures, not 132 maps.** 62 levels and 132 layouts (matches the expected 132) draw
  13,625 tiles from 332 DT1 files; 13,058 are distinct, 4,154 are shared by two or more levels. 8,304 are stock
  Blizzard art (the 2.5D build never uses D2R's own HD art), 4,754 are PD2 art.
- **Upstream publishes only the receiving end.** MXL's 17 repainted layouts enter through `--albedo` atlases that are
  already at our pin. No prompt, model, script or registration code exists anywhere upstream. The generator and the
  aligner are ours to build; four small correction functions and the manifest shape are worth vendoring. No pin bump.
- **The pilot recipe is recovered and works.** One Codex session (2026-12-04/05) repainted all
  of `frozenriver1` with the built-in image tool: 3x2 guide sheets, original alpha cut back, luma and chroma locked.
  The owner approved the look. The tile-seam complaint was the stock floor-edge bug, fixed by #2843/#2845 (owner,
  2026-12-06; the flat-water crop was pixel-identical in stock and repaint). The repaint has not been seen in game
  since that fix, so HR-07 confirms it on the padded build.
  The pilot's packed atlases are stale (padding, 4 floor mips, repacked walls, 10 new companion-face models); the raw
  sheets and the method are reusable.
- **Architecture: three new offline tools, one optional build step, one manifest.** Offline authoring writes immutable
  per-tile art (keyed by the classic tile's content hash) into a sha256 store. The build pastes that art over the
  Real-ESRGAN output between the upscale and stage-4x steps. Stage, upscale, light, BC1, mips, band split and both
  ESRGAN caches stay untouched; maps without art keep their keys. CI and installs never call a model.
- **No money is spent; the Codex weekly limit sets the pace.** The owner chose the Codex built-in image tool
  (2026-12-06). Planning figure 2,800 to 5,300 sheets including retries: 24 to 44 hours of generation at the measured
  2 sheets a minute, and roughly two to four full weekly limits (one pilot reading, to be measured in HR-08).
- **Qualify before spending:** Ruined Cistern (full), Torajan Jungle (full, outdoor), Ancestral Trial (regression on
  recovered art), plus six cheap mini-fixtures for untested classes. Owner go/no-go on measured numbers.

## 2. Recommended architecture

```
export (existing)            author (new, offline, Codex)                build (existing + 1 step)
stage 1x --export  ->  pd2_art_gen: plan -> guide -> import     ->   upscale (ESRGAN, unchanged)
 1x atlases+tables      pd2_art_register: cut back, lock, gate          pd2_25d_art apply  <- manifest + store
                        -> store objects/sha256/.. + manifest row       stage 4x, light, install (unchanged)
                        pd2_art_qa: matched renders + metrics
```

Decisions (each is the smallest option that fully works):

1. **Unit of storage: one art PNG per unique classic tile**, key = sha256 of the tile's size, alpha mask and opaque
   RGB read from the install's own `s1/export` atlas. A tile painted once serves every variant, map and repack
   (#2847 repacked 121 maps; per-atlas art would have been orphaned). Stability of this hash across atlases is
   ASSUMED and is the first thing HR-03 proves.
2. **Unit of generation: a guide sheet** (not a tile, not a scene). Per-tile calls are 13,058 requests with no
   context; scene chunks cost about 28 times more and repaint the same tile everywhere it is laid. Two sheet kinds:
   - *slot sheet* (pilot, proven): up to 6 isolated pieces on flat grey, for floors, walls, props, roofs;
   - *assembled sheet*: multi-piece objects (tree groups, a corner with its orientation-4 companion, tall walls)
     composed as the DS1 places them, painted as one, cut back to pieces.
   Not built unless HR-07 fails the join criterion: floor diamonds laid in a real DS1 neighbourhood ("lattice sheet").
3. **Silhouette and geometry are never the model's.** Alpha always comes from the pipeline cell. Art replaces colour
   only, before `pad_floor_edges`, band split, BC1 and the mip cap, so #2843/#2845/#2846/#2847 behaviour is inherited.
4. **Colour lock** = the pilot's maths (luma mean/std match, 53% large-scale shading restore, chroma = source + 24%
   of the generated delta, rim feather) plus vendored MXL `match_paving_tone`, `lift_shadows`, `void_floors`,
   `clear_void_floors` (`tools/maps_upscale.py:55-135 @ af17598`, MIT header, one NOTICE sentence). Reference is the
   current 4x output, as #2842 asks.
5. **Build integration** = one optional `art` step in `build_map` (`tools/pd2_25d_install.py:569-570`), new tool
   `tools/pd2_25d_art.py apply`. Three key edits in install.py and prune (doc 03 D1). A manifest row whose blob is
   missing fails the build; it never falls back silently.
6. **Store** = toolkit `hdkit.store` layout (`objects/sha256/<2hex>/<sha>`), local folder next to the 2.5D cache
   (`PD2R_ART_STORE`, default `C:\pd2r-cache\art`). The release runs on the self-hosted runner
   (`release.yml:47`), so no public host is needed for builds. No off-machine backup (owner decision D4: no paid art).
7. **Manifest in git**: `tools/data/pd2_25d_art/<batch>.json`, one file per production batch so parallel lanes never
   conflict. Row: tile sha -> art sha, size. Provenance sidecar in the store per request: guide sha, mask sha, prompt
   text, model snapshot id, size, quality, date, raw output sha, register version, gate metrics, reviewer, approver.
8. **Generation backend** = the Codex built-in image tool, as in the approved pilots (owner, 2026-12-06). A Codex
   lane calls it once per guide sheet and `pd2_art_gen.py import` files the result in a request cache keyed by
   sha(guide, mask, prompt). Nothing is ever generated twice. The cache does not care who made a sheet, so a paid
   API (doc 05) can be added later as one more way to fill it; nothing is built for that now.

Toolkit against PD2R: everything above is PD2R (`tools/pd2_art_*.py`, `tools/pd2_25d_art.py`); it has one consumer.
The toolkit already supplies `hdkit.store`, `hdkit.view map sheet|serve`, `hdkit/view/metrics.py` and `hdkit.gpugate`
at the pin. One optional toolkit change: vendor MXL `maps_rounds.py` (214 lines) into `hdkit/maps/` for the 4K crop
review page. It is off the critical path; do it only if HR-06 finds `map sheet` cannot render a candidate tree.

Explicitly not done: no MXL pin bump (re-keys every map and every ESRGAN tile, breaks `_floor` paths; doc 02 section
8), no converter redesign, no per-map art folders, no animation work (the pipeline draws frame 0 only), no shadows
(never drawn), no DS1 object edits, no normal/ORM repaint (albedo only, as the pilot).

## 3. Recovered local experiments

| Item | Where (under `recovered\<pilot-session>\`) | Status |
|---|---|---|
| 29 raw generated sheets (3 Cistern, 26 Ancestral) | `generated_images\` | reusable input for re-registration |
| Guides, masks, layout JSON, scene inventory | `mxl-repaint-research\ancestral-trial\`, `cistern-pilot\` | method reusable; re-export from current cache |
| Prompts | `transcript-extracts\openai-image-calls-verbatim.txt` | reusable; the two `prompts.json` files hold only `undefined` |
| Registration and colour lock | `openai\preview-openai.py`, `map-pilot\pack.py` | port into `pd2_art_register.py` |
| Seam repair (tileable detail field) | `seam-fix\stitch-floor.py` | offline only, never seen in game; candidate A in qualification |
| HDKit matched-camera renders | each folder's `render.ps1`, `compare.py` | reusable; hard-coded cache key `f6ad8f9d...` is gone |
| Klein 4B and Qwen local runs | `cistern-pilot\flux-local\`, `qwen-local\` | Klein is the owner-approved Cistern look; kept as the quality bar |
| Packed overlays and both zips | `map-pilot\*.zip` | **stale, do not install** |
| Handoff | `origin/handoff/orchestrator-2026-12-05` @ `80b5f12a` | read; its zip SHA has a typo (real hash in doc 01) |

Worked: 149 of 150 `frozenriver1` regions registered with no silhouette change; region luma within +/-0.23 levels;
"strong HD repaint" wording with the palette named; 29 generations, none failed; about 2 sheets a minute.
Failed: weak local edits on dark ice; a prompt that asked for a recolour (Cistern pass 1). The seams seen in game
were the stock bug fixed by #2843/#2845; the pilot session's second theory (detail does not continue across
independently painted diamonds) was never observed after the fix.
Stale against the corrected pipeline: floor art fits the same boxes but needs the padding ring and 4 mips; wall art
must be re-mapped by model name (16 of 69 boxes match); 10 companion-face models are unpainted.
Known limit: generated art was about 0.7x the atlas region's pixel size. It adds structure, not resolution.

## 4. Reuse matrix (summary; full table with refs in doc 02 section 7)

| Capability | Class | Source |
|---|---|---|
| Reference export (1x atlases + tables) | already available | `pd2_25d_stage.py build --export` |
| Compile, BC1, floor mips, band split, floor padding, caches | already available | `pd2_25d_stage.py`, `pd2_25d_install.py` (PD2R is ahead of upstream: upstream is BC3, unsplit) |
| sha256 object store | already available | toolkit `hdkit/store.py @ b49e7cd3` |
| Matched-camera classic/HD renders | already available | toolkit `python -m hdkit.view map sheet` |
| Cell gates (alpha loss, halo, seam) | already available | `pd2_25d_upscale.py:check_atlas`, `check_cell` (thresholds unchanged) |
| Guides, masks, layout, prompts, registration, colour lock | locally recoverable | pilot scripts (section 3) |
| Floor tone match, shadow lift, void floors | reusable unchanged (vendor) | MXL `maps_upscale.py:55-135 @ af17598` |
| Floor variants (one slot per key and variant) | requires adaptation | MXL `sprite_scene.py:844-848, 868` into `split_write_floor` |
| Manifest `files[{path, sha256, size}]` shape | requires adaptation | MXL `tools/data/reimagined/*/atlases.json`; key by tile, add provenance |
| Audit and 4K round crops | requires adaptation | MXL `maps_audit.py`, `maps_rounds.py` (unchanged since pin) |
| Guide planner, request cache, ledger | new | nothing upstream |
| Lattice and assembled sheets, per-tile aligner | new | nothing upstream |
| Wall tone match | new | upstream corrects floors only |
| Build `art` step, key edits | new | doc 03 D1 |
| Map approval record | new (a manifest field) | upstream has none |

## 5. Inventory and production grouping (measured; doc 04)

| Measure | Value |
|---|---|
| Levels / layouts | 62 (PD2R ids 170-231) / 132. "X/74" was PD2 ids 137-210: the 12 missing are cut (7) or guild halls (5) |
| Tiles present / drawn / unique drawn | 33,160 / 13,625 / 13,058 (104.3 M px at 1x, 1,669 M at 4x) |
| Unique by kind | about 7,500 floor, 5,000 upright; 260 trees, 406 roofs, 455 corner parts, 503 props |
| Stock / PD2 art | 8,304 / 4,754 (2,106 with no stock look-alike, ESTIMATE) |
| Oversize | 904 taller than 1024 px at 4x, 340 taller than 1536, 145 huge |
| Animated | 224 pictures in 13 levels; only frame 0 is drawn today |
| Families / kits | 42 level families, 66 tileset kits |
| Sheets (plain packer, 4x native) | 4,080 at 1536x1024; 5,757 at 1024x1024; area lower bound 1,977 |

Grouping rule: the planner assigns every unique tile to exactly one batch, in family order (doc 04 section 7 "new
pictures in order"), and freezes that plan before any generation. Proposed 8 batches by tileset kit, each at most
about 600 sheets: Act 1, Act 2, Act 3, Act 4, Act 5 siege and town, Act 5 ice and Baal, PD2 new art, remainder.
Later batches only paint what earlier ones did not, so shared art is painted once.

Intentional differences stay intact for free: palette twins (Hellcaves against Descent, 82 pictures) have different
RGB and so different tile hashes; ambient-light differences (Djinns Domain against Djinns Domain Red) are applied by
the engine at draw time, so those maps share art and only review renders must use the right light.

Lower walls (orientations 16 to 19: 185 pictures, 24 levels) are not drawn in game on Horazon's Memory (owner,
2026-12-06): bug #2941, and #2942 audits every layout for other missing pieces before the tile list is frozen.

Found on the way (not remaster work; each needs its own issue): floor rarity variants collapse to one picture per
key (about a fifth never shown, G2); 6,369 tree cells in Frozen Forest and Poisoned Well have no tile in the loaded
DT1s; 4,080 animation frames are ignored.

## 6. Qualification

Order: Ancestral Trial regression first (cheapest, proves the build step), then Cistern, then Jungle, then the mini-fixtures.

| Fixture | Scope | New generation | Proves |
|---|---|---|---|
| Ancestral Trial `frozenriver1` (regression) | re-register the recovered 26 sheets through the new tools; paint only the 10 companion-face models and anything the padded export adds | about 2 to 4 sheets | build step, ice cliffs, water, pillars at cells (53,74) (56,76) (54,84) (71,101) (27,74) (41,18), #2838/#2840/#2844 intact |
| Ruined Cistern `ruinedcistern` + v2, v3 (primary) | full repaint, 227 pictures | 43 to 80 sheets | reproduce the workflow with the new tools, masonry, floor-wall joins, water, PD2 tiles (7), variant reuse (v2 adds 2 pictures, v3 none) |
| Torajan Jungle `jungle1` + `jungle2`, `jungle3` (secondary) | full repaint, 574 pictures, all stock | 155 to 238 sheets | organic terrain, 32 tall tree groups (assembled sheets), sparse alpha, 398 floor keys over two 8192 bands, #2845 padding, #2846 budget, reuse (jungle2 adds 25, jungle3 adds 1) |
| Mini-fixtures (HDKit only, in game only on failure) | lava floor frame 0; a Poisoned Well bank set; roofs (Fortress); one huge cliff (`expansion-siege-rockcliff-a5`); lower walls painted flat; one PD2 new-art kit (Ashen Plains) | about 12 to 20 sheets | every remaining high-risk class without another full map |

Settled before qualification:
- Floor joins are treated as solved by #2845. HR-07 only confirms it with the join criterion below on the padded
  build. If it fails, try the recovered tileable-field stitch first, then lattice sheets.
- Canvas scale is fixed: the built-in tool returns 1536x1024, so sheets stay at the pilot's 6 slots (about 0.7x of
  4x). If the detail criterion fails at the 4K camera, the fallback is fewer pieces per sheet.

For both full fixtures: matched-camera triples (legacy | current stock 4x | compiled remaster) from the built
`.texture` files, at three or more spots per map in HDKit and the same spots in game. One labelled composite per spot,
sent to the owner in chat, never committed.

Acceptance (all measured on compiled assets; any miss blocks the go):

| Area | Criterion |
|---|---|
| Silhouette | alpha of every remastered cell equals the pipeline's (100%); `check_atlas` passes at today's `ALPHA_LOSS_MAX`, `HALO_MAX`, `SEAM_MAX` |
| Registration | residual offset after fit at most 2 px at 4x for 99% of cells (edge phase correlation against low-passed stock 4x); the rest regenerate |
| Colour, brightness | per-cell mean luma shift at most 1.0 level; mean colour dE00 at most 3 against stock 4x; whole-frame mean luma within 1% |
| Joins | gradient across floor-cell borders divided by interior gradient is at most 1.10 times the legacy render's ratio, at mips 0 to 3; same test on wall-to-wall and floor-to-wall crops; zero dark-line pixels on the flat-water crop |
| Detail | sharpness at the 4K camera (scale 3.6) at or above stock 4x on 90% of crops; independent reviewer finds structure, not noise |
| Geometry | upright pieces legacy = converter = preset (frozenriver 1031 / 1021 / 1316); `budget_checked` drops nothing on jungle; total `.texture` bytes per map unchanged |
| Reuse | variants build with no generation beyond their own new pictures (2 + 0; 25 + 1) |
| Determinism | two clean builds from one manifest give the same installed key and bytes; a map without art keeps its keys with 100% cache hits |
| Runtime | each fixture opens from its item on a named slot, no crash, console-only proof plus the composites |
| Review | an independent reviewer on a different model reports no blocking finding; then the owner's go |
| Economics | measured minutes and Codex limit use per accepted tile; automated reject rate at most 30% |

### Mini-fixture results (#2927, 2026-12-06)

One sample per class on single-DS1 builds (`lava1`, `poisonedwell`, `fortress1`, `ashenplains1`, `siege1`), judged in HDKit
(3 spots each, stock 4x built without art against the remaster; art never touched Real-ESRGAN, every step a cache hit).
Gates are seam, halo and alpha only (#2969). 14 sheets plus 2 retry sheets, 84 tiles.
The 84 manifest rows are samples, parked with `"maps": []` so no install reads them: a map takes art only when every
tile has a row (no ESRGAN/Codex mix). To qualify one again, list its map in the rows' `maps` on a scratch copy.

| Class | Sample | Tiles | Registration | HDKit section 6 |
|---|---|---|---|---|
| Lava floor, first frame | `lava1`: 6 lava, 6 crust edges | 12 | 12/12 | pass |
| Poisoned Well | `poisonedwell`: mud, olive marsh, wreck planks, 6 walls (the map has no water banks) | 24 | 24/24 | pass |
| Roofs | `fortress1`: 12 `roof_*` | 12 | 12/12 | joins ratio at mip 3 is 1.10 to 1.16 on the two roof spots; the dark-line pixels are the same in the stock render. **Owner passed.** |
| PD2-only art | `ashenplains1`: 6 floor, 6 stone wall, 6 tree | 18 | 18/18 (one tree at 1.09 luma, report-only) | registration 95.9 to 98.0% (limit 99), detail 49 to 71% (limit 90) on dense dark foliage; looks as sharp by eye. **Owner passed.** |
| Huge cliff | `siege1`: 12 tallest `rockcliff` walls (700 px tall at 1x) | 12 | 12/12 after the rules below | pass by eye, see the rules |
| Flat lower walls | `siege2`: 6 `lower_*` (pale grey fading to white) | 6 | 6/6 after the rules below | pass by eye, see the rules |

Special rules found:
- **Tall thin pieces (cliffs, lower walls):** the painting itself is good, but Codex puts a brighter or darker rim along a
  piece's left and right edges. The halo gate reads the 4 px edge band against the classic pixels and the coarse luma
  lock does not reach it, so 13 of 18 tiles failed halo (+9 to +16, lower walls -10 to -30) and showed as thin vertical
  lines along the joins. A prompt-only retry (the rim kept as reference) cut the failures from 13 to 7. The rule: register
  such sheets with `pd2_art_register.py sheet --keep-rim`, which matches each piece's edge columns (16 px deep, per row
  from its own left and right edge) to the 4x cell's luma. Off by default, so no existing art changes.
- **Pieces over 700 px tall** fit a 512 px slot at about 0.64 scale and paint well at that size; no assembled sheets are
  needed for these (the 4x cells are 2,800 to 3,200 px tall).
- **No water banks in Poisoned Well:** the class is mud, marsh and wreck planks; "bank set" in this plan meant those.
- A tile the halo gate rejected and `--keep-rim` fixes needs no regeneration; a retry plan (`odd-halo-retry`) was spent on
  12 tiles before the cause was found, and `siege1` also carries one tile (`wall_1_3_8`) that the old offset gate hid.

## 7. Owner decisions, blockers, risks

Decided by the owner on 2026-12-06:

| # | Decision | Answer |
|---|---|---|
| D1 | Generation backend | The Codex built-in image tool, as in the pilots. No paid API for now, so no API key, budget cap or Batch API. Doc 05 stays as reference only |
| D2 | #2862 exclusive window | The restructure is done before the remaster begins; HR-00 confirms it |
| D3 | Floor rarity variants | Fix first (HR-02), before the tile list is frozen |
| D4 | Off-machine backup of the art store | Not needed: no paid art |
| D5 | Stock Blizzard tiles | In scope |
| D6 | Final in-game sample | 5 maps |
| D7 | Cistern look | The owner judges from the side-by-sides |
| - | Tile seams | Solved by #2845; HR-07 confirms on the padded build |

Risks:

| Risk | Mitigation |
|---|---|
| **The Codex weekly limit sets the calendar.** One reading in the pilot: about 1% of the weekly limit per 14 sheets. At that rate 2,800 to 5,300 sheets is roughly two to four full weekly limits (ESTIMATE from a single 1% step) | HR-08 measures limit use per sheet; HR-11 turns it into a schedule. Options then: accept the calendar, a second account, or credits. Keep other Codex work (reviews, checks) small while a batch generates |
| The tool's model is not exposed and can change without notice | provenance records tool, Codex version, date and session; each batch starts with one already-accepted reference sheet and compares the result |
| The tool runs only inside a Codex session, at about 2 sheets a minute whatever the fan-out | one generation lane at a time; sessions of at most 60 sheets, state on disk, restart and resume |
| Model moves or rescales pieces | per-piece fit with a hard scale window, original alpha, automated reject and two retries |
| Brightness or palette drift | colour lock in registration, not in the prompt; section 6 thresholds |
| Joins between repainted tiles (believed solved by #2845; not re-seen in game) | join metric in HR-07; the recovered stitch, then lattice sheets, only if it fails |
| Tile hash not stable across atlases | proven on one DS1 pair in HR-03 before anything else is built on it |
| A cache-keyed edit during a build redoes every map | HR-02 and HR-03 land one after the other in one quiet window, checked with a prune dry run |
| Art store lost (no backup by decision) | it is regenerable at the cost of limit and time; the request cache and plan make a rerun exact |
| Automated use of a subscription tool | owner's decision; doc 05 notes the consumer terms discourage programmatic extraction |
| Disk | cache is 474 GiB today; a full remaster adds one generation of stage-4x and light entries plus a 9.2 GiB tree. Check free space and prune (dry run first) before production |

## 8. Epic and child issues (filed 2026-12-06)

Epic: #2842. All children are native sub-issues with native blocked-by links.

| ID | Issue | Goal | Blocked by | Implementer | Reviewer / checker | Game check |
|---|---|---|---|---|---|---|
| HR-00 | #2917 | reconciliation gate on `next` | - | Sonnet, low | orchestrator reads the result | no |
| HR-01 | #2918 | research docs and pilot archive on record | #2917 | Sonnet, low | Sol 6.2 | no (docs) |
| HR-02 | #2919 | every floor rarity variant drawn | #2917 | Opus, medium | Sol 6.2 | one brief |
| HR-03 | #2920 | optional art step in the 2.5D build | #2919 | Opus, medium | Sol 6.2 | no (build ref check) |
| HR-04 | #2921 | registration, colour lock and gates tool | #2917 | Opus, medium | Sol 6.2 | no |
| HR-05 | #2922 | guide planner and Codex generation runbook | #2917 | Opus, medium | Sol 6.2 | no |
| HR-06 | #2923 | comparison and metrics tool | #2917 | Sonnet, medium | Sol 6.2 | no |
| HR-23 | #2941 | bug: lower walls under platform edges are not drawn (Horazon's Memory; 24 levels use the class) | - | Opus, medium | Sol 6.2 | one brief |
| HR-24 | #2942 | audit all 132 layouts for geometry missing against legacy | #2923 | Sonnet, medium | Sol 6.2 | no |
| HR-07 | #2924 | qualify Ancestral Trial (regression) | #2920 #2921 #2922 #2923 | Sonnet, medium; Codex generates | Sol 6.2 check | one brief, pinned sha |
| HR-08 | #2925 | qualify Ruined Cistern | #2924 | Sonnet, medium; Codex generates | Sol 6.2 check | one brief |
| HR-09 | #2926 | qualify Torajan Jungle | #2925 | Sonnet, medium; Codex generates | Sol 6.2 check | one brief |
| HR-10 | #2927 | qualify odd tile types | #2925 #2941 | Sonnet, medium; Codex generates | visual reviewer | only on failure |
| HR-11 | #2928 | go/no-go report | #2924 to #2927, #2941, #2942 | report writer Opus, medium | owner GO | no |
| HR-12 to HR-19 | #2929 to #2936 | production batches 1 to 8 (Act 1, Act 2, Act 3, Act 4, Act 5 siege and town, Act 5 ice and Baal, PD2 new art, remainder) | #2928 | Sonnet, medium; Codex generates | visual reviewer Opus | no (build ref check) |
| HR-20 | #2937 | validate all 132 layouts | #2929 to #2936 | Sonnet, medium; tables Haiku | Sol 6.2 | no |
| HR-21 | #2938 | release integration | #2937 | Sonnet, medium | Sol 6.2 | no (tooling) |
| HR-22 | #2939 | runtime check of 5 maps and close | #2938 | - | Sol 6.2 checks; owner sign-off | yes, the 5 maps |

```mermaid
flowchart TD
  G[HR-00 #2917 gate] --> D[HR-01 #2918 docs]
  G --> V[HR-02 #2919 floor variants] --> A[HR-03 #2920 art build step]
  G --> R[HR-04 #2921 registration tool]
  G --> P[HR-05 #2922 planner and Codex runbook]
  G --> Q[HR-06 #2923 comparison tool]
  A --> AT[HR-07 #2924 Ancestral Trial]
  R --> AT
  P --> AT
  Q --> AT
  AT --> RC[HR-08 #2925 Ruined Cistern]
  RC --> TJ[HR-09 #2926 Torajan Jungle]
  RC --> OT[HR-10 #2927 odd tile types]
  AT --> GO{HR-11 #2928 owner go/no-go}
  RC --> GO
  TJ --> GO
  OT --> GO
  LW[HR-23 #2941 lower walls bug] --> OT
  LW --> GO
  Q --> AU[HR-24 #2942 missing-geometry audit] --> GO
  GO --> PB[HR-12..19 #2929-#2936 production batches 1-8]
  PB --> VA[HR-20 #2937 validate 132 layouts]
  VA --> RL[HR-21 #2938 release integration]
  RL --> RT[HR-22 #2939 in-game check of 5 maps, close #2842]
```

Parallelism: HR-23 starts at once, next to the gate (it does not depend on the remaster tools). HR-01, HR-04, HR-05
and HR-06 run together after HR-00 (four lanes). The cache-keyed changes HR-02, HR-23 and HR-03 land one at a time,
each in a quiet-cache window, HR-03 after HR-02. HR-24 runs as soon as HR-06 is merged, next to qualification; each
of its findings becomes an issue that blocks HR-11 or is recorded as intended. One Codex generation lane runs at a time (throughput is per account). Registration, build and
comparison for one batch can run while the next batch generates; builds and game checks take turns on the shared
machine.

Review gates: every PR gets an independent reviewer; at most two fix cycles, then new findings become issues.
Production PRs change only a manifest file and a changelog fragment, so their review is a visual reviewer reading
the comparison report and contact sheets. Code reviews and game checks stay on codex Sol 6.2 (standing rule).
Production visual reviews go to Opus so the Codex weekly limit is spent on generation and the reviewer is not the
generator's vendor.

Stop conditions (a lane stops and reports one line): the Codex limit share for the batch is used up; reject rate
above 40% over 30 sheets of a batch; three tool failures in a row; the batch's reference sheet no longer matches its
accepted result (the hidden model changed); any request to waive a gate threshold; a cache-keyed file would be
edited while a build runs; a fixture misses a section 6 criterion twice.

Rollback: art is additive. Reverting a manifest file returns its maps to Real-ESRGAN under their old keys, which
are still cached (do not prune the pre-remaster generation until the release has shipped). HR-02, HR-03 and HR-23 are one
revertible PR each. A release is rolled back by reverting manifests and re-running the release.

## 9. Cost, duration, overnight execution

No money is spent (D1). The scarce resources are the Codex weekly limit and wall time. Figures are ESTIMATES from the
pilot until HR-08 measures them.

| Item | Low | High | Basis |
|---|---|---|---|
| Base sheets | 2,200 | 4,080 | 13,058 pictures at 6 a sheet, against the plain-packer count with oversize cuts |
| With retries (x1.3: 20% gate rejects, 10% review regenerations) | 2,800 | 5,300 | pilot had 0 of 29 failures but 3 prompt rounds on Cistern |
| Generation wall time | 24 h | 44 h | 2 sheets a minute, measured, flat under fan-out |
| Codex weekly limit | about 2 limits | about 4 limits | 1% per 14 sheets, one reading |
| Qualification | 280 sheets | 440 sheets | 2.5 to 4 h of generation, about 20% to 30% of one weekly limit |
| Art store | 15 GB | 25 GB | raw sheets about 3 MB, guides and masks, per-tile 4x PNG about 5 to 8 GB |
| Release 7z | 1.0 GB | 1.3 GB | today 996 MB; BC1 size is fixed, detail compresses worse |
| Calendar | 3 weeks | 6 weeks | foundation 2 to 3 days, qualification 2 to 3 days with owner go, production bound by the weekly limit, validation and release 2 to 3 days |

Overnight design:
- State lives on disk, not in an agent: the frozen plan, the request cache (key = sha of guide, mask and prompt),
  a `ledger.jsonl` line per sheet (time, session, result, limit reading) and per-batch `status.json`. A restarted lane
  runs the same command and continues; a sheet in the cache is never generated again.
- The generation lane is a Codex session following the HR-05 runbook: ask the planner for the next pending sheets,
  call the built-in image tool with the guide as the only reference, `import` the result, repeat. At most 60 sheets
  a session (the pilot thread reached 225M input tokens), then exit; the orchestrator starts the next one.
- Limit control: the orchestrator gives each night a sheet count; the lane stops at that count or at the stop
  conditions in section 8. It records the limit reading at start and end.
- Bounded retries: two per sheet with the gate's reason added to the prompt suffix; after that the tiles stay on
  Real-ESRGAN and are listed in the batch report (thin and tiny sprites use the same path).
- Context: lanes report PR URL, CI state and one line per check; the orchestrator never reads images, diffs or logs.
  Visual review runs in short-lived reviewer agents. Handoff per the toolkit template when context fills.
- No GPU job during a game check (`hdkit.gpugate`); builds go through `pd2_25d_install.py` only.

## 10. Reconciliation against `next` (done 2026-12-06)

The restructure moved during this session: `9a4628fe` -> `388e5ff3` (#2911, W10 release helpers) -> `07032f5e`
(#2912, W8 parts registry). `git diff --stat 9a4628fe..07032f5e` over the art paths shows only the predicted lines:
`tools/install.ps1` (4 lines, slot gate), `.github/workflows/release.yml` (1 line, validation), `tools/README.md`.
No change to `tools/pd2_25d_*.py`, `tools/prune_25d_cache.py`, their tests, `tools/data` or `docs/research`. No PR
is open against `next`. #2862 stays open for parked items (#2874, #2879, #2880). Every file:line in docs 02 and 03
for the 2.5D tools therefore still holds at `07032f5e`.

The gate is still mandatory at implementation start (HR-00): re-run doc 03 A4 on the then-current `next`.

Not checked in this research: no upstream tool was run; nothing was built or seen in game; Cistern atlas boxes were
not re-hashed against the current cache; free disk space; how fast a full batch drains the Codex weekly limit.

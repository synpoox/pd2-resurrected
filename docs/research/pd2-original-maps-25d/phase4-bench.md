# 2.5D phase 4: fixed-preset benchmark (1x and 4x)

Results for #2327 (part of #2319), 2026-11-29. Candidate: level 170, PD2's `UberDiabloLvl` fixed preset staged by #2321
(1x) and #2323 (4x atlases). Raw data, screenshots and the driver stay outside Git, in
`C:\D2RTestSlots\runs\l2327-bench\bench\` (`results.jsonl`, one hold CSV per rep, `l2327_bench.py`).

## Verdict

- **1x passes** every limit below. Frame time is 8% faster than the control (p50 13.27 against 14.46 ms), load and
  teardown match it, RAM and VRAM do not change.
- **4x passes the frame-time, load, teardown and RAM limits.** It has one open item: in 2 of 3 reps a single hold frame
  took 101 and 173 ms. The control's worst frame was 65 ms and the fixture's 76 ms. p99 did not move. This is an
  investigation item for #2331, not a fail. Atlas streaming is the likely cause but is not proven.
- **No 10% frame-time trigger** was hit at either size.

## Setup (matched for every rep)

| Item | Value |
|---|---|
| Machine | Ryzen 7 9800X3D (16 threads), 62 GB RAM, RTX 5070 Ti, 120 Hz display. Other slots' games ran in parallel (Slot4 game check, Slot3 #2323 check), so machine load was not idle |
| Build | test branch `dc9ff53e`, core-rules 0.2.8, D2R 3.4.0 on image `0x6ab3782c`, D2RLoader 1.3.1-beta, Slot2 |
| Candidate | 1x overlay `uberdiablolvl-1x-r2` (manifest sha256 `C044F44D…12FF`); 4x overlay `uberdiablolvl-4x` (manifest `FE5F8260…7557`; only the 3 `*_alb.texture` atlases differ) |
| Character | PdWarlock, level 99, Hell, no mercenary; `cheat nogethit 1`, `god 1`, `speedup 300`; no freeze commands |
| Settings | 1920x1080 windowed, resolution scale 100, texture, shadow, AO and VFX quality 4, DLSS off, **VSync off for the run** (restored to on afterwards), no frame cap. Window behind other windows (the harness never takes focus) |
| Route per rep | start in Harrogath (`cheat goto 109`), warp to the spot, 8 s load window, 4 s settle, 30 s hold standing still, warp back to Harrogath, 8 s teardown window |
| Repetitions | 3 per spot per size, interleaved control, candidate, fixture. 1x and 4x were separate game sessions |

## Control and fixture

- **Current-route control: level 145**, the live Cartographer Dclone arena (`cheat goto 145`), which is today's Dclone
  route.
- **Candidate: level 170** at its centre (`cheat goto 170,15117,6557`).
- **Larger, high-entity fixture: level 108**, the Chaos Sanctuary (`cheat goto 108`). It is a stock Act IV preset level,
  much larger than 170, with live monsters and fire effects.

## Method (reused tools, one new script)

- **Frame time:** DXGI `Present` start events (ETW provider `Microsoft-Windows-DXGI`, event 42) for the game's PID, with
  built-in `logman` and `tracerpt`. That is the same source PresentMon uses, and it needs no admin rights and no code in
  the game. Frame time is the interval between presents. The toolkit and MXL had no frame-time recorder for Windows
  (MXL's `drawcap` probe is not built here, and its harness frame counter belongs to MXL's own plugin).
- **Load and teardown:** the longest present gap within 8 s of the `cheat goto` (the warp stall).
- **RAM and VRAM:** MXL `tools/resource_sample.ps1`, run directly: working set, and dedicated GPU memory from the
  `GPU Process Memory` counter. The sample was taken after the hold, with the scene still loaded.
- **Models:** MXL `tools/cache_probe.py counts` and `paths 0x26648` (the ModelAsset cache, read-only). Overlay models are
  the cached keys under `/mxl/wallsprite/`.
- **Atlases:** counted from the overlay. The probe finds no texture cache.
- The ETW session stopped before the probes ran, so their cost is not in the frame times. Nothing logs inside the game.

## Results (median of 3 reps)

Frame time is taken over the reps in the ~70 fps regime (see "Frame-rate regimes" below).

| Spot | p50 ms | p95 ms | p99 ms | Worst frame ms | Load stall ms | Teardown stall ms | RAM MB | VRAM MB | ModelAsset entries | Overlay models |
|---|---|---|---|---|---|---|---|---|---|---|
| 145 control (1x session) | 14.46 | 15.88 | 16.84 | 27.6 | 35.2 | 32.2 | 3851 | 6425 | 1526 | 0 |
| **170 at 1x** | **13.27** | **14.38** | **14.94** | 30.9 | 32.9 | 22.6 | 3744 | 6425 | 1395 | 25 of 25 |
| 108 fixture (1x session) | 14.79 | 16.39 | 17.19 | 68.1 | 141.5 | 62.7 | 3759 | 6419 | 1098 | 0 |
| 145 control (4x session) | 14.68 | 33.2 | 34.7 | 64.8 | 49.7 | 22.6 | 3717 | 6928 | 1526 | 0 |
| **170 at 4x** | **13.31** | **14.41** | **15.15** | **173.3** | 29.0 | 28.5 | 3734 | 6928 | 1395 | 25 of 25 |
| 108 fixture (4x session) | 14.53 | 16.23 | 17.08 | 76.0 | 92.9 | 80.0 | 3846 | 7049 | 1098 | 0 |

- **Models and atlases:** 25 overlay models (all present in the ModelAsset cache at level 170). There are 8 texture
  files: 3 albedo atlases plus 5 shared black and flat maps. The `model_lod_desc.bin` merge keeps D2R's 14312 entries and
  adds 25. Texture bytes are 6.7 MB at 1x and 46.7 MB at 4x: each of the 3 atlases is 16 times larger, +40 MB in all.
- **1x overlay models:** the 1x run's key filter was wrong (it looked for `pd2r25d`). A read at level 170 right after the
  run found 1395 ModelAsset keys, 25 of them overlay models, the same as at 4x.
- **VRAM** is the game's whole dedicated GPU memory and grows over a session. Each spot reads about the same value
  within a rep, so a per-scene delta cannot be separated at this resolution. The 4x session sat about 0.5 GB higher than
  the 1x session at every spot, the control included. That is session-level drift, larger than the 40 MB atlas growth,
  so this run cannot attribute it to 4x.

## Frame-rate regimes

With VSync off, the background window ran at about 70 fps (13-15 ms) most of the time, with the GPU at 12-30%: a limit
outside the scene. Some reps switched to an uncapped regime (2.7-5 ms, up to 370 fps). In the 4x session these were
control rep 3, candidate reps 1 and 3, and fixture rep 3. Control rep 1 of that session was GPU-busy (95%) with a
p95 of 50 ms. These are external-load changes, not spot changes, so the table compares only the ~70 fps reps. In the
uncapped regime the 4x candidate still ran at a p50 of 2.7 ms, against the control's 5.25 ms. Because of the ~70 fps
ceiling, a render-cost regression smaller than the headroom could hide. The limits below therefore also need a check
that the GPU is not saturated.

## Acceptance limits (from these measurements)

| Metric | Limit | 1x | 4x |
|---|---|---|---|
| Frame time p50 and p95, matched regime | ≤ control +10% (investigation trigger) | pass (-8%, -9%) | pass (-8% and -9% against the 1x-session control; that session's control p95 is inflated by one GPU-busy rep) |
| p99 frame time | ≤ fixture p99 (17.2 ms at ~70 fps) | pass (14.9) | pass (15.2) |
| Worst hold frame | ≤ fixture worst (76 ms) | pass (30.9) | **open** (101 and 173 ms in 2 of 3 reps) |
| Load stall (warp in) | ≤ fixture median (93-142 ms) | pass (32.9) | pass (29.0) |
| Teardown stall (warp out) | ≤ fixture median (63-80 ms) | pass (22.6) | pass (28.5) |
| RAM (working set) | ≤ control +10% | pass (-3%) | pass (+1%) |
| VRAM | ≤ control +10% in the same session | pass (equal) | pass (equal) |
| Overlay models cached | = manifest (25) | pass | pass |

## Left for #2331

- The 4x worst-frame item: re-run with a per-frame timeline around the hold start, to see whether the hitch is the
  first sight of the 16x atlases.
- A run with the window in front, or an explicit frame cap, to remove the ~70 fps regime. This needs a person at the PC
  or a fixed cap. The harness never takes focus.
- A per-scene VRAM delta needs a fresh session per spot. This run used one session for all three spots.

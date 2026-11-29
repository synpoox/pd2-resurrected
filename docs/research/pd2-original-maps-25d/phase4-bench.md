# 2.5D phase 4: fixed-preset benchmark (1x and 4x)

Results for #2327 (part of #2319), 2026-11-29. Candidate: level 170, PD2's `UberDiabloLvl` fixed preset staged by #2321
(1x) and #2323 (4x atlases). Raw data, screenshots and the driver stay outside Git, in
`C:\D2RTestSlots\runs\l2327-bench\bench\` (`results.jsonl`, one hold CSV per rep, `l2327_bench.py`).

## Verdict

- **1x passes** every limit below, over 3 valid reps. Its frame time was at or below the control's in every rep (p50
  13.23-13.37 ms against 14.26-14.93 ms). Both ran under a ~70 fps ceiling (see "Frame-rate regimes"), so this shows
  no regression. It does not measure a speed-up. Load, teardown, RAM and VRAM match the control.
- **4x frame time: see "Capped re-run (#2327)" below, which supersedes this bullet.** The first run's finding was: not repeatable, insufficient evidence. Only 1 of the 3 candidate reps ran in the comparable ~70 fps
  regime (p50 13.31 ms, p95 14.41 ms). The other two ran uncapped. One valid rep cannot show that a 10% regression is
  absent or present.
- **4x load, teardown and RAM pass** over 3 reps each. Those metrics do not depend on the frame regime.
- **4x worst frames:** two uncapped reps of the candidate had a 173 ms and a 101 ms frame. Those reps are excluded from
  the frame-time columns. The control's 65 ms worst also came from an uncapped rep. Within the ~70 fps regime, the
  candidate's one rep peaked at 16.2 ms, the control's at 59.9 ms (its GPU-busy rep 1) and the fixture's at 76.0 ms. This
  is an open investigation item for #2331, not a pass or a fail.
- **No 10% frame-time trigger** was hit at 1x. At 4x the trigger cannot be judged on n=1.

## Capped re-run (#2327): 4x stays within 10%, at a 60 fps cap

The first run left 4x at n=1 because the game switched between a ~70 fps and an uncapped regime. This re-run removes the
switch with an explicit **60 fps frame cap** (slot `Settings.json`: `Framerate Cap` 1, `Framerate Target` 60), the fix the
"Left for #2331" list named. Everything else matches the setup below, with these differences: Slot4 instead of Slot2,
test branch tip `01aa561f` (26 commits after `dc9ff53e`; core-rules rebuilt from it), the same overlays
(`uberdiablolvl-1x-r2`, `uberdiablolvl-4x`), and a fresh game session per size. All 18 reps ran at the cap (p50 16.64-16.75
ms, 1790-1799 frames per 30 s), so every rep is comparable. Raw data: `C:\D2RTestSlotsuns\l2327ench\` (`results.jsonl`,
hold CSVs, `l2327_bench4.py`).

Median (min-max over 3 reps), same machine, settings and route, control interleaved with the candidate:

| Spot | p50 ms | p95 ms | p99 ms | Max frame ms | Load stall ms | Teardown stall ms | RAM MB | VRAM MB |
|---|---|---|---|---|---|---|---|---|
| 145 control, 1x session | 16.68 (16.67-16.69) | 17.95 (17.85-18.10) | 18.59 (18.28-18.80) | 47.6 | 45.9 | 33.9 | 3991 | 6378 |
| **170 at 1x** | **16.65 (16.64-16.69)** | **17.92 (17.75-18.04)** | **18.61 (18.19-18.71)** | 26.3 | 35.8 | 39.9 | 4001 | 6308 |
| 108 fixture, 1x session | 16.68 (16.68-16.72) | 17.90 (17.78-17.96) | 18.41 (18.30-18.54) | 46.3 | 113.9 | 82.0 | 3967 | 6303 |
| 145 control, 4x session | 16.65 (16.64-16.66) | 18.15 (18.06-18.18) | 18.76 (18.72-18.93) | 25.1 | 48.0 | 38.7 | 3598 | 6523 |
| **170 at 4x** | **16.65 (16.64-16.71)** | **17.92 (17.78-18.15)** | **18.84 (18.27-18.89)** | **148.4 (r1)**; 48.6 (r2) | 44.4 | 32.5 | 3816 | 6554 |
| 108 fixture, 4x session | 16.65 (16.64-16.75) | 18.06 (17.71-18.07) | 18.62 (18.27-18.67) | 28.4 | 94.8 | 72.1 | 3872 | 6549 |

- **Verdict: 4x is within a 10% frame-time regression.** 4x p50 is 16.65 ms against the 4x-session control's 16.65 ms
  (0.0%), p95 is 17.92 ms against 18.15 ms (-1.3%), p99 is 18.84 ms against 18.76 ms (+0.4%). 1x p50 is 16.65 ms against
  16.68 ms. The 4x p95 range (17.78-18.15) lies inside the control's. No rep of either size is above the control's range
  by more than 0.4 ms.
- **Limit of this result:** a 60 fps cap hides any render cost under 16.7 ms. GPU use of the game stayed at 12-16% for the
  candidate (control 21-26%), so there was headroom, but the cap shows no speed-up or small cost. The pass means 4x
  holds 60 fps in this scene at 1080p; it does not rank 4x against the control below that.
- **Max frame (open item for #2331):** 4x rep 1 of level 170 had one 148.4 ms frame (the other 4x reps: 48.6 and 20.8 ms;
  1x: 21-26 ms). Rep 1 was the first load of the 16x atlases in the session, rep 2's 48.6 ms is smaller, rep 3 is
  clean. This repeats the first run's 173 ms and 101 ms hitches, so a one-off hitch on first sight of the 4x atlases is
  likely, but a per-frame timeline would be needed to prove it. It is a single frame in 1791, so p99 does not see it.
- **Load, teardown, RAM** again pass at both sizes (load 44.4 ms at 4x, below the fixture's 94.8 ms; RAM +7% at 4x against its
  control, 3816 against 3598 MB, below +10%). VRAM 6554 against 6523 MB (+0.5%) at 4x. The 1x numbers need no rerun and
  match the first run.
- **Overlay models** cached: 25 in all 6 candidate reps, 0 elsewhere.

## Setup (matched for every rep)

| Item | Value |
|---|---|
| Machine | Ryzen 7 9800X3D (16 threads), 62 GB RAM, RTX 5070 Ti, 120 Hz display. Other slots' games ran in parallel (Slot4 game check, Slot3 #2323 check), so machine load was not idle |
| Build | test branch `dc9ff53e`, core-rules 0.2.8, D2R 3.4.0 on image `0x6ab3782c`, D2RLoader 1.3.1-beta, Slot2 |
| Candidate | 1x overlay `uberdiablolvl-1x-r2` (manifest sha256 `C044F44D…12FF`); 4x overlay `uberdiablolvl-4x` (manifest `FE5F8260…7557`; only the 3 `*_alb.texture` atlases differ) |
| Character | PdWarlock, level 99, Hell, no mercenary; `cheat nogethit 1`, `god 1`, `speedup 300`; no freeze commands |
| Settings | 1920x1080 windowed, resolution scale 100, texture, shadow, AO and VFX quality 4, DLSS off, **VSync off for the run** (restored to on afterwards), no frame cap. Window behind other windows (the harness never takes focus) |
| Route per rep | start in Harrogath (`cheat goto 109`), warp to the spot, 8 s load window, 4 s settle, 30 s hold standing still, warp back to Harrogath, 8 s teardown window |
| Repetitions | 3 per spot per size, interleaved control, candidate, fixture. 1x and 4x were separate game sessions. Warm and cold loads are not separated: rep 1 of each spot was its first load in the session, and reps 2-3 may hit caches |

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
  the cached keys under `/pd2r25d/wallsprite/`.
- **Atlases:** counted from the overlay. The probe finds no texture cache.
- The ETW session stopped before the probes ran, so their cost is not in the frame times. Nothing logs inside the game.

## Results

Frame-time columns use only reps in the ~70 fps regime (p50 above 10 ms). Each cell gives the median, then the
min-max range over those reps when n is above 1. "Max frame, all reps" is the single longest hold frame over all 3 reps,
whatever the regime. Load, teardown, RAM and VRAM are the median over all 3 reps.

| Spot | n (valid / 3) | p50 ms | p95 ms | p99 ms | Max frame, all reps (rep, regime) | Load stall ms | Teardown stall ms | RAM MB | VRAM MB |
|---|---|---|---|---|---|---|---|---|---|
| 145 control, 1x session | 3 | 14.46 (14.26-14.93) | 15.88 (15.61-16.70) | 16.84 (16.37-17.52) | 27.6 (r1, ~70) | 35.2 | 32.2 | 3851 | 6425 |
| **170 at 1x** | 3 | **13.27 (13.23-13.37)** | **14.38 (14.36-14.57)** | **14.94 (14.79-15.32)** | 30.9 (r2, ~70) | 32.9 | 22.6 | 3744 | 6425 |
| 108 fixture, 1x session | 3 | 14.79 (14.58-14.90) | 16.39 (16.01-16.94) | 17.19 (16.59-18.54) | 68.1 (r1, ~70) | 141.5 | 62.7 | 3759 | 6419 |
| 145 control, 4x session | 2 (r1, r2) | 14.91 / 14.44 | 50.73 / 15.72 | 52.91 / 16.53 | 64.8 (r3, uncapped) | 49.7 | 22.6 | 3717 | 6928 |
| **170 at 4x** | **1 (r2)** | **13.31** | **14.41** | **15.15** | **173.3 (r1, uncapped)**; 101.1 (r3, uncapped) | 29.0 | 28.5 | 3734 | 6928 |
| 108 fixture, 4x session | 3 | 14.53 (14.39-14.77) | 16.23 (15.74-16.77) | 17.08 (16.42-18.00) | 76.0 (r2, ~70) | 92.9 | 80.0 | 3846 | 7049 |

- **4x control:** rep 1 ran with the game's GPU at 91% (p95 50.73 ms) and rep 2 was normal, so its two values are listed
  rather than averaged. Rep 3 was uncapped (p50 5.25 ms).
- **4x candidate:** reps 1 and 3 were uncapped (p50 2.73 and 2.70 ms, p95 3.28 and 13.58 ms). Their 173 ms and 101 ms
  frames are the only hold frames above 76 ms in the whole run.
- **Models and atlases:** 25 overlay models (all present in the ModelAsset cache at level 170, of 1395 entries; the
  control holds 1526, the fixture 1098). There are 8 texture files: 3 albedo atlases plus 5 shared black and flat maps.
  The `model_lod_desc.bin` merge keeps D2R's 14312 entries and adds 25. Texture bytes are 6.7 MB at 1x and 46.7 MB at
  4x: each of the 3 atlases is 16 times larger, +40 MB in all.
- **1x overlay models:** the 1x run's key filter was wrong (it looked for `pd2r25d`). A read at level 170 right after the
  run found 1395 ModelAsset keys, 25 of them overlay models, the same as at 4x.
- **VRAM** is the game's whole dedicated GPU memory and grows over a session. Each spot reads about the same value
  within a rep, so a per-scene delta cannot be separated at this resolution. The 4x session sat about 0.5 GB higher than
  the 1x session at every spot, the control included. That is session-level drift, larger than the 40 MB atlas growth,
  so this run cannot attribute it to 4x.

## Frame-rate regimes

With VSync off, the background window ran at about 70 fps (13-15 ms) most of the time, with the GPU at 12-30%: a limit
outside the scene. All 9 reps of the 1x session stayed in that regime. In the 4x session three reps switched to an
uncapped regime (2.7-5 ms, up to 370 fps): control rep 3 and candidate reps 1 and 3. Two other reps ran with the GPU busy
(91-95%): control rep 1, where frame time rose, and fixture rep 3, where it did not. These are external-load changes, not
spot changes, so the frame-time columns compare only the ~70 fps reps. Because of that ceiling, a render-cost regression
smaller than the headroom could hide, and a candidate that reads faster than the control is not proven faster.

## Acceptance limits (from these measurements)

| Metric | Limit | 1x | 4x |
|---|---|---|---|
| Frame time p50 and p95, matched regime, n ≥ 3 | ≤ control +10% (investigation trigger) | pass, n=3 (no rep above the control's range) | **insufficient** (n=1) |
| p99 frame time | ≤ fixture p99 (17.2 ms at ~70 fps) | pass (14.9) | insufficient (15.2, n=1) |
| Max hold frame, all reps | ≤ fixture max (76 ms) | pass (30.9) | **open** (173 and 101 ms, both uncapped reps) |
| Load stall (warp in) | ≤ fixture median (93-142 ms) | pass (32.9) | pass (29.0) |
| Teardown stall (warp out) | ≤ fixture median (63-80 ms) | pass (22.6) | pass (28.5) |
| RAM (working set) | ≤ control +10% | pass (-3%) | pass (+1%) |
| VRAM | ≤ control +10% in the same session | pass (equal) | pass (equal) |
| Overlay models cached | = manifest (25) | pass | pass |

## Left for #2331

- 4x frame time needs at least 3 reps in one regime. Fix the regime first: put the window in front (needs a person at
  the PC) or set an explicit frame cap below the uncapped rate.
- The 4x max-frame item: re-run with a per-frame timeline around the hold start, to see whether the hitch is the first
  sight of the 16x atlases. Separate the cold first load from the warm reps.
- A per-scene VRAM delta needs a fresh session per spot. This run used one session for all three spots.

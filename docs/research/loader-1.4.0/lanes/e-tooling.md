# Lane E: tooling and distribution (loader 1.4.0-beta audit)

Request ID: loader140-E. Status: done (static + offline checks). Audit only: no fixes, nothing committed.
Engine and loader facts from this lane: toolkit `knowledge/loader-1.4.0.md` (new file, same branch).
Change IDs refer to [change-index.md](../change-index.md) (`CI-SDK-nn`, `CI-LOG-nn`). Lane A2's binary file was still a
skeleton when this was written: items that need it are tagged **A2-pending**.

Revisions read: d2rAI-toolkit `research/loader-1.4.0-audit` (= `main` 1c5ae85), pd2-resurrected `next` worktree (toolkit
pin 1c5ae85), d2r-tools `main` ac4b552b, d2r-test-harness `plugins-read-virtual-input` 0c810a6 (= `main`),
resurrected-launcher `main` d60f43d, pd2r-lootfilter `main` 5b34dec, resurrected-web (docs branch).

## Scope

In scope: toolkit (`modkit/`, `knowledge/`, `shared/plugin-common`, `plugin-template/`, SDK pin, `testing/`, `tools/`,
`release/`, `downloader/`, docs, skills), d2r-test-harness, PD2R build/install/release/CI, d2r-tools build/release
scripts, resurrected-launcher, pd2r-lootfilter, resurrected-web (copy only).

Out of scope (no PD2R install or launch code): project-web (docs, no loader hits), other mods' repositories, loose log
folders, reference/notes repositories, and the repositories with no PD2R or loader hits. d2rb is an empty folder.

## Key facts (seen)

| # | Fact | Evidence |
|---|---|---|
| F1 | Target `D2RLoader.exe` / `D2RCore.dll` version strings are `1.4.0-beta` (File and Product), fixed 1,4,0,0; baseline `1.3.1-beta`, fixed 1,3,1,0 | `VersionInfo` of both files in both installs |
| F2 | `D2RLoader.exe` PE stamp: baseline and slots `0x6ab3782c`, target `0x6b0f6e7a` (SizeOfImage 0x5643000 -> 0x64a5000). `D2RCore.dll` `0x6ab37824` -> `0x6b0f6e5b` | header read (scratch `pestamp.py`) |
| F3 | On 1.4.0 every toolkit-based plugin logs image **`0x69a774a9`** at `context->exeBase`: `image 0x69a774a9 (expects 0x6ab3782c, MISMATCH: engine parts off ...)`. On 1.3.1: `image 0x6ab3782c (expects 0x6ab3782c, match)` | target mod plugin logs (core-rules, core-ui, core-events, settings-host), baseline core-rules log |
| F4 | Shared signatures on image 0x69a774a9: `361/367 ... (0 from the build cache)`; missing `PoisonApply`, `PoisonApplyHook`, `SpawnCheatKey`, `PathSetTargetXY`; cache-only `DamageTypeStepSlot`, `RecordOffsets` | target core-ui / core-events / settings-host logs |
| F5 | 1.4.0 loaded ABI 4 DLLs (installed PD2R plugins carry RCDATA 1001 = `04 00 00 00`) | target loader log `[PLUGIN] ... 0.3.1 ... [mod]`; scratch `rc1001.py` |
| F6 | 1.4.0 loader log is a phased tree (`[STARTUP] ┌ Phase 5: Mod`, `├ [PLUGIN]`, `├ [ERROR] <name> [mod] — Plugin could not be loaded`, `└ [DONE] 14 plugins loaded; 3 plugins failed; ...`). The only 1.4.0 run on record stops in Phase 11 (GameGraphics) and has no `D2R startup complete.` line; its monitor report says `unexpected process exit`, exit code `0xCFFFFFFF` | target `d2rloader.log`, `d2r-monitor-crash-report (pid-...8608-...).log` |
| F7 | 1.4.0 config adds `[d2rloader.advanced] ask_before_mod_extensions = true` ("asks again when those files change"; "the global folders above never ask") and `trusted_mods`; no 1.3.1 key removed; `default_mod`, `launch_arguments`, `d2rcore.player.always_enable_rotw_legacy_graphics_keybind` keep their names | target vs slot config, key-by-key compare |
| F8 | Three mod companion plugins refuse 1.4.0 by their own D2RCore/signature checks ("unsupported D2RCore PE fingerprint; requires the qualified 1.3.1-beta build", "signature or D2RCore verification failed", "hooks could not be committed") | target mod plugin logs (lane C/B1 own them) |
| F9 | Every slot testing config syncs from the target install (`install_dir` = target, "slot 1: only read"); `exclude` skips plugins, crashes, logs, not `d2rloader/data` nor the root loader files | `modkit-testing*.toml` in the slots folder |

## Offline checks

| Check | Command (scratch dir `E`, read-only on installs) | Result |
|---|---|---|
| Toolkit unit tests, as is | `py -3 -m unittest discover tests` in the toolkit worktree | **Ran 1151, OK (skipped 20)**, 161 s. Tracked files unchanged |
| Template vs SDK pin `03a5af9` (git archive to scratch) | `cmake -S plugin-template -B E/build-pin -A x64 -DMODKIT_TOOLKIT_DIR=<toolkit> -DMODKIT_SDK_DIR=E/sdk-pin -DMODKIT_BUILD_TESTS=ON` + `cmake --build ... --config Release` | Builds, 0 `warning C*` (only MSB8029 "intermediate dir under Temp"), `mod-core.dll` 268,800 B, `skill_router_test` 0 failures, RCDATA 1001 = `04 00 00 00` |
| Template vs upstream `27491ca` (ABI 5) | same with `-DMODKIT_SDK_DIR=E/sdk-head` | Builds unchanged, 0 compiler warnings, tests pass, RCDATA 1001 = **`05 00 00 00`**. `D2RL_SDK_VERSION` is still `"0.4.0"` in both |
| Loader/image detection (`release/stage.py pe_timestamp`, `check_game_image`; `testing/image_bytes.pe_stamp`) | scratch `detect.py` | target `0x6b0f6e7a`, baseline `0x6ab3782c`. `check_game_image` with `0x6ab3782c`: target **REFUSED**, baseline pass. With the real 1.4.0 image stamp `0x69a774a9`: **REFUSED on both** (the check reads the file stamp) |
| Startup wait (`testing_config` `startup_line = "D2R startup complete."`) on copied logs | `detect.py` | baseline present, target absent (F6: that run never finished starting, so not conclusive) |
| `lod_checks.assert_plugin_loaded` load-line regex on copied 1.4.0 plugin logs | `detect.py` | matches core-rules, core-ui, core-events (core-maps.log with prefix), settings-host; a plugin that refused to load has no line (correct) |
| Downloader `LoaderVersionMatches` | static read `paths.cpp:207-226` + its own test `core_tests.cpp:352` | `1.4.0-beta` vs required `1.3.1-beta` -> no match (numeric 1.4.0 != 1.3.1) |
| Launcher readiness | static read `readiness.rs:20,123-128` with F1's ProductVersion | `1.4.0-beta` not in `["1.3.1-beta"]` -> `LoaderUnsupported` |

Not run: downloader C++ tests (constants only, no 1.4.0 data), signature scan of the 1.4.0 image (`D2RLoader.exe`
stores its sections empty: needs a memory dump of a running 1.4.0 game, lane R), `check_public.py` on the repo
(results below).

## Inventory and compatibility

Classification vocabulary from the audit brief. "Static" = code read only.

| Component | 1.3.1 / ABI 4 assumption (file:line) | 1.4.0 change | Class | Evidence / confidence |
|---|---|---|---|---|
| `shared/plugin-common` build guard + fixed RVAs | `build_guard.h:28` `ExpectedImage = rva::ImageStamp`; `rvas_93847.h:1,32` `0x6ab3782c`; `sig/cache_6ab3782c.inc` | image 0x69a774a9 (A2-pending: what image it is) | **confirmed broken** (fixed-RVA parts off by design) | F3, F4; high |
| `shared/plugin-common` signature scanner (`sig.cpp` `Resolve`, `d2r.cpp:47-75` `Bind`) | cache by stamp, else scan | scan path runs, 361/367 | **partially functional** | F4; high for "found", none for behaviour |
| `shared/plugin-common` env guard (`env_guard.cpp:39` `\d2rloader\plugins\`), crash guard (`crash_guard.h:198`, stamp read at run time), log | plugin folder layout, `D2RLoaderGetPluginInfo` export | same folder layout (CI-SDK-08 text), same plugin log format | at risk (static, no runtime proof) | logs show env lines written; medium |
| `plugin-template/` | `CMakeLists.txt:1`, `README.md:7`, `src/plugin.cpp:4,67`, `src/plugin.rc:6`; `hook_example.cpp` RVA | builds at pin and at ABI 5 | at risk (build verified; runtime not) | offline build; high for build |
| SDK pin `third_party/PluginSDK` `03a5af9` | ABI 4, SDK "0.4.0" | ABI 4 accepted by 1.4.0 (CI-SDK-24 changelog 2..5) | at risk: works on both loaders; ABI 5 features unreachable | F5; high |
| `testing/` slot sync (`game_slots.py:483-560` `copy_install`, `:688` loader copy) | target is the 1.3.1 source of slot files | target is 1.4.0; no version check anywhere in slot tools | **confirmed broken** as a control setup (static, deterministic) | F9, grep: no version/stamp logic in `game_slots.py`, `slot_install.py`; high |
| `testing/` start and loader config (`game_ctl.py:758-790` `start`, `game_slots.py:649` `set_loader_value`, `release_install.py:394-396`) | writes `default_mod`, `launch_arguments`; waits for `startup_line` | trust prompt (CI-SDK-08, CI-SDK-10); log format (CI-LOG-13) | at risk (likely broken on a 1.4.0 slot with mod plugins) | F6, F7; medium |
| `testing/` log readers (`check_helpers.py:106-150` plugin log paths, `lod_checks.py:46-67`) | plugin's own load line | unchanged plugin log format and folders | partially functional (regex verified on 1.4.0 logs) | detect.py; high for parsing |
| `testing/` crash files (`game_ctl.py:734-741`, `example_checks.py:76-79` `no-new-crash-files`, `game_checks.py:281`) | any new file in `d2rloader/crashes` is a crash | live `d2r-monitor-crash-report` per session (CI-LOG-13) | at risk (false failures likely) | F6; medium |
| `testing/` image tools (`unit_probe.py:31` `IMAGE_STAMP = 0x6ab3782c`, `image_bytes.py:5`) | 93847 image | new image | confirmed broken for 1.4.0 images (fixed constant) | static; high |
| `testing/` cheat-driven checks (`warps.py`, spawn/cheat helpers) | 1.3.1 cheat parser | stricter checks (CI-LOG-12) | untested-blocked (lane R) | changelog only |
| `tools/dump_image.py` | dumps `mods[0]` of `D2RLoader.exe`, names the file by its stamp (`:1-16,76-94`) | image no longer equals the exe's own stamp | at risk (does `mods[0]` hold the 0x69a774a9 image?) | F2/F3; medium, A2-pending |
| `tools/make_signatures.py`, Ghidra scripts, `shared/classic_import/gen_109d_monster_ai.py:48` | 93847 dump `0x6ab3782c` | new image needs a new dump and cache | at risk | static |
| `knowledge/crash-triage.md:4,13,46,119` | report names, D2RCore trampolines | new monitor report; game base still 0x140000000 | partially functional (doc gap) | F6 |
| `release/stage.py:66-77` `check_game_image`, `release_config.py:39`, `release.example.toml:18`, `docs/release.md:790`, `package_release.py:276` | "PE TimeDateStamp of D2RLoader.exe (the image plugins check)" | file stamp != image stamp | **confirmed broken** | detect.py; high |
| `release/` catalog (`package_release.py:339,415,1104-1142`, `stage.py` `loader_from_game`) | `loader_versions` list + sha256 `loader_builds` | none needed in code; data must list 1.4.0-beta | verified compatible for the schema logic (unit tests); the data is the issue | tests OK; high |
| `downloader/` (`config/downloader_config.h:48` `DL_LOADER_VERSION "1.3.1-beta"`, `src/core/paths.cpp:207-226`, `src/win/app.cpp:274-322`) | one exact loader version; never installs the loader; links d2rloader.net | 1.4.0-beta -> warning line `!D2RLoader 1.4.0-beta found, ... uses version 1.3.1-beta.` | at risk (warns; one version only). PD2R ships no downloader yet (`release.toml:2`) | static + its tests; high |
| `downloader/` `d2r.imageTimestamp` (`manifest.h:37` "of the unpacked image in memory, not the file") | parsed, never checked | n/a | verified compatible (unused) | grep |
| `modkit/install.py:1-9,101,127` | writes `metadata.json`, mod-local `d2rloader.toml`, mod-scoped DLLs; refuses while the game runs | every install changes the mod extension hash -> re-prompt (CI-SDK-08); mod files locked while running | at risk | CI-SDK-08 text; medium |
| `modkit/saves.py`, `testing/save_edit.py` | extended save `0x44520005` | `0x44520006`, one-way (CI-LOG-02) | handed to lane D | |
| `modkit` tables/strings (`modkit/strings.py`, namespace rule `install.py:26-40`) | loader compiles `.txt` itself | string numbering (CI-SDK-13) | handed to lane B3 | |
| docs, knowledge, skills | see E-09 list | invalidated statements | at risk (wrong guidance) | static |
| d2r-test-harness | SDK pin `717f727` (ABI 4, `version.h:10`); global plugin folder (`README.md:28,36`); USER32 import scan of `exeBase` and `D2RCore.dll` (`plugin.cpp:238-265`); D2RCore console export by ordinal (`plugin.cpp:483`); crash guard stamp read at run time | global plugins never prompt (F7); D2RCore changed (CI-LOG-01) | at risk (no static break found) | static; medium |
| PD2R `release.toml:11-16,31,47` | `image_timestamp = "0x6ab3782c"`, `[d2rloader] version = "1.3.1-beta"`, `loader_from_game = true`, `loader_versions = ["1.3.1-beta"]` | staging on a 1.4.0 `--game` refuses (E-01); manifest admits only 1.3.1 | **confirmed broken** for a 1.4.0 release | detect.py; high |
| PD2R `tools/install.ps1:12,55-73`, `release_rehearsal.py:10,26` | mod-scoped plugins, global-scope cleanup | trust prompt on each changed DLL set | at risk | static |
| PD2R CI (`.github/workflows/*.yml`, `tools/ci_toolkit.ps1:34`) | builds against the toolkit pin; never runs the game | none | verified compatible (build step: template built at both SDKs) | offline build; medium (PD2R plugins themselves not built here) |
| PD2R `companions/manifest.json` | 1.3.1-built companions | three refuse 1.4.0 (F8) | handed to lane C/B1 | F8 |
| d2r-tools `tools/build.ps1`, `tools/release.ps1`, `release/suite.json:4` (`"d2rloader": "1.3.1"`), `.github/workflows/{ci,release}.yml`; SDK pin `717f727` (SDK 0.3.0); cartographer tools `--stamp 0x6ab3782c` default | 1.3.1 label, ABI 4 | no code gate; label only | at risk (label stale; plugins: lane C) | static |
| resurrected-launcher `src-tauri/src/game/readiness.rs:20,123-140`, `launch.rs:49-50` (`D2RLoader.exe -mod <folder>`), manifest `compatibility.*` | exact ProductVersion in `loader_versions`, sha256 pins | `1.4.0-beta` not listed by any PD2R manifest | **confirmed broken** for players on 1.4.0 until a release lists it (no code change needed); `-mod` start may meet the trust prompt (at risk) | F1 + static; high |
| pd2r-lootfilter | only `mods\<mod>\d2rloader\config\filter\` | none | at risk (no loader dependency found; not run) | static |
| resurrected-web | "requires 1.3.1-beta" copy | stale copy | at risk (docs) | static |

## Findings

| ID | Severity | Confidence | Files / symbols | Root cause | Impact | Fix (required) / modernization (optional) |
|---|---|---|---|---|---|---|
| E-01 | High | High | toolkit `release/stage.py:66-77` `check_game_image`, `release_config.py:39`, `release.example.toml:18`, `docs/release.md:515,790`; PD2R `release.toml:13` | 1.4.0 no longer runs the game image under `D2RLoader.exe`'s own PE stamp (F2 vs F3; A2-pending, CI-LOG-13 "D2R 3.4 support") | CI/release: a PD2R release staged with `--game` = a 1.4.0 install is refused, and no `image_timestamp` value can pass and also mean the image plugins check | Required: compare against the in-memory stamp (from a plugin load line or a dump) or drop the file check; fix the config comment and docs. Mark `image_timestamp` build-specific |
| E-02 | High | High | `shared/plugin-common/src/build_guard.h:28`, `rvas_93847.h`, `sig/cache_6ab3782c.inc`, `signatures.h` (4 unresolved entries, 2 cache-only) | new game image 0x69a774a9 (A2-pending) | player: every fixed-RVA part of every toolkit-based plugin stays off on 1.4.0 (seen); developer: 4 signatures need new patterns | Required: dump the 1.4.0 image, re-find RVAs, add `rvas_<build>.h` and a cache for the new stamp, fix the 4 patterns, re-verify the 361 by behaviour. Consumer plugin impact: lanes B1/B2/C |
| E-03 | High | High | `testing/game_slots.py:483-560,688`; slot configs `install_dir` (target), `exclude` | target install moved to 1.4.0 while slots are the 1.3.1 control; slot tools have no loader version or stamp check | test infra: any `game_slots.py setup`/sync copies 1.4.0 `D2RLoader.exe`, `D2RCore.dll`, `d2rloader.mpq` and `d2rloader/data` into slots and re-copies `D2RLoader-sN.exe`, silently ending the control; the slot keeps its 1.3.1-schema config (no `trusted_mods`) | Required now (process): no slot sync during the audit; then pin the slot loader source (baseline copy or a stored 1.3.1/1.4.0 loader set) and refuse a sync that changes the loader version unless asked |
| E-04 | High | Medium | `testing/game_ctl.py:758-790` `start`; `game_slots.py:649,691`, `slot_install.py:40`, `release_install.py:394-396`; `modkit/install.py`; PD2R `tools/install.ps1` | mod trust gate (CI-SDK-08, CI-SDK-10); every rebuild changes the extension hash | test infra: an unattended slot start with mod plugins likely stops at a prompt; `start` times out waiting for the startup line | Required for 1.4.0 slots: write `trusted_mods = ["<mod folder>"]` (or `ask_before_mod_extensions = false`) in the slot's own loader config at setup; never in a player release |
| E-05 | Medium | Medium | `testing/testing_config.py:71`, `testing.example.toml:49` `startup_line`; `game_ctl.py:777` | log rework (CI-LOG-13, F6) | test infra: start may never see `D2R startup complete.` | Required if R shows the line is gone: match the 1.4.0 end-of-startup line, or accept either |
| E-06 | High | High | resurrected-launcher `readiness.rs:123-128`; PD2R `release.toml:16,31,47` | loader version string changed (F1) | player: the launcher reports `LoaderUnsupported` for every 1.4.0 player of every current PD2R release | Required: a PD2R release whose manifest lists `1.4.0-beta` in `loader_versions` with `loader_builds` sha256 pins, staged from a 1.4.0 game (blocked by E-01 and by plugin readiness, E-02). No launcher code change. Optional: fixtures with 1.4.0-beta |
| E-07 | Medium | High | `testing/example_checks.py:76-79`, `game_ctl.py:734-741`, `game_checks.py:281`; `knowledge/crash-triage.md:13` | independent crash reporter (CI-LOG-13): a live `d2r-monitor-crash-report (pid-...)` per session, removed only on a clean exit | test infra: `no-new-crash-files` likely fails on every 1.4.0 run started after `crash_before`; triage doc misses the new report kind | Required: ignore `d2r-monitor-crash-report*` while the game runs, count it only when it survives the session; document it |
| E-08 | Medium | High | toolkit `third_party/PluginSDK` `03a5af9`; d2r-tools and harness `717f727` | ABI 5 (CI-SDK-24) | developer: no break today (1.4.0 loads ABI 4, F5); ABI 5 features (`decideAura`, prime evil mark) unreachable; an ABI 5 rebuild is expected to be refused by 1.3.1 slots (H) | Optional: bump the pin to `27491ca` only once slots and players are on 1.4.0 (the template needs no source change); keep one pin across toolkit, d2r-tools and harness; consider `tools/shader_pack.py` (CI-SDK-13) as an upstream tool, not a copy |
| E-09 | Low | High | toolkit `CLAUDE.md:5-6`; `README.md:339,397,407`; `knowledge/README.md:4,22,36`; `knowledge/d2r-93847-addresses.md:3` ("A game install of 3.4.0 (build 95032) runs under the loader on this same 3.3 image" is false on 1.4.0); `knowledge/d2rloader-capabilities.md:1,4,10,18,55,81,82,129,147`; `knowledge/d2rloader.md:3,22,48-49,105-108,194,228-230` ("Loader gaps" are 1.3.1 observations); `knowledge/engine-re.md:16,99`; `knowledge/crash-triage.md:4`; `knowledge/saves.md:18,132-138,187-188`; `knowledge/charged-items.md:3,90,102`; `knowledge/debugging.md:3,39,64`; `knowledge/tables.md:5,227`; `knowledge/porting-classic-mods.md:173`; `knowledge/new-game-systems.md:9`; `knowledge/classic-109d-engine.md:9`; `docs/runtime-qualification.md:12,75`; `plugin-template/README.md:7,251`, `CMakeLists.txt:1`, `src/plugin.cpp:4`; `shared/plugin-common/README.md:6`, `src/build_guard.h:5-7`; `templates/README-player.md:14`; `.github/ISSUE_TEMPLATE/bug_report.yml:55`; `tools/dump_image.py:8`; PD2R README `:17,:36`; resurrected-web copy | loader 1.4.0 release | developer: wrong guidance (biggest: d2r-93847-addresses.md:3 and the image-equals-exe-stamp statements) | Required for d2r-93847-addresses.md:3 and stage/release docs; the rest optional, after R confirms which 1.3.1 gaps 1.4.0 closed |
| E-10 | Medium | Medium | `tools/dump_image.py:74-94`, `testing/unit_probe.py:31`, `testing/image_bytes.py`, `tools/make_signatures.py`, `shared/classic_import/gen_109d_monster_ai.py:48`; d2r-tools cartographer tools `--stamp` default | new image; image no longer the exe's own stamp (A2-pending) | developer: RE and probe tools target the 93847 image; the dump may name the file after the wrong stamp if `mods[0]` is not the game image | Required: R runs `dump_image.py` once on a 1.4.0 slot and records base, size, stamp; then new constants |
| E-11 | Low | High | `downloader/config/downloader_config.h:48`, `src/core/paths.cpp:207-226` | loader version string (F1) | player (future downloader users): warning on 1.4.0; one version per release | Optional: accept the catalog's `loader_versions` list; PD2R does not ship the downloader today |
| E-12 | Low | Medium | `modkit/install.py`, PD2R `tools/install.ps1`, toolkit install-while-running notes | mod extension files are opened and locked by D2RCore at start (CI-SDK-08); plugin logs held open (CI-LOG-13) | developer: installs into a running game fail (already refused by `modkit install`; `install.ps1` path unverified) | Optional: same refusal in `install.ps1`; R confirms |

## Runtime requests for lane R

1. On the 1.4.0 slot, first start with PD2R mod plugins and the slot's own (1.3.1-schema) config: does a trust prompt
   appear, and does `game_ctl.start` time out? Then with `trusted_mods = ["<mod folder>"]` in the slot config (E-04).
2. Copy the full `d2rloader.log` of a 1.4.0 start that reaches the main menu: is `D2R startup complete.` present, and
   what is the last startup line (E-05)?
3. During a running 1.4.0 session, list `d2rloader/crashes`: is a `d2r-monitor-crash-report` present, and is it gone
   after a clean exit (E-07)? Run the `no-new-crash-files` smoke check once.
4. Run `tools/dump_image.py` on the 1.4.0 slot: record pid, base, SizeOfImage, stamp of `mods[0]`; is it 0x69a774a9 (E-10, E-02)?
5. Does the renamed `D2RLoader-sN.exe` (and the owner-named link) start under 1.4.0 ("D2RCore.dll identity and build
   verification")?
6. Load one ABI 5 build of the template (scratch build `build-head`, `mod-core.dll`) on the 1.3.1 control slot (expect
   refusal) and on the 1.4.0 slot (expect load); and the ABI 4 build on both (E-08).
7. Test harness on 1.4.0: plugin log "N import entries swapped", console command through the D2RCore export, one
   key/mouse round trip (global folder, so no prompt expected).
8. One `cheat`/spawn command used by the toolkit checks on 1.4.0 (CI-LOG-12).
9. Install into the running 1.4.0 slot with PD2R `tools/install.ps1`: does replacing a mod DLL fail (E-12)?

## Open questions

- Q-E1 (A2): what image is 0x69a774a9 (3.4 code, or a rebuilt 3.3 image)? Is it mapped as the process main module?
- Q-E2: does 1.4.0 still print `D2R startup complete.`?
- Q-E3: should slots stay a 1.3.1 control until the audit ends? Who owns the slot loader source (E-03)?
- Q-E4: owner decision: release PD2R for 1.4.0 only, or list both `1.3.1-beta` and `1.4.0-beta` in `loader_versions`
  (needs plugins that work on both images, and the save format change CI-LOG-02 makes going back impossible)?

## check_public

See the reply to the orchestrator: `tools/check_public.py` run on a copy of the two new files.

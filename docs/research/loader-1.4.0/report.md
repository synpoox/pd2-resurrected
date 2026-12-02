# D2RLoader 1.4.0-beta compatibility audit: consolidated report

Evidence lives in:
- [matrix.md](matrix.md), [findings.md](findings.md) and [lanes/](lanes/);
- [change-index.md](change-index.md);
- [remediation-classes.md](remediation-classes.md) and [upstream-requests.md](upstream-requests.md).

Revisions: pd2-resurrected `next` 562385d9, toolkit 1c5ae85, d2r-tools ac4b552b.

Environment:

| Role | Loader | Game | Plugins |
|---|---|---|---|
| Target | 1.4.0-beta | D2R 3.4.95032 | Slot5, audited build, 17 plugins |
| Control | 1.3.1-beta | same game build | Slot4 |

## 0 Summary

What was verified at runtime:
- Lane R ran the audited PD2R build with all 17 plugins on 1.4.0 in a test slot, using keys only.
- The loader starts in 7.3 s and is stable for 5 minutes at the menu. The trust line works. The integrity watcher does not stop the plugin set.
- Mod data, tables, strings, the mod config, and character load and save all work.
- A Hell town is stable once three core-events parts are put on the off list. The panels opened by keys match 1.3.1.
- An ABI 4 plugin reaches the new 1.4.0 services, and both loaders run the same game build.

What does not work:
- The plugins' image guard keys on the 1.3.1 loader stamp (RC-01, confirmed at runtime), so most PD2R engine parts are off:
- core-events: 29 parts;
- core-rules: 13 parts, and boss aura fails closed;
- core-ui: 7 parts, and lock failed;
- settings-host: off.
- The parts that stay on call fixed addresses with a zero base. Joining a game faults at 0x34b440 two seconds in (RC-02, confirmed).
- Saves move one way. One 1.4.0 session hides the character from 1.3.1. A 1.4.0-saved shared stash blocks every character of that save folder on 1.3.1 until it is restored (RC-24, confirmed). The loader's backup holds the v5 originals.
- Closing a game with plugins exits with 0xC0000409 (R2-EXIT-1). Phase R3: not a PD2R plugin; the fault sits in the third-party companions.
- Three companions refuse to load. Left Click Auras and Controller QOL lose most features. Cast Triggers is inert (pre-existing).

Not yet tested at runtime (the harness does not work on 1.4.0, R-BLOCK-2):
- stash tab count, cube, custom pages, tooltips, settings rows and status commands;
- fights, leaving town and TCP/IP;
- the 165 hook sites that only a guard-accepting build would install.

Counts (165 matrix rows): verified compatible 14, confirmed broken 36, partially functional 7, at risk 92, unresolved 1, superseded 2, untested-blocked 13.

Owner policy (2026-12-02): PD2R is in alpha, promises no compatibility between loader versions or its own versions, and targets one loader version only.

Recommendation under that policy (lane M, revision M3, after the third review):
- A clean, gated cutover. The current release line is the last for 1.3.1. The next loader-relevant release is for 1.4.0 only, built at ABI 5.
- Keep developing and releasing content on 1.3.1 until the cutover merge.
- Do not cut over before the gate passes: a diagnostic build with the engine parts on, a harness that works on 1.4.0, and a paired sweep of every save-writing rule.
- One-way saves are a release-note line, not a blocker.

Details: [migration-options.md](migration-options.md), [epic.md](epic.md).

## 1 Inventory

| Area | Components | Source |
|---|---|---|
| PD2R plugins | core-events (34 parts + 4 wired), core-rules (14 parts, 63 rules), core-ui (15), settings-host (1), placements (data), common (headers), tests (34) | [b1](lanes/b1-plugins.md), [b2](lanes/b2-core-rules.md) |
| PD2R data | tables, strings, assets, layouts, mod config, install.ps1, release.toml, companions manifest | [b3](lanes/b3-data.md) |
| d2r-tools | 11 plugins (8 released, 2 unreleased, 1 WIP) | [c](lanes/c-companions.md) |
| Third-party | 11 companions pinned by sha256 (3 at ABI 3, 1 at ABI 2) | [c2](lanes/c2-third-party-companions.md) |
| Saves and MP | character v5/v6, shared stash, pages, backups, TCP/IP, Shared set | [d](lanes/d-saves-mp.md) |
| Tooling | plugin-common, SDK pins (03a5af9 / 717f727), slots, harness, release, launcher, downloader, CI | [e](lanes/e-tooling.md) |

Dependency graph:
- D2RLoader starts D2RCore (watcher, trust, rewritten code, crash monitor).
- D2RCore loads:
- global plugins: d2r-tools, built on SDK 717f727;
- mod plugins: PD2R core-* on SDK 03a5af9 through plugin-common (build_guard, scanner, signature cache), and the 11 companions.
- core-ui and settings-host depend on core-events. The altar page depends on core-events' gate.
- The saves depend on the loader save format.
- The launcher depends on release.toml, which depends on toolkit stage.py.
- The harness and game_ctl depend on D2RCore's IAT and on the log format.

## 2 Change index

Detail: [change-index.md](change-index.md) and [a2](lanes/a2-binary.md).

| Change | Upstream ref | Affects |
|---|---|---|
| Image identity at exeBase (CI-BIN-04); same RSDS in both images | loader binary; #16 | build_guard, signature cache, stage.py, probes (RC-01, RC-41) |
| Rewritten game code, 8,511 ranges (CI-BIN-05) | loader binary; #16 | 12 sites kept off by guards, 165 unrun sites, bosses, lock, companions (RC-03..06, RC-23) |
| Integrity watcher (CI-BIN-02) | loader binary | harness, Stash Search, Item Roll Ranges (RC-40, RC-23) |
| Trust prompt (CI-BIN-03, CI-SDK-08/10) | bafb1b0, eeb7ba4; #19 | mod plugins, install (RC-22) |
| ABI 2-5 and the new services (CI-BIN-01, CI-SDK-19..24) | 720d237, a8bdb40, 28ab117, 45b0b44, f723a3f; #17 | pin, boss aura, StatService (RC-06, RC-13) |
| Client and server commands (CI-SDK-11/12) | 4f55227, fe8a8e3; #12, #13 | padlock, gold pool, map stack (RC-04, RC-08) |
| Custom pages and ownership (CI-SDK-15) | 41e0c62, f7528e0 | altar page, two-page load (RC-09) |
| Widgets and input listeners (CI-SDK-02) | 9b06f39 | core-ui setters, better-automap (RC-12, RC-31) |
| Rel32 (CI-SDK-01) | 717f727 | not RedirectCall (B2-08 overturned) |
| Save v6 (CI-LOG-02), TCP/IP version check (CI-LOG-03) | changelog | RC-24, RC-25 |
| Native options, rule fixes (CI-LOG-04/05), pools (CI-LOG-14) | changelog; #14, #6 | RC-11, RC-10, superseded companions |
| Log format and start line (CI-LOG-13) | changelog; #20 | game_ctl start (RC-41) |

## 3 Matrix summary

| Repository | VC | CB | PF | AR | Unres. | Sup. | UB |
|---|---|---|---|---|---|---|---|
| Loader and environment | 7 | 5 | 1 | 8 | 1 | 0 | 3 |
| PD2R data, config, release | 7 | 0 | 1 | 6 | 0 | 0 | 2 |
| PD2R plugins (events, rules, ui, host, placements) | 0 | 17 | 0 | 26 | 0 | 2 | 0 |
| Saves and MP | 0 | 2 | 0 | 13 | 0 | 0 | 2 |
| d2r-tools | 0 | 2 | 1 | 12 | 0 | 0 | 2 |
| Third-party companions | 0 | 5 | 1 | 6 | 0 | 0 | 0 |
| Toolkit, harness, launcher, CI | 0 | 5 | 3 | 21 | 0 | 0 | 4 |

Notable rows (all runtime R2 unless marked):
- Verified compatible:
- start with 17 plugins in the slot;
- the trusted_mods line and the watcher with the plugin set;
- ABI 4 load and the new service queries;
- tables, strings and the mod config keys;
- character load, panels by keys and the pause menu;
- the off-list stopgap.
- Confirmed broken:
- the guard on all four PD2R plugins;
- nativestats (join fault);
- bosses, lock, mercai and rathmalife;
- the v5/v6 rollback of the character and the stash;
- the close exit code;
- three refusing companions, Left Click Auras and Cast Triggers;
- the harness and start.
- At risk, high confidence: nativearea, ormusring, tabtips, split, affinity, the PathSetTargetXY call site, the launcher pin, and the personal stash clamp.
- Unresolved: the main-install start hang.

## 4 Evidence per regression

Kind of evidence: R2 = runtime on the audited build in Slot5; R1 = runtime in phase 1; log = the main install with an unidentified PD2R build; S = static.

| RC | Repository / symbols | Evidence | Reproduction | Expected vs actual | Severity, impact, conf. | Kind of cause |
|---|---|---|---|---|---|---|
| RC-01 | plugin-common `build_guard.h:28`, `sig/cache_6ab3782c.inc` | R2 | start Slot5 with plugins and read the four plugin logs | parts install vs "MISMATCH: engine parts off" and 361/367 with none from cache | Critical; most PD2R systems absent; high | newly exposed (the guard was keyed on a loader stamp) |
| RC-02 | core-events nativestats (also nativearea, ormusring); core-ui `item_quantity.cpp:182`, `stack_split.cpp:226-242`, `cells.cpp:120`; core-rules `stash_stacks.cpp:173` | R2 (nativestats); S (others) | join a Hell town game (R2-JOIN-A); off-list three parts (R2-JOIN-B) | play vs an access violation at 0x34b440 after 2 s, no save; stable with the off list | Critical; crash on join; high | pre-existing defect, exposed by the loader |
| RC-03 | PoisonApply(Hook), SpawnCheatKey, PathSetTargetXY; RecordOffsets, DamageTypeStepSlot | R2 | plugin logs; dump at 0x342A50 | 367 vs 361; the callee is intact | High; rathmalife, mercai, wanderer, descdam; high | loader-induced |
| RC-04 | core-ui `inventory_lock.cpp:621` PlrMsgDispatch | R2 | plugin log; dump at 0x4F2FA0; inventory by key | lock vs FAILED (0 matches), `CC` padding, closed padlock icon | Medium; no padlock; high | loader-induced |
| RC-05 | core-events rathmalife, 0x4518C9 | R2 | plugin logs | install vs part off, signatures missing | High; shared poison life gone; high | loader-induced |
| RC-06 | core-rules boss_aura, umod 30 | R2 | plugin log | thunk vs "not a loader thunk", fails closed | High; stock boss auras; high | loader-induced |
| RC-07 | core-rules item event node hiding | S | needs DIAG | | High after RC-01; medium | at risk |
| RC-08 | `stash_gold_cap.cpp:56-116`, `map_events.cpp:496-499` | S | needs DIAG | | Medium; gold pool and map stacks; medium | intentional upstream change |
| RC-09 | core-events altar page, `ubers/parts.cpp:65-84` | R2 (part off) + S | V2-X3, needs H | page loads vs item removed or load stopped | High; item loss; medium | newly exposed conflict |
| RC-10 | core-events pool | R2 (part off) + S | V1-X7 after DIAG | 6 growths vs 2 doubled | Low; memory; medium | configuration overlap |
| RC-11 | mod config, `stash_gold_cap.cpp` | S | V2-X2 and the tooltip check, needs H | PD2 values vs native defaults | High (gold) / Medium; medium | intentional upstream change |
| RC-12 | core-ui render pass, widgets, B3-06 layouts | R2 (pause menu equal) + S | visual pass, needs H | | Medium; medium | intentional upstream change |
| RC-13/14 | SDK pins 03a5af9, 717f727 | R2 | ABI probes in Slot4 and Slot5 (R2-6) | ABI 5 refused on 1.3.1; ABI 4 gets the new services on 1.4.0 | High (process); high | intentional upstream change |
| RC-20 | mod `d2rloader.toml` | R2 + log | first 1.4.0 start in Slot5 (R2-4) | keys kept (slot) vs stripped (main install) | Low in the slot, Medium on the main install; high | intentional upstream change |
| RC-21 | `release.toml:13-47`, launcher `readiness.rs:123-128`, `stage.py:66-77` | S | launcher against a 1.4.0 install | accepted vs LoaderUnsupported | High; players blocked; high | configuration difference |
| RC-22 | trust dialog | R1, R2 | start without and with `trusted_mods` | prompt with Cancel default; no prompt with the line | Low for players; high | intentional upstream change |
| RC-23 | 11 companions | R2 | plugin logs (R2-1) | load vs 3 refuse, 2 degraded, Cast Triggers inert | High; parity losses; high | loader-induced; Cast Triggers pre-existing |
| RC-24 | saves, `mod.json` savepath | R2 | copy 1.4.0 saves into Slot4 and start 1.3.1 (R2-5) | v5 kept vs v6 written; character unlisted; "bad header" for every character with the v6 stash | Critical on rollback; high | intentional upstream change |
| RC-25 | TCP/IP | S | R2-8 blocked | cross-version play vs refused | Low now, High at MP; high | intentional upstream change |
| RC-30..32 | Cartographer LutUpload, better-auras, better-xp-bar, better-automap, suite.json | R1 (Cartographer), S | Slot11 menu run | hook vs refused | Medium; high / medium | loader-induced |
| RC-40/41 | `test-harness.dll` IAT patch; `game_ctl.py:758-790`, `testing_config.py:71` | R1, R2 | R-SMOKE-T2; any `start` | game runs vs stopped after 0.2 s; start times out | Critical for testing; high | loader-induced |
| R2-EXIT-1 (RC-23) | third-party companions: Bind And Summon, Buff HUD or Pyre Loot Filter, or a pair (phase R3) | R2 | close a 1.4.0 game with plugins | clean exit vs 0xC0000409 and a monitor report; saves complete | Medium; crash report on every close; high | companion unload fault; not isolated to one |

## 5 Recommended fixes

Detail: [remediation-classes.md](remediation-classes.md). Upstream status: [upstream-requests.md](upstream-requests.md). There are 20 tracker issues; nothing has been posted.

Config-only stopgap. This is no code change. It is a test-slot tool only: the off list has no loader check, so it would switch the same parts off on 1.3.1 (V3-08):
- Put `nativestats nativearea ormusring` in the mod's `d2rloader\config\core-maps-off.txt`. This was verified stable in town at runtime (R2-JOIN-B). Out of town it is untested.
- Set `item_percent_stat_fix = false` and the stash and gold keys in the mod toml (`loader_settings`).
- Set `trusted_mods` for test slots only.
- Add a player note: back up saves before the first 1.4.0 start, and know that the v5 copy sits in the loader backup folder.
- What it does not fix: the guard-off parts stay off, and saves still move one way.

Required remediation:
1. RC-24: one release-note line (saves move one way; owner policy); version-gated save tools.
2. RC-09: register the altar page outside the gate.
3. RC-02: fail closed when the base is 0, and use live entries instead of `.rva`. Build this now (#16 covers the long-term registry).
4. RC-40/41: a harness that does not patch D2RCore; accept "Startup complete in"; a supported stop. Build now; #20 is the upstream path.
5. RC-13: build at 27491ca as ABI 5 (single-loader policy). Re-pin when #17 tags the SDK.
6. RC-01: expect stamp 0x69a774a9 as a per-consumer value, keep fail-closed, add a D2RCore identity check before release (V3-02/03, owner decision 22); adopt #16's identity field later.
7. RC-03: a new PathSetTargetXY call-site pattern, the poison signatures, and RecordOffsets. Then a DIAG run over the 165 unrun sites.
8. R2-EXIT-1: isolate the companion (one or two more starts), then keep it with a note, drop it or report it to its author.
9. RC-04/05/06: redo the padlock, poison and boss aura on 1.4.0 code. Boss aura uses ABI 5 `decideAura` directly.
10. RC-20, RC-11: pin the keys through `loader_settings` / `required_settings`. Q7 asks upstream to document config sync.
11. RC-23: track each author; decide each manifest entry (#16, #12, #6).
12. RC-21: list 1.4.0 with sha256 pins in release.toml and the launcher manifest, staged from a 1.4.0 game.
13. RC-30..32: d2r-tools guards for the released plugins and the suite metadata. Unreleased plugins are deferred.
14. RC-07 and RC-08: verify with DIAG. UR-7 and UR-3 are held unless these fail.

Optional modernization:
- StatService readUnitStat.
- Key listeners for Tab.
- Native pools (#14), native ranges and native merc gear in place of home-made code.
- CharacterCreated for start items.
- Function-table registration (UR-6) and damage dealt on clients (UR-8).

## 6 Coverage, limits and runtime experiments owed

Coverage achieved:

| Kind | What |
|---|---|
| Runtime R1 | trust dialog, harness stop, plugin-free data pass, Cartographer WIP menu, 1.3.1 control smoke |
| Runtime R2 (audited build) | start with 17 plugins and a 5-minute soak; join fault; off-list town run; three memory dumps with plugins; config and stash across the first plugin session; save round trip on copies; ABI probes on both loaders; town panels by keys |
| Offline | dump differentials |
| Static | all repositories |
| Compile | PD2R 34/34, d2r-tools 11/11, toolkit 1151 tests, template |

Limits:
- Keys only: no clicks, console or cheats on 1.4.0.
- No out-of-town play, no TCP/IP, no pad.
- The main install's PD2R build is not identified.
- The full list of 361 addresses is not exposed without a diagnostic build.

Unresolved:
- the main-install start hang (CI-BIN-13);
- 2 or at least 3 main-install starts;
- the D-02 outcome;
- the R2-EXIT-1 cause;
- the missing yellow ground effect;
- TownChanged for ABI 4 listeners;
- the "30 parts" log wording against 29 names;
- 4 unattributed changed sites;
- the merc gear TerminateProcess path.

Blockers:
- R-BLOCK-2: the harness.
- Owner-only runs: out of town and TCP/IP.
- R-BLOCK-1 is resolved for Slot5.

Experiments owed, in order:

| # | Experiment | Prerequisites |
|---|---|---|
| 1 | Isolate the exit-fault companion among three (phase R3 stopped at five starts) | a 1.4.0 target slot |
| 2 | Restore run: the loader's v5 backup into 1.3.1 on copies (remainder of V2-X5) | none |
| 3 | Save tools on the R2-5 v6 copies (D-09) | none |
| 4 | TownChanged listener probe for ABI 4 | none |
| 5 | Harness on 1.4.0 and a fixed `start` (RC-40/41) | toolkit work |
| 6 | Feature sweep: stash tab count, cube, tooltips, split, settings rows, status commands, item_percent_stat_fix, merc hire, vendor and character-create layouts, render pass | 5 |
| 7 | V2-X3 altar page with an amulet and R-D2 two page plugins (on copies) | 5 |
| 8 | V2-X2 personal stash gold above 2.5M | 5 |
| 9 | DIAG run: the 165 unrun sites, the full 361-address comparison, RC-07, RC-08, RC-12, V1-X8 thunk swaps, the PathSetTargetXY call site | guard prototype (RC-01) |
| 10 | V1-X7 entity pool on and off | 9 |
| 11 | d2r-tools released set in Slot10/11 (RR-01..08); companion behaviour (RR-C2-01..09) | 5 |
| 12 | Main-install start with the audited build, 5-minute wait; the winhttp shim route (V1-X2, V2-X6) | owner (main copy) |
| 13 | Owner runs: a treasure-class drop with only nativestats off-listed; the Ormus reward; fights for B2 R1-R9 and the counters; a boss with an ABI 5 build (V1-X5); TCP/IP across loaders (R2-8, R-D5) | owner, out of town, 5 for clicks |

Done since K1, so dropped: R-D1, V2-X1, V1-X3, V1-X4/V2-X7 (except TownChanged), V1-X6 (callee bytes), R-1 smoke with plugins, and R-2 dump with plugins.

## 7 Remediation epic

See [epic.md](epic.md) (lane M).

## 8 Migration options

See [migration-options.md](migration-options.md) (lane M).

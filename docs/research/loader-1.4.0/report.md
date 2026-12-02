# D2RLoader 1.4.0-beta compatibility audit: consolidated report
Evidence lives in [matrix.md](matrix.md), [findings.md](findings.md), [lanes/](lanes/), [change-index.md](change-index.md), [remediation-classes.md](remediation-classes.md) and [upstream-requests.md](upstream-requests.md). Revisions: pd2-resurrected `next` 562385d9, toolkit 1c5ae85, d2r-tools ac4b552b. Target: loader 1.4.0-beta on D2R 3.4.95032. Control: 1.3.1-beta on the same game build.

## 0 Summary
- Very little was verified at runtime on 1.4.0.
- What was verified: PD2R mod data with no plugins loaded (R-SMOKE-T3). Start-up, 168 tables, strings, the menu, a Hell town, Save and Exit, and a clean close all worked, and the loader config migration kept every value.
- Never run on 1.4.0: no PD2R plugin, no third-party companion, and no released d2r-tools plugin. Only a WIP Cartographer build loaded, menu only.
- Why: the first start with mod plugins stops at a trust dialog whose default is Cancel, and the lane may not set `trusted_mods` (R-BLOCK-1). The test harness is stopped by the integrity watcher, and `start` waits for a log line that 1.4.0 no longer writes (R-BLOCK-2).
- Everything about plugins rests on three kinds of evidence:
- logs from the target install, which runs a different, unidentified PD2R build;
- static reading;
- offline scans of runtime memory dumps.
- The largest problem is RC-01. The plugins' image guard keys on the 1.3.1 loader stamp. On 1.4.0 that stamp is the game's own link stamp, so most engine parts of core-events, core-ui, core-rules and settings-host stay off.
- The parts that stay on call fixed addresses with a zero base (RC-02), which is predicted to crash or misbehave (nativestats, nativearea, ormusring, core-ui tooltips and split).
- Data-loss risks:
- one-way v5 to v6 saves (RC-24);
- altar page items (RC-09);
- the personal stash gold clamp (RC-11).
- Release blockers:
- the launcher and release pin 1.3.1 (RC-21);
- an ABI 5 rebuild is refused by 1.3.1 (RC-13/14);
- five companions are refused or degraded, waiting on their authors (RC-23).
- Counts (158 matrix rows): verified compatible 6, confirmed broken 26, partially functional 7, at risk 101, unresolved 3, superseded 2, untested-blocked 13.

## 1 Inventory
| Area | Components | Source |
|---|---|---|
| PD2R plugins | core-events (34 parts + 4 wired), core-rules (14 parts, 63 rules, 126 files, 70 slots, 53 routes), core-ui (15), settings-host (1), placements (data), common (headers), tests (34) | [b1](lanes/b1-plugins.md) [b2](lanes/b2-core-rules.md) |
| PD2R data | tables, strings, assets, layouts, mod config, install.ps1, release.toml, companions manifest | [b3](lanes/b3-data.md) |
| d2r-tools | 11 plugins (8 released, 2 unreleased, 1 WIP) | [c](lanes/c-companions.md) |
| Third-party | 11 companions pinned by sha256 (3 at ABI 3, 1 at ABI 2) | [c2](lanes/c2-third-party-companions.md) |
| Saves/MP | character v5/v6, shared stash, pages, backups, TCP/IP, Shared set | [d](lanes/d-saves-mp.md) |
| Tooling | plugin-common, SDK pins (03a5af9 / 717f727), slots, harness, release, launcher, downloader, CI | [e](lanes/e-tooling.md) |

Dependency graph:
- D2RLoader starts D2RCore (watcher, trust, rewritten code, crash monitor).
- D2RCore loads:
- global plugins: d2r-tools, built on SDK 717f727;
- mod plugins: PD2R core-* on SDK 03a5af9 through plugin-common (build_guard, scanner, sig cache), and the 11 companions.
- core-ui and settings-host depend on core-events.
- The altar page depends on core-events' gate.
- The saves depend on the loader save format.
- The launcher depends on release.toml, which depends on toolkit stage.py.
- The harness and game_ctl depend on D2RCore's IAT and on the log format.

## 2 Change index (detail in [change-index.md](change-index.md), [a2](lanes/a2-binary.md))
| Change | Upstream ref | Affects |
|---|---|---|
| Image identity at exeBase (CI-BIN-04) | loader binary | build_guard, sig cache, stage.py, probes (RC-01, RC-41) |
| Rewritten game code, 8,511 ranges (CI-BIN-05) | loader binary | 12 detour sites, bosses, lock, companions (RC-03..06, RC-23) |
| Integrity watcher (CI-BIN-02) | loader binary | harness, Stash Search, Item Roll Ranges (RC-40, RC-23) |
| Trust prompt (CI-BIN-03, CI-SDK-08/10) | bafb1b0, eeb7ba4 | all mod plugins, harness, install (RC-22) |
| ABI 2-5 (CI-BIN-01) / ABI 5 services | 720d237, a8bdb40, 28ab117, 45b0b44, f723a3f | pin bump, boss aura, StatService (RC-06, RC-13) |
| Client/server commands (CI-SDK-11/12) | 4f55227, fe8a8e3 | padlock, gold pool, map stack (RC-04, RC-08) |
| Custom pages and ownership (CI-SDK-15) | 41e0c62, f7528e0 | altar page, two-page load (RC-09) |
| Widgets and input listeners (CI-SDK-02) | 9b06f39 | core-ui setters, better-automap (RC-12, RC-31) |
| Rel32 (CI-SDK-01) | 717f727 | not RedirectCall (B2-08 overturned) |
| Save v6 (CI-LOG-02), TCP/IP version check (CI-LOG-03) | changelog | RC-24, RC-25 |
| Native options and rule fixes (CI-LOG-04/05), pools (CI-LOG-14) | changelog | RC-11, RC-10, companions superseded |
| Log format, startup line (CI-LOG-13) | changelog | game_ctl start (RC-40/41) |

## 3 Matrix summary
| Repository | VC | CB | PF | AR | Unres. | Sup. | UB |
|---|---|---|---|---|---|---|---|
| Loader/environment | 2 | 3 | 1 | 10 | 1 | 0 | 2 |
| PD2R data/config/release | 4 | 0 | 1 | 9 | 0 | 0 | 0 |
| PD2R plugins (events, rules, ui, host) | 0 | 13 | 1 | 28 | 1 | 2 | 1 |
| Saves/MP | 0 | 0 | 0 | 14 | 1 | 0 | 2 |
| d2r-tools | 0 | 1 | 1 | 13 | 0 | 0 | 2 |
| Third-party companions | 0 | 4 | 1 | 5 | 0 | 0 | 2 |
| Toolkit/harness/launcher/CI | 0 | 5 | 2 | 22 | 0 | 0 | 4 |

Notable rows:
- Verified compatible: PD2R data with no plugins (T3).
- Confirmed broken at runtime: the harness, start/stop, the unattended trust start, Cartographer LutUpload.
- Confirmed broken from logs of the other build: guarded parts, bosses, mercai, lock, settings-host, Stash Search, Left Click Auras, Item Roll Ranges, Merc Drop.
- At risk, high confidence: nativestats, nativearea, ormusring, tabtips, split, affinity, v6 saves, the launcher pin.

## 4 Evidence per regression
Environment for every entry: the target install (other PD2R build) unless marked runtime (Slot5 or Slot11, audited build).

| RC | Repository / symbols | Reproduction | Expected vs actual | Severity, impact, conf. | Kind |
|---|---|---|---|---|---|
| RC-01 | toolkit plugin-common `build_guard.h:28`, `sig/cache_6ab3782c.inc` | start PD2R on 1.4.0 and read the plugin logs | parts install vs "image 0x69a774a9 ... MISMATCH", parts off | Critical; most PD2R systems silently absent; high | newly exposed (the guard was always keyed on a loader stamp) |
| RC-02 | core-events `native_stats`, `native_area.cpp:57-61,179`, `ormus_ring.cpp:42-55`; core-ui `item_quantity.cpp:182`, `stack_split.cpp:226-242`, `cells.cpp:120`; core-rules `stash_stacks.cpp:173` | part ON with imageBase 0, then a town tick / TC drop / tooltip | engine call vs call to a bare offset (AV at 0x34b440 predicted) | Critical; crash or wrong values; high static | pre-existing defect, exposed by the loader |
| RC-03 | signatures PoisonApply(Hook), SpawnCheatKey, PathSetTargetXY; RecordOffsets cache | scan of a 1.4.0 dump | 367 resolve vs 361 | High; rathmalife, mercai, pets; high | loader-induced |
| RC-04 | core-ui `inventory_lock.cpp:621` PlrMsgDispatch | log | lock installs vs FAILED, 0 matches | Medium; no padlock; high | loader-induced |
| RC-05 | core-events rathmalife, 0x4518C9 | dump differential | site intact vs loader-owned | High; shared poison life gone; high | loader-induced |
| RC-06 | core-rules boss_aura, umod 30, 0x495F51/65 | log | thunk vs "not a loader thunk" | High; boss auras stock; high | loader-induced |
| RC-07 | core-rules item event node hiding | none yet | | High after RC-01; medium | at risk |
| RC-08 | `stash_gold_cap.cpp:56-116`, `map_events.cpp:496-499` | none yet (R-D4) | | Medium; gold pool and map stacks; medium | intentional upstream change |
| RC-09 | core-events altar page, `ubers/parts.cpp:65-84` | V2-X3 | page loads vs item removed or load stopped | High; item loss; medium | newly exposed conflict |
| RC-10 | core-events pool | V1-X7 | 6 growths vs 2 doubled | Low; memory; medium | configuration overlap |
| RC-11 | mod config, `stash_gold_cap.cpp` | V2-X2, R-3 | PD2 values vs native defaults (ED on non-weapons, 2.5M clamp) | High (gold) / Medium; medium | intentional upstream change |
| RC-12 | core-ui render pass, widgets, B3-06 layouts | R-3 visual | | Medium; medium | intentional upstream change |
| RC-13/14 | SDK pins 03a5af9, 717f727 | build at head | ABI 4 vs ABI 5, refused by 1.3.1 | High (process); high | intentional upstream change |
| RC-20 | mod `d2rloader.toml` | first 1.4.0 start (log) | keys kept vs template rewrite, 0 tabs / 99 stacks in session 1 | Medium; high | intentional upstream change |
| RC-21 | `release.toml:13-47`, launcher `readiness.rs:123-128`, `stage.py:66-77` | static | 1.4.0 accepted vs LoaderUnsupported | High; players blocked; high | configuration difference |
| RC-22 | trust dialog | runtime T1 | plugins load vs dialog, Cancel default | Critical for the audit, Low for players; high | intentional upstream change |
| RC-23 | 11 companions | log | load vs refusals (Stash Search, Left Click Auras, Item Roll Ranges, Merc Drop, QOL partial) | High; parity losses; high | loader-induced; Cast Triggers pre-existing |
| RC-24 | saves, `mod.json` savepath | R-D1 | v5 kept vs one-way v6 | Critical on rollback; high | intentional upstream change |
| RC-25 | TCP/IP | R-D5 | cross-version play vs refused | Low now, High at MP; high | intentional upstream change |
| RC-30..32 | Cartographer LutUpload, better-auras, better-xp-bar, better-automap, suite.json | runtime Slot11 (Cartographer) | hook vs refused | Medium; high (runtime) / medium | loader-induced |
| RC-40/41 | `test-harness.dll` IAT patch; `game_ctl.py:758-790`, `testing_config.py:71` | runtime T2, R-HARNESS-2 | game runs vs stopped after 0.2 s; start times out | Critical for testing; high | loader-induced |

## 5 Recommended fixes (detail in [remediation-classes.md](remediation-classes.md))
Required remediation:
1. RC-22: owner trust decision for test slots.
2. RC-40/41: a harness that does not patch D2RCore; accept "Startup complete in"; fix stop.
3. RC-13: pin strategy (explicit ABI 4 at a newer pin, or keep 03a5af9).
4. RC-01: key the guard and cache on the game stamp plus the loader build.
5. RC-02: fail closed when the base is 0, and use live entries instead of `.rva`.
6. RC-03: new patterns for 4 signatures, byte checks at the 12 sites.
7. RC-09: register the altar page outside the gate.
8. RC-20, RC-11: pin keys in `loader_settings`/`required_settings` (`item_percent_stat_fix`, `shared_stash_gold_per_tab`, stash keys).
9. RC-24: version-gated save tools; backup before first 1.4.0 start; release note.
10. RC-04/05/06: redo padlock, poison, boss aura on 1.4.0 code.
11. RC-23: per-author tracking; manifest decisions for superseded companions.
12. RC-21: release.toml and launcher manifest listing 1.4.0 with sha256 pins, staged from a 1.4.0 game.
13. RC-30..32: d2r-tools guards and suite metadata.

Optional modernization:
- RC-14: one release for both loaders.
- ABI 5 decideAura (UR-4).
- StatService readUnitStat.
- Key listeners for Tab (needs the pin bump).
- Native pools, ranges and merc gear in place of home-made code.
- CharacterCreated for start items.
- Upstream requests UR-1..UR-10 ([upstream-requests.md](upstream-requests.md)).

## 6 Coverage, limits, open questions, experiments owed
Coverage achieved:
- Runtime: 4 runs on 1.4.0 (T1 prompt, T2 harness stop, T3 data pass, Slot11 Cartographer WIP) plus the 1.3.1 control smoke.
- Offline: 3 memory dumps and the 367-signature scan.
- Static: all repositories.
- Compile: PD2R 34/34, d2r-tools 11/11, toolkit 1151 tests, template.

Limits: every plugin log is from an unidentified PD2R build. There was no out-of-town play, no TCP/IP and no pad.

Unresolved:
- crash or hang at the first start with plugins;
- 2 or at least 3 target starts;
- v6 migration of the shared stash;
- the D-02 outcome;
- the version word of the Slot5 saves;
- the E-07 monitor file;
- serviceSize under ABI 4;
- the 4 unattributed changed sites.

Blockers: R-BLOCK-1 (owner trust decision) and R-BLOCK-2 (harness).

Experiments owed, in order:
| # | Experiment | Prerequisites |
|---|---|---|
| 1 | R-D1: read the version word of the Slot5 saves; check the shared stash | none (offline, copies) |
| 2 | V1-X6: bytes at the PathSetTargetXY call site in the 140 dump | none (offline) |
| 3 | R-1 / V1-X2 / V2-X6: audited build, trusted, wait 5 minutes; settles the crash vs hang question and the shim route | R-BLOCK-1 |
| 4 | V2-X1: config and a 26-page stash on the first start | 3 |
| 5 | R-2: dump with plugins; byte checks at the 12 sites | 3 |
| 6 | V1-X3: nativestats in town, on and off | 3 |
| 7 | V2-X3: altar page with an amulet (on a copy) | 3 |
| 8 | V2-X2: personal stash gold above 2.5M | 3 |
| 9 | V1-X7: entity pool on and off | 3 |
| 10 | V1-X8 / V2-X8: thunk swaps (charms, stash_stacks), better-auras | 3 |
| 11 | V1-X4 / V2-X7: ABI 4 QueryService for Stat/Combat/Chat, TownChanged, serviceSize | 3, test build at a newer pin |
| 12 | R-3 feature sweep (tooltips, split, stacks, layouts, render pass, item_percent_stat_fix) | 3, R-BLOCK-2 or manual |
| 13 | RR-C2-01..09 companions, RR-01..08 d2r-tools released set (R-5) | 3 |
| 14 | R-D2 two page plugins, R-D4 commands/gold pool/map stacks | 3 |
| 15 | V2-X5: 1.3.1 opens a v6 copy; restore UI | 1 |
| 16 | R-2 corrected (TC drop), R-D5 TCP/IP, V1-X5 ABI 5 auras | owner (out of town, two games, ABI 5 build) |

## 7 Remediation epic
See [epic.md](epic.md) (lane M).

## 8 Migration options
See [migration-options.md](migration-options.md) (lane M).

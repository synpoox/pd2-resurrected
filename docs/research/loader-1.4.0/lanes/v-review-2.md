# Lane V2: independent review of lanes B3, C, D, E

Request `loader140-V2`. Read-only review of `lanes/b3-data.md`, `lanes/c-companions.md` + d2r-tools
`docs/reverse-engineering/loader-1.4.0/README.md`, `lanes/d-saves-mp.md`, `lanes/e-tooling.md` + toolkit
`knowledge/loader-1.4.0.md`, cross-checked against `change-index.md`, `lanes/a2-binary.md` and (partial) `lanes/r-runtime.md`.
Status: done (static + offline). Nothing was launched; no slot or install was written.

Paths: `<target>` = the 1.4.0-beta game copy, `<baseline>` = the 1.3.1-beta game copy, `<mod>` = `<game>\mods\PD2Resurrected`,
`<saves>` = the user's `Saved Games\Diablo II Resurrected\mods` folder. Scripts: session scratch folder `V2` (outside the repos).
Verdicts: **confirmed**, **overstated**, **understated**, **unsupported**, **wrong**.

## 1. Evidence checks (recomputed independently)

| # | Claim (lane) | Check | Result |
|---|---|---|---|
| 1 | D: `0x44520005` x35 / `0x44520006` x0 in 1.3.1 D2RCore; x1 / x4 in 1.4.0 (D s2) | u32 count over both `D2RCore.dll` | confirmed (35/0, 1/4; `0x44520007` 0 in both) |
| 2 | D: "Character save rejected", "Shared stash rejected" in both | string count | confirmed (2 and 1 in each) |
| 3 | D: slot saves 85 x `0x44520005` + 15 retail, no v6 (D s3.1) | header scan of `<saves>\PD2Resurrected-Slot*` | confirmed (85 + 15 = 100) |
| 4 | D: slot `.d2i` hold "26-27 page headers" (D s3.1) | `55 AA 55 AA` count + stamp at header +8 | overstated by one: max **26** (7 stock + 19), each stamped `05 00 52 44`; small slots have 7 |
| 5 | B3: 10,897 string records, 10,781 ids, max 51,686, 118 dup keys, 116 dup ids | JSON parse of 12 `strings/*.json` | confirmed exactly |
| 6 | B3: op 1 = stamina percent stats; op 13 damage = `item_max/mindamage_percent` | `itemstatcost.txt` op scan | confirmed (op 13 also has armor/durability/levelreq/map AC rows, not damage) |
| 7 | B3: one non-weapon unique with ED + flat damage ("Protector's Stone") | uniqueitems prop scan | confirmed (1) |
| 8 | B3/A2: 17 mod plugin DLLs, 14 loaded, 3 failed | `<mod>\d2rloader\plugins` listing + target log | confirmed |
| 9 | E F2: loader file stamps `0x6b0f6e7a` (1.4.0) / `0x6ab3782c` (1.3.1) | PE header read | confirmed |
| 10 | C: `.maho` holds `0x3e2b64c` and `0x3e2b16c` | section table of both `D2RLoader.exe` | confirmed: `.maho` 0x3e29000-0x3e2ba00 (1.3.1), 0x3e29000-0x3e2ca00 (1.4.0); same start, grown end |
| 11 | C: dps-counter `0x44a9b0`, potion-counter `0x846170/0x856220` on 1.4.0 | target plugin logs | confirmed (load only) |
| 12 | C/E: SDK pins d2r-tools and harness `717f727`, toolkit `03a5af9` | `git ls-tree HEAD third_party/PluginSDK` | confirmed |
| 13 | E: `release.toml` `image_timestamp 0x6ab3782c`, loader `1.3.1-beta`, `loader_versions ["1.3.1-beta"]` | file read (lines 13, 16, 47) | confirmed |
| 14 | E: launcher `readiness.rs:123-128` refuses an unlisted ProductVersion | source read | confirmed; also blocks Play (`contract/game.rs:103-105` -> `LoaderNotReady`) |
| 15 | D-09: toolkit save tools never check the version word | grep `modkit/saves.py`, `testing/save_edit.py` | confirmed |
| 16 | D-05: target core-ui `skipped PlrMsgDispatch: 0 matches` | target core-ui log | confirmed |
| 17 | B3-05: target has `trusted_mods = ["PD2Resurrected"]` | target global config line 301 | confirmed |
| 18 | B3/E: mod toml does not set `item_percent_stat_fix` / `shared_stash_gold_per_tab` | target mod toml lines 65, 70 (commented) | confirmed |
| 19 | E-03: slot sync copies loader files and `d2rloader/data` | `testing/game_slots.py:483-560,679-690`, slot configs | confirmed (see 2i) |

## 2. High-impact claims

**(a) D-01 one-way save upgrade, shared save folder.**
- Character part: **confirmed by vendor documentation**, not observed. SDK README:1147-1150 and CI-LOG-02 say 1.4.0 writes
  `0x44520006` after the next save and 1.3.1 cannot read it; the 1.3.1 binary has no `0x44520006`. What 1.3.1 does with the file
  (refuse and keep, refuse and overwrite, crash) is **unsupported** until R-D1 step 5.
- Shared folder: **confirmed**. Both installs' `modinfo.json` say `savepath "PD2Resurrected/"`, so both use one folder under the
  same user's Saved Games.
- Shared stash part: **unsupported (plausible)**. Pages carry the loader stamp `05 00 52 44` (check 4), so a rewrite to v6 is
  likely, but no doc or string says so.
- Backups: **overstated**. Both configs have `[d2rloader.backups] enabled = true, retained_sessions = 10, shared_stashes = true`,
  and both binaries have backup and restore UI strings. Nothing read says a backup is taken "before the session's first save".
  Also missing from D: with 10 retained sessions, an 11th 1.4.0 session can age out the last v5 copy.
- New fact that lowers urgency (not severity): the 1.4.0 files were created on the target on 2026-12-02 at 10:04:27 (CreationTime).
  The compiler snapshot `compiler\3.4.0` was first written at 10:23:44, and both 1.4.0 sessions with the mod stopped in
  GameGraphics (2 monitor reports, 17:25:57 and 17:26:20 UTC). So it is very likely that **no PD2R character has been saved under
  1.4.0 yet**. Falsifier: a v6 header in the production folder (owner check, as D asks).

**(b) D-02 altar page removal when the part is off.** Gate: **confirmed** (`ubers/parts.cpp:65-84` `PartReg r81 "altar"`, target
log `altar off: game image differs`; on all 1.3.1 slots `altar 1/1 installed`). The gate sits in the part framework, not in
`altar_panel.cpp:461-512` as cited. The outcome is **overstated**. The documented removal is for "a missing page plugin"
(README:1140-1144, string "...because their plugin is not loaded"). Here core-events is loaded and simply never registers the page.
1.4.0 has other texts that may apply instead: "Custom player inventory provider is active but its page is unavailable.",
"Older custom inventory save needs one custom page". The result may be a stopped load, not a removal. Severity and fix
(register the page and its policy outside the image gate) stand. Experiment X3.

**(c) D-04 stash gold cap overlap.** **Overstated for shared tabs, missed for the personal stash.** The 1.4.0 template text
(`<target>\d2rloader\config\d2rloader.toml:18-24`) says: "The personal stash keeps its own limit. A tab that already holds more gold
keeps it, but it takes no more gold until it is below the limit. All shared stash tabs together hold at most 2147483647 gold. Valid
values are 1 to 2147483647." So the loader states that shared tabs are **not clamped on load**, and the mod can set 25,000,000
(the mod template also offers the key, mod toml:63-65). The real open risk is elsewhere. On 1.4.0 PD2R's whole cap rule is off
(the target core-rules log has no `stash-gold-cap` line; 1.3.1 slots log `stash-gold-cap: pd2 25000000 on, shared pool on`). The
native cap then guards the **personal** stash at 2,500,000 again: on deposit, and per `stash_gold_cap.cpp:5-7` also on save load.
A personal stash saved with more than 2.5M under 1.3.1 may be clamped on its first 1.4.0 load. H, experiment X2. The PD2 pool
(25M over all shared tabs) cannot be expressed with a per-tab key (see 4).

**(d) D-06 cross-version TCP/IP.** **Confirmed (by design).** CI-LOG-03, and 1.4.0 D2RCore has "The other game uses D2RLoader
network protocol %u ... Both players need the same D2RLoader version." Both versions also carry "D2RLoader version mismatch", so
either side refuses. Overstated sub-claim: "plugins that fail on one side's loader change the shared set". In a same-version game
both sides fail the same way, and mixed versions are refused before that, so the shared-set point only matters for mixed PD2R
builds. Falsifier: R-D5 last step.

**(e) B3-01 config sync rewriting the mod toml.** **Partly confirmed, impact mis-stated.**
- Supported: the target `.bak` (source write time 10:24:55) is in the 1.4.0 template with the stash keys commented out. The live
  file (10:24:58) has them back. `loader-state.json` was written at **the same second, 10:24:55**. So the rewrite happened in the
  loader's own start of session 1, which ended 10:25:57 local. B3's "before the 10:25 session" is wrong: these are writes **during**
  the first 1.4.0 session, which strongly supports "loader sync" over "launcher".
- Refuted: "each sync may cost one extra restart" / "does each start strip them?". Session 2 (10:25:59-10:26:20) left the file
  untouched (mtime still 10:24:58) and read `mod.toml.d2rcore.stash.add_shared_tabs 19`. So the sync is a one-time migration.
- Wrong trigger: "if core-ui's stash part is off (image check)". The repair ran on the mismatched image (core-ui log
  `stash tabs: add_shared_tabs = 19`), so only a core-ui that does not load at all leaves the keys lost.
- Missed (understated): session 1 itself runs with the values read at its Config phase (`add_shared_tabs` 0, stacks 99) until
  the restart that core-ui asks for. A player who enters a game in that first session meets a 26-page stash with 0 extra tabs.
  Whether pages 8-26 survive is the real loss question. It links to D-08 and is unanswered: experiment X1.
- Also: the 1.3.1 baseline mod toml has the same "commented stash defaults" pattern and no live stash keys (written 11-18). So
  template rendering of the mod-local file is not new in 1.4.0; the 1.3.1 slots' `.bak` files only show the older value 15.

**(f) B3-02 percent-stat fix default.** **Confirmed** that the default `true` applies (mod toml:70 commented). The loader's own text
(global toml:26-30) defines it: "a jewel with Enhanced Damage and +Maximum Damage does not give its Enhanced Damage. With true, it
does." Two points to correct:
- The rule is per item ("when the item itself has no base value of that stat"). B3's example, an ED jewel combined in armor with a
  separate flat-damage jewel, is not what the text describes.
- "Damage above PD2 values" rests on the unproven H that PD2 uses the standard rule (Q-B3-4).
The "required decision" label is right.

**(g) C-01 / C-03 fixed addresses in loader sections.** The addresses are **confirmed** inside `.maho` in both versions (check 10).
The C-01 impact is **overstated**. better-auras installs its five hooks only when none is refused (`auras.cpp:494-528`; any
refusal leaves every feature off), and the companion log on the target says "aura timer at RVA 0x437460 does not match D2RLoader
1.3.1". 0x437460 is better-auras' own `RvaAuraTick` (`aura_api.h:20`). So on 1.4.0 better-auras most likely fails open: features
off, and `tickArg` (0x3e2b64c) is never called. C-01 stays a latent bug for release; classify better-auras as "likely nonfunctional
(fails open)", not "possible crash". C-03 is confirmed as stated (fails open). Its fix cites the wrong change (see 4).

**(h) E-01 release staging refuses the 1.4.0 image.** **Confirmed**: `release/stage.py:67-77` compares the file stamp. Severity
**overstated**: an empty `image_timestamp` skips the check (`stage.py:70-72`), so this blocks nothing for long. The real defect is
the meaning: the value no longer names the image plugins check, and `package_release.py:276-277` writes it into the manifest
`d2r.imageTimestamp`, which the downloader documents as the in-memory image. Medium.

**(i) E-03 slot sync silently upgrades control slots.** **Confirmed**, on explicit `game_slots.py setup` only (no implicit sync
found). `setup` calls `copy_install(..., out=None)`, so nothing is printed. It re-copies `D2RLoader-sN.exe` when the size differs
(`:684-685`; sizes differ, 23,331,160 vs 22,834,520 bytes). It also copies `d2rloader/data`: the target's `loader-state.json` with
its trust hashes and the `compiler\3.4.0` snapshot. Correction to E F9: four of five slot configs read the target. One reads the
baseline install, so slots set up from it stay on 1.3.1.

**(j) E-04 trust prompt blocks unattended starts.** **Confirmed by lane R** (R-SMOKE-T1). Before that it was unproven
(`TaskDialogIndirect` is imported by 1.3.1 too). Slot5 stopped in phase Mod at the "Allow the plugins of ..." task dialog; the default
button is Cancel, and the harness timed out after 120 s. **Understated** in two ways:
- R-PROC-1: harness `stop` reports success, but the 1.4.0 processes survive, and `taskkill` is denied for the same user. A hung or
  prompted slot cannot be ended by an agent.
- The dialog's "Start without plugins" choice, and A2 3.3 (changed files mean no mod plugins load), can give a start with zero PD2R
  plugins. That is a false pass, not a timeout, and E-R1 should assert the plugin count.

**(k) E-06 launcher refuses 1.4.0.** **Confirmed, understated.** Play is refused (`LoaderNotReady`), and the guidance
(`loader_setup.rs:13-24`) sends players to the official download page with `allowed = ["1.3.1-beta"]`. That points players toward a
**downgrade**, which is the one path D-01 says cannot read their saves once 1.4.0 has saved them. The release note and the
manifest bump should go out together.

## 3. Contradictions between lanes

| # | Lanes | Statement A | Statement B | Evidence supports |
|---|---|---|---|---|
| X-1 | B3, E vs A2 | B3 s2 / E F6: "the only target run" | A2 CI-BIN-13: two sessions, both hung | **A2**: two monitor reports (17:25:57, 17:26:20 UTC); log overwritten per session. Session 1 started about 10:23-10:24 local |
| X-2 | D-12, B1 R-5, A2 CI-BIN-13 | hang owner B1/A2 (D) | owner lane R (A2), bisect R-5 (B1) | Open. The decisive datum is in R: the target has no `winhttp.dll` shim and starts through the vendor launcher, the slots have the shim. If the 1.4.0 slot does not hang, the cause is environmental. R should own it |
| X-3 | C, toolkit note vs A2 | C: "game-code RVAs likely unchanged ... bytes unverified"; note: "guess: every fixed RVA ... is for another image" | A2: 13/13 RVAs equal, same code layout; sites 0x12BB40, 0x437460, 0x433D20, 0x4f2fa0 changed | **A2**. The note's guess is contradicted and should go. C missed that 0x437460 is a better-auras hook site |
| X-4 | E-09 vs A2 | `d2r-93847-addresses.md:3` "is false on 1.4.0" | A2: same image layout under 1.4.0 (blz-log BUILD 91923) | **A2**: only the stamp key is false; the "same 3.3 image" statement probably holds |
| X-5 | A1 (Q4 H), D | pin `03a5af9` features may be missing on 1.3.1 | D relies on them for the altar page | **refuted H**: all 1.3.1 slots log `altar 1/1 installed: Sacrifice Altar panel: page sacrifice-altar` |
| X-6 | SDK commit | D cites "the pin (`03a5af9`)"; C/E cite `717f727` | both | no conflict. PD2R plugins use `03a5af9`; d2r-tools, the harness and the two d2r-tools companions bundled by PD2R (dps-counter, potion-counter) use `717f727`, which has no input listeners or widget getters |
| X-7 | B3, C vs SDK | B3 s2 D12: "decideAura, prime evil, `TownChanged`, `StartItem` need ABI 5"; C: "`readUnitStat` (ABI 5)" | SDK README:320, :362: only the aura callback and the prime evil mark need ABI 5 | **SDK**. Stat, Combat, Chat, command wrappers, character-created and TownChanged are services an ABI 4 plugin can query on 1.4.0 (serviceSize still unverified, Q5). E-08 is right |
| X-8 | D vs check 4 | ".d2i 26-27 headers" | 26 | recount |
| X-9 | E F9 vs slot configs | "every slot testing config syncs from the target" | four of five | configs |
| X-10 | B1 vs C | B1: "companions manifest: untested-blocked (lane C)" | C covers only d2r-tools | gap, see 5 |

## 4. SDK replacement and modernization recommendations

| Rec (lane) | Check in upstream headers | Verdict |
|---|---|---|
| D-05: move padlock, gold pool, map use to `wrapClientCommand` | `network.h:227-228` "A wrapper cannot change the bytes of a command"; outcomes Done/Rejected/PassThrough only; host game thread | **partly wrong**. Padlock (drop body-slot moves) maps to Rejected: fine. PD2R's pool **cuts** a deposit to the room left (`stash_gold_cap.cpp:13-15`); a wrapper can only accept or refuse the whole deposit, which changes behaviour. Map stack use needs the wrapper to do the handling itself and return Done (a re-implementation, not a drop-in). Also the headers are absent at pin `03a5af9`: a pin bump is needed (to `fe8a8e3`..`f723a3f` for ABI 4, or HEAD with `.abiVersion` and the RC manifest held at 4, since 1.3.1 refuses ABI 5, CI-BIN-01) |
| D-04: set `shared_stash_gold_per_tab`, keep only the pool wrap | template text, see 2c | key **mandatory** for 1.4.0 (default 2.5M per tab). Setting 25M per tab allows up to 25M x 26 pages, not a 25M pool; a pool needs a wrapper that refuses deposits, with the semantics loss above. The key also lives in the mod toml, which B3-01 shows the loader can strip on first start; nothing repairs it (core-ui repairs only the two stash keys) |
| B3-02: `item_percent_stat_fix = false` via `loader_settings` | key in mod template | same stripping risk as above; add it to core-ui's repair list or `required_settings` |
| C-02: `readUnitStat` (CI-SDK-24) for better-xp-bar | `stats.h:98-100`: Base/Effective read stored values; no thread rule for reads stated | plausible on 1.4.0 with ABI 4. On 1.3.1 the Stat service does not exist, so keep the native path as fallback. Label "required" is fine for the guard fix; the API is optional |
| C-03: CI-SDK-17 input binding for Tab | Key listeners with `Block` (`input.h:178-197`) came in `9b06f39` (CI-SDK-02), not CI-SDK-17 (that one is only Shift/Ctrl/Alt) | right idea, wrong ID. d2r-tools pin `717f727` lacks the API, so C-06 ("optional" pin bump) is in fact **mandatory** for the C-03 fix. A raw VK listener also ignores the player's own Tab rebinding |
| C (dps-counter): CI-SDK-23 "not equivalent" | combat listeners run host-only (change-index s5) | agree, and add: a Shared dps-counter on a TCP/IP guest would get no events |
| E-08: bump pin only once slots are on 1.4.0 | CI-BIN-01 (1.3.1 max ABI 4) | agree; an explicit ABI 4 declaration at a newer pin is the alternative (as C-07 says) |
| D-11: character-created event | `lifecycle.h` +2 fn, ABI 4 OK on 1.4.0 | optional label right |

## 5. Coverage gaps

1. **11 third-party companions shipped by PD2R are classified by no lane.** B1 defers them to C, and C audits only d2r-tools. They
   are: Bind And Summon, Controller QOL Updates, Buff HUD (+ `d2rl-buffhud.mpq`), Left Click Auras (patch refused at 0x12BB40,
   0x437460, 0x433D20), Cast Triggers, Ethereal Item Rules, Progressive Affixes, Pyre Loot Filter (+ two helper DLLs in
   `<mod>\d2rloader\`), Item Roll Ranges, Mercenary Drop On Hire, Pyre Stash Search (the last three fail to load). Each needs a
   row: load state, overlap with native 1.4.0 features (`item_stat_ranges`, merc drop, Show Item Ranges key, monster HUD), and
   whether it is Shared (MP set).
2. **The startup line is gone in 1.4.0** (E-05 understated). The 1.3.1 D2RCore has "D2R startup complete."; the 1.4.0 one has
   only `Startup complete%s%s. %s`. `startup_line` waits will time out on every 1.4.0 start: confirmed static, high.
3. **Custom pages on a TCP/IP guest**: 1.4.0 says "Custom player inventory loading requires a local or TCP/IP host session." No
   lane covers the altar page for guests.
4. **Personal stash gold** on 1.4.0 with PD2R's cap off (2c).
5. **First-session state** after the config migration (2e): stash pages, materials 255 -> 99 stacks in the advanced stash
   (`TryInsertAdvancedStashMaterial`), and what happens to stacks over 99.
6. `use_shared_gold_for_payments = true` (default) together with PD2R's gold pool and the 5M inventory cap: no lane looked at
   the interaction.
7. Resource precedence for plugin-bundled MPQs (`d2rl-buffhud.mpq`) against the mod (new "Plugin resource collision:" report,
   CI-LOG-07): unchecked.
8. Backup rotation (10 sessions) as the only rollback path (2a); whether 1.3.1's restore UI can use a 1.4.0-made backup set.
9. d2r-tools sibling plugin `no-pet-collision` (unreleased) and the other branch worktrees: listed by C, not classified.
10. Toolkit: `examples/showcase`, `.claude/skills` (only partly via E-09), `modkit` table/strings paths (handed to B3, which
    covers PD2R data only) have no explicit row.
11. "Compatible" resting on absence of failure:
    - E: PD2R CI "verified compatible", from a template build only.
    - C: dps-counter and potion-counter "load V". The hook installed, but A2 lists the loader taking over more combat code
      (CI-BIN-05).
    - D: N1-N4 "expected compatible", from payload size alone.
    These should read "at risk".
12. Thin brief topics with no new evidence: table compilation (B3-07, blocked), string-ID numbering in practice (Q8), diagnostics
    on a 1.4.0 crash with a dump (none exists), installation into a running game (E-12, R-9).

## 6. Problem list

| # | Kind | Place | Evidence | Correction / settling experiment |
|---|---|---|---|---|
| P1 | overstated | D-01 "loader backups ... before the session's first save" | only config keys and UI strings | "Backups are on (10 sessions); when they are taken and whether 1.3.1 can restore them is unverified". X5 |
| P2 | understated | D-01 | 10-session rotation | add the rotation risk to the release note |
| P3 | missing | D open question 1 | creation 10:04:27, snapshot 10:23:44, both sessions hung | "No PD2R character was very likely saved under 1.4.0 yet" (owner header check settles) |
| P4 | overstated | D-02 outcome | README:1140 "missing page plugin"; other 1.4.0 strings | "items removed **or** load stopped"; X3 |
| P5 | wrong (cite) | D-02 gate location | gate is `ubers/parts.cpp` part registry | cite `parts.cpp:65-84` |
| P6 | overstated | D-04 shared tabs "clamped on load" | loader text: "A tab that already holds more gold keeps it" | deposit refusal only |
| P7 | missing | D-04 | personal stash, native cap with PD2R's rule off | X2 |
| P8 | partly wrong | D-05 fix | wrappers cannot change bytes | pool becomes refuse-only; map use needs a re-implementation; pin bump needed |
| P9 | overstated | D-06 shared-set sub-claim | same-version sides fail alike | limit to mixed PD2R builds |
| P10 | overstated | D s3.1 "26-27 pages" | recount | 26 |
| P11 | wrong | B3 s2 "both 10:24, before the 10:25 session" | `loader-state.json` 10:24:55; session 1 ended 10:25:57 | "written during the first 1.4.0 session" |
| P12 | wrong | B3-01 "each sync may cost one extra restart" | file untouched by session 2 | "one-time migration" |
| P13 | understated | B3-01 | first session runs with 0 tabs / 99 | X1 (with D-08) |
| P14 | wrong | B3 s2 D12 ABI 5 list; C `readUnitStat (ABI 5)` | SDK README:320, :362 | only aura callback + prime evil mark need ABI 5 |
| P15 | imprecise | B3-02 example | loader text is per item | reword; Q-B3-4 still decides |
| P16 | overstated | C-01 "possible crash" | 0x437460 refused on 1.4.0; all-or-none hooks | "likely fails open"; X8 |
| P17 | wrong (ID) + understated | C-03 fix CI-SDK-17; C-06 "optional" | `9b06f39` adds key listeners; pin `717f727` lacks them | CI-SDK-02; pin bump mandatory for C-03 |
| P18 | missing | C | better-auras hook site 0x437460 is in A2's changed-sites table | cross-reference A2 |
| P19 | overstated | E-01 severity High | empty key skips the check | Medium; fix the meaning and the manifest field |
| P20 | understated | E-05 "if R shows the line is gone" | string absent from 1.4.0 D2RCore | confirmed broken (static, high) |
| P21 | understated | E-06 | guidance lists only 1.3.1-beta | downgrade trap; ship manifest + note together |
| P22 | missing | E-04 | R-SMOKE-T1, R-PROC-1, A2 3.3 | E-04 confirmed; add stop-not-achieved (taskkill denied) and the zero-plugin false pass |
| P23 | wrong | E F9 "every slot config" | one config reads the baseline | four of five |
| P24 | wrong | toolkit `knowledge/loader-1.4.0.md` guess "every fixed RVA ... is for another image" | A2 13/13 equal RVAs | replace with A2's finding (same layout, specific loader-owned sites changed) |
| P25 | overstated | E-09 `d2r-93847-addresses.md:3` "false" | A2 | only the stamp key is false |
| P26 | wrong | B3 s2 / E F6 "only run" | two monitor reports | two sessions, both hung (AppHangB1, A2) |
| P27 | missing | B1/C | 11 companions | one row each (gap 1) |

## 7. Extra runtime experiments (all on slot copies, town only)

- **X1** (B3-01, D-08): 1.3.1-layout mod toml plus a 26-page stash with items on pages 8-26. First 1.4.0 start: enter a game in
  session 1 without restarting. Hash and count `.d2i` pages before, after leaving, and after a second start.
- **X2** (D-04): a v5 character with more than 2.5M in the personal stash and more than 2.5M on one shared tab, on 1.4.0 with
  PD2R's cap off. Read `goldbank` after load and after save; then repeat with `shared_stash_gold_per_tab = 25000000`.
- **X3** (D-02): (i) a v6 altar item with core-events loaded but the altar part off; (ii) a v5 altar item with zero active pages.
  Record the message id and whether the load stops.
- **X4** (E-05): the last startup line of a 1.4.0 start that reaches the menu.
- **X5** (D-01): 1.3.1 opens a v6 character copy and a v6 stash copy. Hash both before and after; check whether the 1.3.1 restore
  UI lists a 1.4.0-made backup set.
- **X6** (hang): 1.4.0 slot start with the shim present versus the target route; then without mod plugins.
- **X7** (Q5): from an ABI 4 test plugin on 1.4.0, log the `serviceSize` of Network, Lifecycle and Widget, and query Stat (24)
  and Combat (23).
- **X8** (C-01): better-auras on 1.4.0: expect a hook report with `tick(REFUSED)` and every feature off.

## Not checked

- No unit tests or builds were re-run.
- The MPQ diff and the string collision scan were not redone.
- The `release/`, `downloader/` and harness code was read only at the cited lines.
- The `shared_stash_gold_per_tab` range was taken from the template text, not from disassembly.

# Lane C2: third-party companion plugins PD2R ships

Request `loader140-C2`. Audit only: nothing here is a fix. Closes coverage gap 1 of `v-review-2.md` (P27): the 11 companions in
`companions/manifest.json` that are not built from d2r-tools or PD2R source. The two d2r-tools companions (DPS Counter, Potion
Counter) are lane C (`c-companions.md`) and are not repeated here.

Sources (all read-only):
- PD2R `next` @562385d9: `companions/manifest.json`, `companions/config/`, `NOTICE.md`, `tools/install.ps1`, `tools/stray_companions.ps1`,
  `release.toml`, `.github/workflows/release.yml`, `docs/adr/0004-plugins-split-by-multiplayer-scope.md`, `docs/deviations.md`,
  `docs/features/{item-rules,core-rules}.md`, `plugin/` (comments that name a companion). Toolkit `release/companions.py` (fetch, overlay,
  `loader_settings` merge).
- Target install (loader 1.4.0-beta, game build 95032): loader log and mod plugin logs of the one session on 2026-12-02 10:25-10:26.
  **Label: one run, PD2R build installed 2026-12-01 (not the `next` build lane R installed in the slots); the session hung in Phase 11
  GameGraphics (CI-BIN-13), so nothing after plugin load (tables, game join) was reached.**
- Control A: Slot4 (loader 1.3.1, **same game build 95032**, lane R's build of `next`), session 2026-12-02 10:49 (R-SMOKE-C, reached a
  Hell town). Separates loader effects from game-build effects.
- Control B: baseline install (loader 1.3.1, game build 93847), session 2026-12-02 10:13, an older PD2R build (no Bind and Summon,
  older Pyre revisions). Separates game-build effects.
- PE facts of the installed DLLs (sha256, imports, version resource, the 4-byte ABI resource `RCDATA 1001`): scratch `C2\pe_facts.json`,
  script `C2\pe_facts.py`. No disassembly.
- Upstream: GitHub releases/commits of the repos the manifest names; d2rloader.net hub API (`/api/v1/hub/plugins/<slug>`) for the two
  hub entries. Checked 2026-12-02.

## 1. Inventory

All 11 are installed as **mod plugins** (`<mod>\d2rloader\plugins`, log tag `[mod]`, #1180); none is global. All are fetched at build
or install time by the toolkit's `companions.py fetch` (SHA-256 checked, never committed) and laid into the mod folder by `overlay`;
the release workflow fetches them into the `core` pack, so players get them bundled in the release 7z and through the launcher
(`release.toml` `companions = true`). `install.ps1` treats them as mandatory (#1188). Licenses per `NOTICE.md`.

| # | Companion (manifest name) | Author / source (manifest) | Pin | Hash in manifest | License (NOTICE) | ABI (PE) | SDK era / build it was made for | PD2R config shipped | PD2R depends on it for |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Pyre Loot Filter 1.3.1+rev.7 | PyreFly, `Pyre-Flies/D2R-Mods` release of 2026-11-16 (2nd build) | zip asset | zip `acc735aa...` | proprietary, redistribution of the pinned build | 4 | 1.3.1 era (version suffix); `filter_tables` copies 6 vanilla tables | `pyre-lootfilter.toml`, 7 `filter/pd2r-*.json` | the loot filter (ADR 0004); settings-host Esc > Loot Filter panel rows (`settings-host/rows.h`); `release.toml` preserves its toml |
| 2 | Pyre Stash Search 1.3.1+rev.7 | PyreFly, same release | zip | `4e115be2...` | proprietary | 4 | 1.3.1; checks D2RCore | none | stash search (ADR 0004); **its entry carries `d2rcore.stash.add_shared_tabs = 19` and `set_materials_limit = 255` for core-ui's stash pages** (manifest `_note`) |
| 3 | Item Roll Ranges 1.3.1+rev.61 | PyreFly, same release | zip | `88dee5a9...` | proprietary | 4 | "requires the qualified 1.3.1-beta build" (string) | none (entry sets `item_stat_ranges = true`) | tooltip roll ranges (deviations.md:195); settings-host row `display_always_show_ranges` |
| 4 | Controller QOL Updates 1.3.1+rev.100 | PyreFly, same release | zip | `2c7eac5e...` | proprietary | 4 | 1.3.1; admits native parts by D2RCore hash `2A868D01...` (the 1.3.1 D2RCore) | `controller-qol-updates.toml` | controller play (`docs/controller.md`), core-ui `controller_split`, `pad_modifier.h` |
| 5 | Buff HUD 1.3.1+rev.3 | `Pyre-Flies/d2rl-buff-hud` (version resource: MindH1ve) | tag `v1.3.1+rev.3` | `f6f65a0d...` | MIT | 4 | logs "D2R build 93847; PluginSDK 0.3.0/ABI 4" | none (+ `d2rl-buffhud.mpq` resource) | PD2 buff timers (deviations.md:194); **Shared** role (ADR 0004, 2026-11-03) |
| 6 | Left Click Auras 1.3.0 | `CelestialRayOne/d2rloader_plugins` | commit `92407254` (repo HEAD) | file `1d3878e8...` (matches installed) | MIT | 4 | "Built for D2RLoader 1.3.1 (Diablo II: Resurrected 3.3)" (string) | none (zip default) | Paladin aura client start/do: W15 cut in favour of it (core-rules.md:57, 180-181) |
| 7 | Cast Triggers 1.1.12 | RuffnecKk, d2rloader.net hub release `8af875b3` | hub release | `17b341ad...` (= hub sha256) | none stated | 3 | hub lists loader 1.3.1 | `ruffneckk-cast-triggers.toml` (`on_block stat_id = 379`) | skill on cast and on block (IR2 #237, item-rules.md:37, deviations.md:233); core-rules leaves D2RCore's dispatcher, relay pages and ItemIsType for it (`plugin.cpp:157-188`, `crushing_blow.cpp`, `thorns.cpp`, `item_prices.cpp`, `strikes.cpp`) |
| 8 | Bind and Summon 1.5.0 | yinyin333333, hub release `c21911af` | hub release | `a5ee55ba...` (= hub sha256) | none stated | **2** (loader treats as Shared) | hub lists loader 1.3.0 | none (zip `bindandsummon.toml`) | pet persistence across rejoin, corpse-free skeletons; core-rules `decoy.cpp`, `whirlwind.cpp` written around it |
| 9 | Ethereal Item Rules 1.0.3 | `RuffDood/RuffnecKk-D2RLoader-Suite` tag `v1.4.2` (suite version, not a loader version) | zip | `d48a200d...` | MIT | 3 | 1.3.x | `ruffneckk-ethereal-item-rules.toml` | set items rolling ethereal (item-rules.md:40) |
| 10 | Progressive Affixes 0.3.5 | same suite, `v1.4.2` | zip | `d3229d38...` | MIT | 3 | hub lists loader 1.3.1 | `ruffneckk-progressive-affixes.toml` | rare affix minimum (item-rules.md:40); core-rules `map_items.cpp:85-88` orders around it |
| 11 | Mercenary Drop On Hire 0.1.2 | `yinyin333333/D2RL-yin-Junk-Room` | commit `6bfd6674` (repo HEAD) | file `b3a0f58c...` (matches installed) | none stated | 4 | hub lists loader 1.3.1 | none | old merc's gear back on hire (item-rules.md:41) |

Roles: Buff HUD is Shared (ADR 0004); Bind and Summon is ABI 2, which the SDK README (394-396) treats as Shared. The others' roles
are in `PluginInfo::flags` and were not read (no RE). Every companion appears in the character plugin history (`.d2rl`), so the
history does not separate roles.

Strays seen in the target mod folder (not in the manifest): `<mod>\d2rloader\pyre-lootfilter-rev3.dll` (= rev.3 build) and
`pyre-lootfilter-rev7.dll` (byte-identical to the installed rev.7 plugin). They sit outside `plugins\`, so they are not loaded as
plugins, not covered by the trust hash (CI-SDK-08) and not moved by `stray_companions.ps1` (it scans `plugins\` only). No PD2R or
toolkit file names them. See C2-09.

## 2. Behaviour on loader 1.4.0 vs 1.3.1

Loader verdicts from the target loader log: "14 plugins loaded; 3 plugins failed; no memory patches." (CI-BIN-12). Control A: all 18
loaded, "D2R startup complete.". No companion caused a D2RCore integrity-watcher stop (CI-BIN-02): the two monitor reports of the
target give "unexpected process exit" in GameGraphics with no watcher reason, and the plugins that check D2RCore refused on their own
rather than write. Whether any loaded companion writes D2RCore later (Buff HUD has "D2RCore image/code unavailable" strings and a
"shared Core STATLIST_PostStatList bus"; Buff HUD, Bind and Summon, Cast Triggers, Progressive Affixes, Left Click Auras, Item Roll
Ranges and Stash Search import or name `VirtualProtect`) is untested: the session never got past graphics start-up.

| # | Companion | 1.4.0 target (own log) | Control A: 1.3.1, game 95032 | Control B: 1.3.1, game 93847 | Cause of the difference |
|---|---|---|---|---|---|
| 1 | Pyre Loot Filter | loaded; filter `pd2r-ultra-strict.json` loaded (83 rules), "Published Controller QOL visibility services", Floating Damage "layout guards matched", `/filter` pending UI queue, "Ready." | same, plus "/filter registration result=0" and "Enabled ground item labels on game join" (after join) | loaded (rev.3) | none at load; in-game untested |
| 2 | Pyre Stash Search | **failed**: "StashSearch: signature or D2RCore verification failed." | "initialized and BankPanel::Draw hook installed." | loaded (rev.1) | D2RCore changed (hash/fingerprint; CI-BIN-02, CI-BIN-05) or a BankPanel signature moved (CI-BIN-06); the plugin does not say which |
| 3 | Item Roll Ranges | **failed**: "unsupported D2RCore PE fingerprint; requires the qualified 1.3.1-beta build. No adapters installed." | "active linked-property/runeword source model admitted", `/alwaysshowrolls` registered | loaded (rev.56) | D2RCore PE fingerprint (CI-BIN-02, CI-BIN-05). The entry's `item_stat_ranges = true` is still applied (loader log `mod.toml.d2rcore.items.item_stat_ranges true`), so native ranges stay on |
| 4 | Controller QOL Updates | loaded with parts off: safety-check/bytes patch failed at 0x4ACE80 (Guided Arrow packet hook), 0x4BA0EF (pickup call-site guard), 0x18D960 (combat arbitration); IdentifyNative "refused=admission reason=core-hash-mismatch" (expects the 1.3.1 D2RCore hash); Cube native profile unavailable; ClientTransfer, CustomPage quick-transfer, StashFeedback, Ranges ("native query contract unavailable"), Aim ("Unreviewed core; refusing aim module") off; NativeInput profile rejected, XInput fallback. Still on: labels, menus, tab bar, belt, materials, client loot, shared bank remap, glyphs | every module on ("Aim Ready", "CustomPage ... bridge ready"); only settings rows refused by the host (B1 area) | every module on, NativeInput active | game code at those RVAs changed under 1.4.0 (CI-BIN-06; same D2R.exe as control A) and the D2RCore hash gate (CI-BIN-05) |
| 5 | Buff HUD | loaded: catalog ready (60 definitions), "loaded (D2R build 93847; PluginSDK 0.3.0/ABI 4)"; WARN "Blood Golem aura opt-out needs a 3.3 game build (this is 3.4.0)" | same WARN; after join: "widget enabled-state updates failed", "settings channel still not connected after 10 s" | no WARN; opt-out ready | the WARN is the game build (both loaders on 95032), not the loader |
| 6 | Left Click Auras | loaded, **features off**: safety-check failed at 0x12BB40 (controller skill confirmation), 0x437460 (aura timer), 0x433D20 (state applier thunk), each "does not match D2RLoader 1.3.1"; summary: left slot auras off, single emanation off, live level off, controller aura activation off, controller two auras off, level up/takeover in place off; only "move only clicks on" | all features on, "build 95032" | all on | CI-BIN-06 (a2 table: 0x433d20 detour form changed, 0x12BB40/0x437460 bytes changed) |
| 7 | Cast Triggers | loaded; "native activation is pending DataTablesLoaded; no fingerprint or hook ran during plugin load." Never reached tables (hang) | **inert**: "unit-stat event dispatcher signature mismatch; plugin refused." / "deferred native fingerprint rejected; plugin remains loaded and inert." | "active after DataTablesLoaded ... native fingerprint accepted" (on_block 379) | **game build 95032 already breaks it on 1.3.1** (not a loader effect); 1.4.0 outcome unknown, expected inert too (it also depends on D2RCore's dispatcher, CI-BIN-05) |
| 8 | Bind and Summon | loaded; log empty (BOM only) | loaded; log empty | not installed in that build | no evidence either way; it logs nothing on success |
| 9 | Ethereal Item Rules | loaded: "validating the non-deferred native fingerprint", then "loaded: enabled=true ... chance=5%; set=allowed" | identical | identical | none: its load-time fingerprint passed on 1.4.0 |
| 10 | Progressive Affixes | loaded: "validating the complete native fingerprint", then "active" | identical | identical | none at load |
| 11 | Mercenary Drop On Hire | **failed**: "Required mercenary hooks could not be committed." | "0.1.2 loaded." | loaded | D2RCore now replaces mercenary hire/replace (`HireMercenaryFromNpc`, `DestroyReplacedMercenary`; CI-BIN-05) |

## 3. Native overlap, upstream status, recommendation

Upstream as of 2026-12-02: **every pin is the newest build its source offers, and no source states loader 1.4.0 support.**
Pyre-Flies/D2R-Mods newest release is the pinned 2026-11-16 build (all assets "1.3.1+rev"); d2rl-buff-hud newest is `v1.3.1+rev.3`;
CelestialRayOne and yinyin333333 repo HEADs are the pinned commits; RuffnecKk suite newest release is the pinned `v1.4.2` (main has
later commits, none released for these two plugins); hub: Cast Triggers 1.1.12 (loader 1.3.1), Bind and Summon 1.5.0 (loader 1.3.0),
Progressive Affixes 0.3.5 and Mercenary Drop On Hire 0.1.2 (loader 1.3.1). So every 1.4.0 fix below is blocked on the author unless
PD2R replaces the feature.

| # | Companion | Native 1.4.0 feature (change-index) | PD2 parity difference that matters | Recommendation | Required? |
|---|---|---|---|---|---|
| 1 | Pyre Loot Filter | none (D2R's own filter exists on both loaders) | none known | keep; re-check in game (labels draw in the new plugin render pass, CI-LOG-10) | required feature, keep |
| 2 | Pyre Stash Search | none seen (a2) | stash search lost | keep the entry (it carries `add_shared_tabs = 19`); blocked on author for the plugin; if it is ever dropped, move its `loader_settings` first | required (settings); feature blocked |
| 3 | Item Roll Ranges | `item_stat_ranges` (both loaders; 1.4.0 "improved item stat ranges and runeword previews", configurable Show Item Ranges key, CI-LOG-04/05) | native shows ranges on Ctrl / right trigger; the plugin's extras are lost: actual values, named P/S tiers, stacked-damage details, the always-show toggle, QOL range override | for a 1.4.0 release: drop or keep-inert; move `item_stat_ranges = true` to another entry or the mod's own config before dropping; retire the settings-host row; update deviations.md:195 | required (docs/settings truth); plugin optional |
| 4 | Controller QOL Updates | native controller support only; no overlap with the lost modules | controller players lose native identify, aim, Cube controls, remote transfer, custom-page shortcut, stash feedback, native input (XInput fallback covers fewer pads) | keep (still useful), note the lost parts; blocked on author | optional (controller only) |
| 5 | Buff HUD | none (monster HUD is for monsters, CI-LOG-04) | Blood Golem aura opt-out gone on game 3.4 (both loaders) | keep; in-game check | required feature, keep |
| 6 | Left Click Auras | none | Paladin auras on the left button, as PD2, are gone (W15 was cut for this plugin) | keep; blocked on author; until fixed, deviations.md / core-rules.md:57 should say left-button auras are off on 1.4.0 | required for PD2 parity |
| 7 | Cast Triggers | no native skill-on-cast; SDK events exist (CI-SDK-22 item proc cast only observes procs D2R already runs; combat listeners are host-only, CI-SDK-23) | skill on cast (Ormus' Robes, every cast-skill item) and skill on block lost | blocked on author; **already broken on game 3.4 with 1.3.1**, so this is a release blocker for any 3.4 build, independent of 1.4.0 | required |
| 8 | Bind and Summon | none | n/a | keep; in-game check (pets on rejoin) | optional (QoL) |
| 9 | Ethereal Item Rules | none (CI-LOG-05 changes only stat rules) | none known | keep | required for item rules (IR) |
| 10 | Progressive Affixes | none (CI-LOG-14 rare-affix crash fix is a stability fix) | none known | keep | required for item rules (IR) |
| 11 | Mercenary Drop On Hire | `[d2rcore.player] drop_mercenary_equipment_on_hire` (1.4.0 only, default true, "Drop the old mercenary's equipment near you", CI-LOG-04) | likely the same (old gear on the ground at hire); a player who sets it false loses it; not on 1.3.1 | **superseded**: drop the entry in the first 1.4.0-only release; keep it while 1.3.1 is supported (it refuses harmlessly on 1.4.0); update item-rules.md:41 | required doc change; plugin optional |

## 4. Classification

| # | Companion | Class | Evidence | Confidence |
|---|---|---|---|---|
| 1 | Pyre Loot Filter | **at risk** (loads clean, in-game untested) | target log "Ready."; control A reaches join | medium (one run, other PD2R build, no game join) |
| 2 | Pyre Stash Search | **confirmed broken** | target log refusal; loads on both 1.3.1 controls | high |
| 3 | Item Roll Ranges | **confirmed broken / partly superseded** | target log refusal; native `item_stat_ranges` on | high |
| 4 | Controller QOL Updates | **partially functional** | 3 refused patches + 8 modules off vs all on in control A (same game build) | high for the list, medium for player impact (no pad test) |
| 5 | Buff HUD | **at risk** (loads; Shared; reads D2RCore; render pass changed) | target log loaded; WARN also in control A | medium |
| 6 | Left Click Auras | **confirmed broken** (only move-only clicks on) | target log, all features on in control A | high |
| 7 | Cast Triggers | **confirmed broken on game 3.4 (loader-independent); untested-blocked on 1.4.0** | control A inert; control B active; target never reached tables | high (3.4), n/a (1.4.0) |
| 8 | Bind and Summon | **untested-blocked** | loads on both, logs nothing | low |
| 9 | Ethereal Item Rules | **at risk (low)**: load-time fingerprint passed on 1.4.0 | identical logs on all three | medium |
| 10 | Progressive Affixes | **at risk (low)**: complete native fingerprint passed | identical logs | medium |
| 11 | Mercenary Drop On Hire | **confirmed broken / superseded** | target refusal; native key on by default | high |

## 5. Runtime requests for lane R (all town-only)

All need R-BLOCK-1 (trust prompt) solved and CI-BIN-13 (graphics hang) passed on Slot5; run the same steps on Slot4 as control.

- **RR-C2-01** Start Slot5 with the full set, enter a town, copy every companion log. Expect: Cast Triggers' DataTablesLoaded line
  (inert as on 1.3.1/95032?), Pyre `/filter` registration result, Buff HUD resolver line, Bind and Summon (empty is normal), no
  D2RCore watcher stop through join and 60 s idle.
- **RR-C2-02** Hang bisect (with B1's R-5): start Slot5 once with the 11 third-party DLLs moved out (backup, restore after), once with
  only them; record which start reaches the menu.
- **RR-C2-03** Item ranges: hold Ctrl over an inventory and a stash item on both slots; screenshot full frame and close-up. Expect
  native ranges on Slot5 without actual values/tiers; Item Roll Ranges' view on Slot4.
- **RR-C2-04** Merc hire in town: test character with a geared mercenary, hire a replacement from the town NPC on both slots; record
  where the old gear goes (native drop on Slot5, plugin on Slot4) and whether anything is lost.
- **RR-C2-05** Stash: open the stash on Slot5; confirm no search box and that the extra shared tabs (19) are still there.
- **RR-C2-06** Paladin test character in town: try to put an aura on the left skill slot (expect refused on Slot5, allowed on Slot4).
- **RR-C2-07** Loot filter: `cheat spawn` a few items to the ground in town, Alt; compare labels, colours, borders, sound, and that
  `/filter` answers.
- **RR-C2-08** Item generation: `cheat spawn` 30 high-ilvl magic and rare items (`typ` magic/rare) on both slots; count affixes
  (Progressive Affixes minimum) and ethereal set items; log lines of both RuffnecKk plugins after the spawns.
- **RR-C2-09** Buff HUD: check the HUD panel draws in town on Slot5 (render pass, CI-LOG-10) and its log has no "required service
  unavailable".
- Owner-only (out of town or a pad): Cast Triggers skill-on-cast/on-block, Bind and Summon pet restore on rejoin, Controller QOL with a
  controller.

## 6. Findings

| ID | Severity | Player impact | Root cause | Fix |
|---|---|---|---|---|
| C2-01 | **High** | Skill on cast (Ormus' Robes, every cast-skill item) and skill on block do nothing on D2R 3.4 builds, also under loader 1.3.1 | Cast Triggers' unit-stat dispatcher signature fails on game 95032 (not a CI ID: game update); on 1.4.0 also CI-BIN-05 | Required before any 3.4 release: Cast Triggers update from the author, or move skill-on-cast/on-block into core-rules again (revert of ADR 0004's 2026-11-04 decision). Escalate to the owner: this is outside the 1.4.0 delta |
| C2-02 | **High** | No stash search on 1.4.0 | Stash Search refuses D2RCore verification (CI-BIN-02/05) | Blocked on author. Required: keep the manifest entry or move `add_shared_tabs = 19` / `set_materials_limit = 255` before any drop, else core-ui's stash pages (S4 in d-saves-mp) lose their tabs |
| C2-03 | **High** (parity) | Paladin auras cannot go on the left button | Left Click Auras byte checks at 0x12BB40, 0x437460, 0x433D20 (CI-BIN-06) | Blocked on author; required: deviation row update until fixed (W15 was cut for this plugin) |
| C2-04 | Medium | Controller players lose native identify, aim, Cube, remote transfer, stash feedback, native pad input on 1.4.0 | QOL patch refusals and D2RCore hash admission (CI-BIN-05/06) | Blocked on author; optional note in `docs/controller.md` |
| C2-05 | Medium | Ranges still show (native) but without actual values and tiers; the always-show Options row does nothing | Item Roll Ranges D2RCore PE fingerprint (CI-BIN-02/05); native ranges CI-LOG-04/05 | Required with the 1.4.0 release: move `item_stat_ranges = true` off this entry or keep the entry, retire or hide the settings-host row, update deviations.md:195. Optional: drop the plugin |
| C2-06 | Low | none if native setting stays on (default true) | Merc hooks not committed: D2RCore owns hire/replace (CI-BIN-05); native `drop_mercenary_equipment_on_hire` (CI-LOG-04) | Superseded. Optional: drop entry once 1.3.1 support ends; required: item-rules.md:41 wording; verify RR-C2-04 |
| C2-07 | Medium | Unknown: Buff HUD, Loot Filter, Bind and Summon, Ethereal Item Rules, Progressive Affixes load but were never in a game on 1.4.0 | R-BLOCK-1, CI-BIN-13 | Required before release: RR-C2-01..09 |
| C2-08 | Medium (process) | Every 1.4.0 companion fix waits on five authors; no upstream build claims 1.4.0 | pins are already the newest; sources list loader 1.3.x | Required: track per author (issue per companion); the release cannot assume fixes arrive |
| C2-09 | Low | none (not loaded) | two stray loot filter DLL copies in `<mod>\d2rloader\` outside the manifest, the trust hash (CI-SDK-08) and `stray_companions.ps1` | Optional: find which install route wrote them; extend the stray sweep to `<mod>\d2rloader\*.dll` |
| C2-10 | Low now, High at MP | A companion that loads on one side and refuses on the other changes the Shared set; Buff HUD is Shared, Bind and Summon (ABI 2) is treated Shared | CI-LOG-03, SDK roles | See D-06 (one loader version per release). Optional: read the other nine roles from their `PluginInfo` (needs a load-time dump, not RE) |
| C2-11 | Info | Buff HUD's Blood Golem aura opt-out is gone on game 3.4 (both loaders) | game build, not loader | none for 1.4.0 |

## 7. Open questions

- Q-C2-1: Does Cast Triggers stay inert on 1.4.0 after tables load (RR-C2-01), and does PD2R target game 93847 or 95032 for the next
  release? C2-01's severity depends on it.
- Q-C2-2: Does any loaded companion write into D2RCore after join (watcher stop)? Buff HUD is the first suspect by its strings.
- Q-C2-3: Is native merc drop on hire identical to the plugin (placement, which items, gold)? RR-C2-04.
- Q-C2-4: Which install route wrote the two stray loot filter DLLs?

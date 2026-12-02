# Lane D: saves, custom pages, stash, TCP/IP and compatibility checks

Status: first full pass done (static + offline). Request loader140-D. Audit only: nothing here is a fix.
Change IDs are lane A1's ([change-index.md](../change-index.md)): `CI-SDK-nn` (SDK commit), `CI-LOG-nn` (changelog).
"Target" = 1.4.0-beta install, "baseline" = 1.3.1-beta install, "slots" = 1.3.1-beta on D2R 3.4.95032.
**F** = fact (file:line, command output), **H** = hypothesis.

## 1. Inventory

### 1.1 Saves and persisted state

| # | Feature | Repo / files | Where the data lives | Facility used |
|---|---|---|---|---|
| S1 | Extended save format | pd2-resurrected `mod.json` (`extendedSaves: true`), mod `d2rloader/config/d2rloader.toml` `[d2rcore.save_format] mode = "extended"`, [ADR 0003](../../../adr/0003-extended-saves-from-day-one.md) | `.d2s` (u32 at 0x04 = `0x44520000 \| version`) + `.d2rl` sidecar | loader save format |
| S2 | Sacrifice Altar custom player page (1x1, amulets only) | `plugin/core-events/altar_panel.cpp:45-46` (`PageId = "sacrifice-altar"`), `:485-512` (register, configure, item policy, grid binding), `:116-122` (policy: `amul` Allow, `SavedItemRestore` -> `RemoveOnly`) | items on a custom page inside the `.d2s` | `InventoryService::registerPlayerPage` / `configurePlayerPage` / `configurePlayerPageItemPolicy`, `PanelService::bindPlayerPageGrid` |
| S3 | Old Charm Inventory page (removed 0.2.x) | `tools/install.ps1:74,77` moves `d2rl-charm-inv.*` out; `CHANGELOG.md` ("empty it ... before updating") | was a custom page in `.d2s` | third-party page plugin (gone) |
| S4 | Extra shared stash tabs: Maps (page 15), tier pages 16-18 and 20-21, Bossing (19) | `plugin/common/stash_home.h:1-12` (page plan, needs `add_shared_tabs >= 19`), `core-ui/stash_affinity*.cpp`, `core-ui/stash_tabs.cpp` (rewrites the mod's `d2rloader.toml` key when lost, `:14-45`), `common/stash_toml.h`; companion manifest `loader_settings` `d2rcore.stash.add_shared_tabs = 19`, `set_materials_limit = 255` | shared stash `.d2i` (one file per savepath, every character) | loader setting `d2rcore.stash.add_shared_tabs`; `ItemService` `SharedStashWrite` capability, `sharedStashPage` moves (`core-ui/hotkeys.cpp:275`, `stack_split.cpp:279`, `stash_affinity.cpp:164`) |
| S5 | Stash gold 25,000,000 (personal and shared pool) | `plugin/core-rules/skill/stash_gold_cap.cpp:1-14` (design), `:56-116` (dispatch signature, handler-table slot `PatchBytes`), `:119-` (imm32 patch of the bank cap and of the shared-stash save-write check) | gold stat on stash units in `.d2s` / `.d2i` | native: byte patches + D2R client-command handler table slot |
| S6 | PD2 item state in items (corruption, map stats, appended stats, wide ids) | `core-events/corruption_roll.cpp`, `core-events/maps/native_map.h:42` (Cartographer map stats 564+ on saved items), merge id tables (append-only, ADR 0003) | item stat lists in `.d2s` / `.d2i` | extended item widths + itemstatcost schema check |
| S7 | Multispec per-character specs (d2r-tools) | `plugins/multispec/src/spec_store.cpp:21,60-150` | side file `<name>.multispec` beside the `.d2s` (savepath read from modinfo.json), atomic tmp/bak write | plain files; `Shared` plugin, `[d2rl] match = ["multispec.spec_count"]` (`multispec.toml:9-10`) |
| S8 | Cartographer automap memory | `plugins/cartographer/src/engine/automap_reset.cpp:144`, `automap_memory.h:57` | D2R's own `.map`/`.ma*` files | native |
| S9 | Hotkey config | `core-ui/hotkeys.cpp:100-102` | `core-ui-hotkeys.toml` (not save data) | file |
| S10 | Save path | `mod.json` `savepath: "PD2Resurrected/"`; slots rewrite it per slot (toolkit `testing/game_slots.py:582-614`) | `Saved Games\Diablo II Resurrected\mods\<savepath>` | D2R modinfo |
| S11 | Save tooling | toolkit `modkit/saves.py` (stat/skill edit, `.d2rl` re-hash, `finalize`/`recover`), `testing/save_edit.py`, `knowledge/saves.md` | edits `.d2s` + `.d2rl` | offline |

No PD2R or d2r-tools code writes the `.d2s` itself, has its own stash file (ADR 0003), or migrates save versions.
No code uses the new character-created event (CI-SDK-20); no native hook on character creation was found.

### 1.2 Network and multiplayer

| # | Feature | Files | Mechanism | Payload |
|---|---|---|---|---|
| N1 | Socket rules: client tells host its player unit id | `core-rules/socket_rules.cpp:181-182` (token `"PD2R2119"`, msg 1), `:256`, `:274`, `:319`, `:440-446` | `NetworkService` channel, `getPeerPlayer` | 4 bytes |
| N2 | Stash affinity: client tells host a tab is open | `core-ui/stash_affinity_parts/shared.h:77-78` (token `"PD2R2186"`), `watch.cpp:47,209`, `stash_affinity.cpp:170-176` | `NetworkService` channel in a `Client`-role plugin | 1 byte |
| N3 | Cartographer map sync | d2r-tools `cartographer/src/engine/map_sync.cpp:115,338,442,491-496,616`, `mapsync/mapsync.h:17-27` (`kMaxMessageSize = 224`, wire version 2 in token) | `NetworkService` | <= 224 bytes |
| N4 | Plugin-to-plugin services | `common/event_link.h`, `core-events/maps/native_open.cpp:75-84`, `core-ui/level_automap.cpp:265-276`, Cartographer `arena_service.cpp`, `map_behaviours.cpp`, `open_extra_service.cpp`, `room_populate_service.cpp` | `PluginCommunicationService` (versioned names `*.v1`) | in-process |
| N5 | Inventory padlock: drops body-slot client commands | `core-ui/inventory_lock.cpp:13,320,621` | native hook of D2R's server client-command dispatch (`PlrMsgDispatch`, 93847 `0x4f2fa0`, by signature), in a `Client` plugin | game commands |
| N6 | Shared stash gold pool | `core-rules/skill/stash_gold_cap.cpp:56-116` | finds the dispatch (same function, signature `48 8d 15 ?? ?? ?? ?? 4c 8d b2 ...`) and swaps one handler-table pointer (`PatchBytes`) | game command, size 0x11 |
| N7 | Map stack use | `core-events/map_events.cpp:496-499` | native hook of the use-item command handler, **fixed RVA** `0x4f40c0` with entry-byte check | game command |
| N8 | Server-to-client packets | `core-events/level_fx.cpp:52-81` (0x53 darkness, 0x2c sound), `map_events.cpp:147-153` (0x26 chat), `lucion_chests.cpp:85` | native packet senders | game packets |
| N9 | Plugin roles (host/guest match) | `core-rules/plugin.cpp:64`, `core-events/plugin.cpp:50` Shared; `core-ui/plugin.cpp:90` Client; d2r-tools: better-auras, cartographer, dps-counter, monster-count, multispec Shared; others Client | loader shared-plugin match | - |
| N10 | Config match | only multispec uses `[d2rl] match` | loader fingerprint | - |

## 2. Facility per feature and what 1.4.0 changes

**Save format (S1).** F: CI-LOG-02 "1.3.1 cannot read the next save". F: CI-SDK-15 / README "D2RLoader 1.4.0 uses extended
character version `0x44520006` and item version `6`. Earlier extended saves (`0x44520005`, item version `5`) still load.
They use the new format after the next save." F (lane D binary scan): the 1.3.1 `D2RCore.dll` holds the u32 `0x44520005`
35 times and `0x44520006` 0 times; the 1.4.0 one holds `0x44520005` once and `0x44520006` 4 times. Both carry
"Character save rejected: its save format is unsupported or disabled for this mod." and "Shared stash rejected: a page is
damaged or its save format is unsupported...". So: 1.3.1 -> 1.4.0 loads and migrates on the next save; 1.4.0 -> 1.3.1 is
refused (character). H (medium): the shared stash pages (each `.d2i` page carries `0x44520005` today, see section 3) are
migrated too, which would make the whole savepath's stash unreadable for 1.3.1 once any character saves under 1.4.0.

**Custom pages (S2, S3).** F: README at the pin (`03a5af9`) already described the 1.4.0 page model (lane A1: the pin is a
pre-release of the 1.4.0 SDK line). F: CI-SDK-15 "1.3.1 supports one custom player page without saved plugin ownership".
F (strings): 1.3.1 knows one page ("page-6"; "Character contains a custom page-6 item, but no custom player inventory
provider is configured."); 1.4.0 adds identity (plugin id + `logicalId`, scope not part of it), the Recovery copy
("Custom inventory items were removed because their plugin is not loaded. The original save has a recovery copy."),
"Cannot create a recovery backup..." (load stops), and the legacy rule ("Older extended save has custom inventory items
while more than one custom page is active." / "Make only the original custom page active. Load and save the character.
Then enable other pages.", id `legacy-custom-player-page-ambiguous`). `PageId` is stable and documented as never to change
(`altar_panel.cpp:45`). The page is installed by `InstallAltarPanel`, which runs only when the altar part is on; the
target log shows `core-events: altar off: game image differs` (see D-02, D-12).

**Shared stash (S4).** F: `d2rcore.stash.add_shared_tabs` and `set_materials_limit` exist in both loaders; the target
log reads `mod.toml.d2rcore.stash.add_shared_tabs 19` and `set_materials_limit 255`, and core-ui logs
`stash tabs: add_shared_tabs = 19 from the mod's d2rloader.toml`. New in 1.4.0 strings: advanced stash material code
(`TryInsertAdvancedStashMaterial`, `BC_ASSERT: low byte of itemData->advancedStashQuantity == 0`), "a shared stash page
of the player has no entry in the page list of the player". `SharedStashWrite` is a capability check already in PD2R code.

**Stash gold (S5, N6).** F: CI-LOG-04 adds `d2rcore.game_rules.shared_stash_gold_per_tab` (default 2,500,000); the target
log shows the effective value `2500000`; new string "%.*s: use a value from %lld to %lld (the gold that the stash can
hold)". PD2R raises the same cap to 25,000,000 by patching D2R's cap function and the shared-stash save-write check. H:
1.4.0 now owns (part of) this cap; the two may disagree.

**Native command hooks (N5-N7).** F: CI-SDK-11/12 add client and server command observers and wrappers; CI-LOG-03 "host/guest
message handling reworked with size/value/state checks"; new 1.4.0 strings "Host handler table: client command 0x%02X has
no handler. The command was dropped.", "Dropped a server command, because the native code cannot safely process...".
F: with the byte-identical D2R.exe (SHA-256 `a04cfaee...f30d`, target and Slot4), core-ui logs
`found PlrMsgDispatch at 0x4f2fa0` on 1.3.1 (Slot2-5) and `skipped PlrMsgDispatch: 0 matches` / `lock FAILED (the server
message dispatch: signature or bytes differ)` on the target. So 1.4.0 changes the dispatch bytes in memory.

**Plugin messages (N1-N3).** F: CI-SDK-09 raises `MaxPayloadSize` 224 -> 4096; `NetworkServiceRequiredSize` stays 64; new
results `LimitReached`, `AlreadyRegistered` (`network.h` diff). All our payloads are <= 224 bytes, so both limits hold.

**Multiplayer checks (N9, N10).** F: CI-LOG-03 "1.3.1 and 1.4.0 cannot join each other"; 1.4.0 string "The other game uses
D2RLoader network protocol %u, and this game uses protocol %u. Both players need the same D2RLoader version."; both
loaders carry "D2RLoader version mismatch", "shared plugin missing/changed", "ItemStatCost schema mismatch" and the
`d2rl.match` fingerprint strings. 1.4.0 also adds join checks on .ds1/.dt1, animdata, string keys and a Setup Checksum
(CI-LOG-03), and game recreation ("JoinRecreatedGame", "Recreated host is ready. Starting guest join.").

**Mod trust (CI-SDK-08).** Covers plugin DLLs and patch JSON only; config files (`d2rloader.toml` that stash_tabs.cpp
rewrites) are not hashed, so that rewrite does not cause a prompt (README "Mod plugins and the trust prompt").

### Save round trip, 1.3.1 -> 1.4.0 -> 1.3.1

| Step | Character `.d2s` | Shared stash `.d2i` | Custom-page items | Source |
|---|---|---|---|---|
| v5 save opened under 1.4.0 | loads | loads (H) | legacy items, no owner: given to the one active page; >1 active page -> load stops | F doc + strings |
| first save under 1.4.0 | rewritten as v6 (loader backup taken before the session's first save, 10 kept) | probably v6 (H) | gain owner id | F doc; backups F (`[d2rloader.backups]` in both installs) |
| v6 opened under 1.3.1 | refused | refused if migrated (H) | - | F CI-LOG-02 + binary constants |
| v6 opened under 1.4.0 with the page plugin missing | loads without those items, Recovery copy, warning | - | removed from the live save | F doc + strings |

Only a runtime test settles the stash migration, the exact 1.3.1 behaviour on a v6 file (refuse vs. hide vs. damage) and
whether a refused shared stash is left untouched or overwritten.

## 3. Offline experiments

All on read-only data; scripts in lane D's scratch folder (session scratchpad, outside the repos).

1. **Slot save headers** (`.d2s` u32 at 0x04, `.d2i` per page): every extended slot character of this project is
   `0x44520005` (85 files, newest 2026-12-02), plus 15 retail (`0x69`) ones; **no `0x44520006` anywhere** in the slot save
   folders (all mods). Slot `.d2i` files are also stamped `05 00 52 44` per page; the larger ones hold 26-27 page headers
   (`55 AA 55 AA`), i.e. stock + 19 added tabs. So no 1.4.0-written save exists to parse yet.
2. **D2RCore string diff** (keywords: page, recovery, stash, compatib, protocol, host, ...): 92 strings new in 1.4.0, 46
   gone (quoted in section 2). Version constants: section 2.
3. **Save config diff target vs baseline** (`d2rloader.toml`, mod config, modinfo): both installs use **the same savepath
   `PD2Resurrected/`**, hence the same save folder and the same shared stash. Target mod config: extended, `add_shared_tabs
   = 19`, `set_materials_limit = 255`; baseline mod config: extended, no stash keys (global `add_shared_tabs = 77`). Both:
   backups on, `retained_sessions = 10`, `shared_stashes = true`. 1.3.1 slot logs show the same mod/global split as the
   target (mod 19, global 0), so the logged precedence did not change.
4. **1.4.0 install for migration notes**: no readme or changelog file ships in the install root or `d2rloader/`; the
   only migration text is in D2RCore strings (quoted above). No `Recovery` folder exists under `D2RLoader Backups` yet.
5. **Target run logs (1.4.0, today)**: 14 of 17 plugins loaded; Pyre Stash Search ("signature or D2RCore verification
   failed"), Item Roll Ranges and Mercenary Drop On Hire failed. The installed PD2R build sees image `0x69a774a9` where
   it expects `0x6ab3782c` (the value the same D2R.exe gives on 1.3.1 slots), so almost every engine part, the altar page
   and the gold cap included, is off (D-12).
6. **Toolkit save tools**: `modkit/saves.py` and `testing/save_edit.py` read fixed offsets and do not check the version
   word; `knowledge/saves.md:126-142` already documents the `RD` marker and `0x44520006` as "not yet seen".

Not done: item-level parse of extended saves (layout undocumented, `knowledge/saves.md:104`); the production save folder
was not read (the header scan was refused by the permission system).

## 4. Compatibility table

| Feature | Classification | Evidence | Confidence |
|---|---|---|---|
| S1 extended characters, 1.3.1 -> 1.4.0 | at risk (expected to load and migrate) | CI-SDK-15, CI-LOG-02 | high (doc) |
| S1 extended characters, 1.4.0 -> 1.3.1 | confirmed broken (by design) | CI-LOG-02; no `0x44520006` in 1.3.1 D2RCore | high |
| Shared stash `.d2i` across versions | at risk | per-page `0x44520005` stamp; "Shared stash rejected" string | medium |
| S2 altar page, plugin active | at risk | API unchanged, identity = id + `logicalId` | medium |
| S2 altar page when the altar part is off | partially functional (items removed with Recovery on 1.4.0; load fails on 1.3.1) | `altar_panel.cpp:461-512` gate; target log "altar off"; strings | medium-high |
| S3 legacy charm-page items | at risk (pre-existing; 1.4.0 adds the multi-page stop) | strings | medium |
| S4 extra shared tabs 15-21 | at risk | key unchanged, log 19 | medium |
| S5 stash gold 25M | at risk (possible silent clamp to 2.5M) | CI-LOG-04, log `shared_stash_gold_per_tab 2500000` | medium |
| S6 item state (corruption, map stats) | at risk (item version 5 -> 6) | CI-SDK-15 | low-medium |
| S7 multispec side file | at risk, likely unaffected | plain file beside the save; Recovery copies the `.d2s` only (H) | medium |
| S11 toolkit save tools on v6 | untested-blocked (no v6 file yet) | section 3.6 | medium |
| N1-N3 plugin channels | at risk, expected compatible | V1 table unchanged, payloads <= 224 | medium-high |
| N4 plugin communication | at risk, expected compatible | no change found in this lane | medium |
| N5 inventory padlock (dispatch hook) | confirmed broken on target | `skipped PlrMsgDispatch: 0 matches` (1.4.0) vs found (1.3.1), same D2R.exe | high |
| N6 shared gold pool (dispatch signature) | at risk, likely broken | same function and signature family as N5; hidden by D-12 on target | medium |
| N7 use-item handler hook (fixed RVA) | at risk | fixed RVA + loader-owned host handler table string | medium |
| N8 native server packets | at risk | stricter guest-side checks (CI-LOG-03) | low-medium |
| TCP/IP 1.4.0 <-> 1.3.1 | confirmed broken (by design) | CI-LOG-03, protocol string | high |
| TCP/IP 1.4.0 <-> 1.4.0 | untested-blocked | needs a working PD2R build on 1.4.0 (D-12) | - |

## 5. Findings

| ID | Severity | Files / symbols | Root cause | Player impact | Confidence | Fix |
|---|---|---|---|---|---|---|
| D-01 | **Critical (data loss on rollback)** | `mod.json` `savepath`; both installs' modinfo `PD2Resurrected/`; slot save folders | CI-LOG-02, CI-SDK-15: one-way v5 -> v6 migration on the next save | A character saved once under 1.4.0 no longer loads on 1.3.1 (baseline install, slots, players who roll back). Target and baseline share one save folder and one shared stash, so playing on the target silently locks the baseline out of those characters (and probably of the stash). Loader backups (10 sessions) are the only way back. | high (character), medium (stash) | Required: keep 1.4.0 tests on copies or on a separate savepath; release note "no way back to 1.3.1"; owner check of the production folder. |
| D-02 | **High (item removal)** | `core-events/altar_panel.cpp` `InstallAltarPanel` (`:461-512`) | page registration is behind the image/engine gate; CI-SDK-15 removes items of a missing page provider | When core-events loads but the altar part is off (any unknown image, as on the target now), an amulet left on the altar page is removed from the live save (Recovery copy and warning on 1.4.0); on 1.3.1 the same character fails to load. | medium-high | Required: register the page and its item policy unconditionally (SDK only, no native need); gate only the panel and the confirm path. |
| D-03 | Medium (blocked load) | any second custom-page plugin next to the altar page | CI-SDK-15 / CI-LOG-08 legacy rule | A v5 character with custom-page items and two active pages does not load under 1.4.0 until only one page is active. Third-party page plugins (old charm-inv hand installs, global plugins) trigger it. | medium | Required for release: launcher/install keeps any other page plugin out for the first 1.4.0 load; release note. |
| D-04 | **High (silent gold loss risk)** | `core-rules/skill/stash_gold_cap.cpp` | CI-LOG-04 `shared_stash_gold_per_tab` (default 2.5M) is loader-owned now; PD2R patches the same cap natively | If the loader's per-tab cap wins over PD2R's patch, shared tabs over 2.5M can be clamped on load or deposits refused; PD2R's pool semantics (25M over all tabs) differ from the loader's per-tab rule. | medium | Required: test; then set `d2rcore.game_rules.shared_stash_gold_per_tab` in the mod config and keep only the pool wrap (or replace it with a client command wrapper). |
| D-05 | Medium (feature off) | `core-ui/inventory_lock.cpp:621` (`PlrMsgDispatch`), `stash_gold_cap.cpp:56-116`, `core-events/map_events.cpp:496-499` (`0x4f40c0`) | CI-SDK-11/12, CI-LOG-03: 1.4.0 reworks host command handling and changes the dispatch bytes | Padlock off on 1.4.0 (fact); shared gold pool likely off; map stack use hook at risk. No data loss seen. | high (N5), medium (N6, N7) | Required: move to `wrapClientCommand` (body-slot moves, gold transfer, item use) behind `HasNetworkServiceField(...ClientCommand...FieldEnd)`; drop the native dispatch hooks. |
| D-06 | Low now (offline alpha), High at MP | plugin roles (N9), companion set | CI-LOG-03 | 1.3.1 and 1.4.0 players cannot play together. Plugins that fail on one side's loader (three companions on the target) change the shared set; if any is Shared, the join is refused. | high | Required at MP: one loader version per release; launcher checks it. |
| D-07 | Low | N1-N3 | CI-SDK-09 | None expected; Cartographer caps itself at 224. | medium-high | Optional: Cartographer may use 4096 on 1.4.0, keeping 224 as fallback. |
| D-08 | Medium | `common/stash_home.h`, `core-ui/stash_tabs.cpp`; baseline vs target mod config | pre-existing config split, met by 1.4.0's stash code | The shared stash is shared by both installs; target writes 19 extra tabs, baseline 77 (global). Pages beyond what one install opens may be dropped there (unverified). 1.4.0's new advanced-stash material code meets `set_materials_limit = 255`. | low-medium | Test (R-D1). |
| D-09 | Medium (tooling) | toolkit `modkit/saves.py`, `testing/save_edit.py`, `knowledge/saves.md` | CI-SDK-15 | Save edits on a v6 file are unverified; tools do not gate on the version word. Any slot character lane R loads on 1.4.0 becomes v6 and leaves the 1.3.1 control. | medium | Required: tools accept only `RD` + version in {5, 6} (and refuse others) until v6 is verified; lane R works on copies. |
| D-10 | Low | d2r-tools `multispec` | - | Side file stays beside the save; a Recovery copy probably omits it (H). | medium | none |
| D-11 | Info | - | CI-SDK-20 | No PD2R creation hook to migrate. | high | Optional: use the character-created event for any future start items. |
| D-12 | **High (cross-lane, owner B1/A2)** | plugin image check (`core-*: ... image 0x69a774a9 (expects 0x6ab3782c, MISMATCH...)`) | loader 1.4.0 (unknown mechanism) | On the target, the same D2R.exe reads as another image, so the altar page (D-02) and the gold cap (D-04) are off today. | high (fact from logs) | B1/A2 to root-cause. |

## Runtime requests for lane R

Ordered by value. Always work on copies of slot test characters in a fresh savepath; never let a 1.3.1 control slot see
a file written by 1.4.0 except in R-D1 step 5.

1. **R-D1 round trip** (D-01, D-08, D-04). Copy one v5 slot character with its `.d2rl` and the slot's shared stash (26+
   pages, items on pages 15-21, 10M gold in the personal stash and on one shared tab if the cheat allows) into a new
   savepath on the 1.4.0 slot. (1) Before: SHA-256 of each file, `.d2s` bytes 0x04-0x07, page count of the `.d2i`
   (`55 AA 55 AA` count) and per-page version. (2) Load on 1.4.0: items, tabs 15-21, gold values. (3) Save and exit:
   same numbers again (expect `06 00 52 44`, look for a `.d2rl` version change at 0x04). (4) Loader log lines with
   "save", "stash", "page". (5) Copy the result to a 1.3.1 slot savepath: expect "Character save rejected" and record what
   happens to the stash file (hash before and after).
2. **R-D2 altar page** (D-02, D-03). On 1.4.0 with a PD2R build whose altar part is on: put an amulet on the altar page,
   save. Then load with core-events off: expect `custom-player-page-items-removed`, a file in `D2RLoader Backups\Recovery`,
   amulet gone. Then the same with a v5 character carrying an altar item and a second page plugin (SDK example
   `materials`/`trophies`) active: expect `legacy-custom-player-page-ambiguous` and no load.
3. **R-D3 new character on 1.4.0** (D-09). Create one; record `.d2s` 0x04-0x07, `.d2rl` header; run `modkit` save
   `stat` read (no write) on a copy; then one write on a copy and reload in game.
4. **R-D4 command hooks** (D-05). With a 95032-matched PD2R build on 1.4.0: core-ui log `PlrMsgDispatch` line,
   core-rules `stash-gold-cap: ... shared pool on|FAILED`, core-events map-stack hook line; use one map from a stack of 3.
5. **R-D5 TCP/IP same version** (D-06, D-07). Two 1.4.0 slots, host + join in town: join succeeds; core-rules socket
   channel connects (log), core-ui affinity tab-open message arrives, Cartographer `map sync` connect line. Then a 1.3.1
   guest to the 1.4.0 host: expect the protocol message; record its text.
6. **R-D6 MP sync of custom systems** (only after R-D5): socket a gem on the guest, open a Maps tab on the guest, open
   one map on the host; check guest view and host log.

## Open questions

- Has a character in the production PD2R save folder already been saved under the target (1.4.0)? If yes, the baseline
  install can no longer load it. Owner to check (`.d2s` bytes 0x06-0x07 `RD` and 0x04 `06`), lane D was not allowed to read it.
- Does 1.4.0 rewrite shared stash pages as v6, and what does 1.3.1 do with such a stash (refuse and keep, or replace)?
- Does the loader's `shared_stash_gold_per_tab` cap replace D2R's cap function that PD2R patches, or sit in front of it?
- Do any of the bundled companions register a custom player page (decides D-03 for every player)?

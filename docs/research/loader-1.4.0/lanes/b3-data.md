# Lane B3: PD2R data, softcode, strings, assets, config, install layout

Request `loader140-B3`. Audit only, static and offline. Revision: pd2-resurrected `next` 562385d9. Status: done (static);
runtime items are listed for lane R in section 6.

Paths: `<target>` = the 1.4.0-beta game copy, `<baseline>` = the 1.3.1-beta game copy, `<slot>` = a 1.3.1-beta game slot,
`<mod>` = `<game>\mods\PD2Resurrected`. Change IDs refer to [change-index.md](../change-index.md) (A1). A2's
`lanes/a2-binary.md` was still a skeleton when this file was written, so no A2 IDs are used.

Facts are marked **F** (file:line or command output, reproducible), hypotheses **H**.

## 1. Inventory of loader-dependent data features

| # | Feature | Where PD2R has it | Loader behaviour it relies on |
|---|---|---|---|
| D1 | Mod manifest | `mod.json` (name, savepath, `extendedSaves`), installed as `<mod>\modinfo.json` (name, savepath) and `<mod>\d2rloader\metadata.json` (schemaVersion 1, name, modVersion, description; **no `namespace`**) | mod selection, savepath, metadata log |
| D2 | Mod-local loader config | `<mod>\d2rloader\config\d2rloader.toml`, written by the installer from `companions/manifest.json` `loader_settings` (save_format extended, item_stat_ranges, add_shared_tabs 19, set_materials_limit 255); repaired at run time by `plugin/core-ui/stash_tabs.cpp:184-260`; parsed by `plugin/common/stash_toml.h` | per-mod overrides of `[d2rcore.*]` |
| D3 | Game tables as TXT only | `files/data/global/excel` (80 TXT in the repo; 157 installed, incl. the generated `base/` bank); no `.bin` | loader TXT compiler ("no custom BIN set") |
| D4 | Plugin custom table | `files/data/global/excel/d2rloader/core-ui/automap.txt` (1,423 rows, CRLF) for `CustomTableService` table `automap` of `core-ui` (`plugin/core-ui/level_automap.cpp:127,224-252`) | custom table path, strict TXT rules, mod overrides plugin default |
| D5 | Strings | 12 native string files under `data/local/lng/strings` (+ `strings-legacy`), numeric `id` per record, no namespace | native string loading; loader key numbering for its own and plugin keys |
| D6 | Layout overrides of loader-shipped files | `bankexpansionlayouthd.json`, `gameplayoptionspanelhd.json`, `data/hd/global/excel/desecratedzones.json` | resource order: active mod > plugins > loader > CASC |
| D7 | Plugin panel layouts shipped by the mod | `files/data/global/ui/layouts/aa-settings-host/lootfilterhd.json`, `.../core-maps/SacrificeAltar*.json` (unqualified `@LootFilter`, `@SacrificeAltarAction`, `@strClose`) | mod copy of a plugin layout path; string reference rules |
| D8 | HD assets | full `data/hd/model_lod_desc.bin`, characters, env (2.5D maps), items, missiles, objects, overlays, vfx, `data/hd/global/ui` | model LOD index, resource order |
| D9 | Native loader patches | none: no `<mod>\d2rloader\patches`; `<game>\d2rloader\patches` empty in all copies | n/a |
| D10 | Plugins in the mod folder | 17 DLLs in `<mod>\d2rloader\plugins` (4 own + companions), `d2rl-buffhud.mpq` beside its DLL, two helper DLLs in `<mod>\d2rloader\` root | plugin discovery, trust prompt (new) |
| D11 | Install and release layout | `tools/install.ps1` (mod-scoped plugins, refuses while the game runs, `install.ps1:51`), `release.toml` (packs, `preserve`, catalog `loader_versions`, `required_settings`) | loader version pinning, settings the launcher checks |
| D12 | Data the new native rules read | ItemStatCost op 13 damage stats, jewel/armor affixes, MonStats, desecrated zones, charstats start items | 1.4.0 native gameplay rules (CI-LOG-04/05) |

## 2. What 1.4.0 changes, per feature

### Loader-shipped data: `d2rloader.mpq` (target vs baseline)

**F** (extracted copies of both MPQs with the local MPQ extractor; 53 files in 1.3.1, 73 in 1.4.0):

- Removed: `data/d2rloader/fonts/blizzardglobaltcunicode.ttf`. PD2R does not reference it (`git grep` empty).
- New layouts: `charactercreatepanelhd.json` (+ controller), `pauselayout.json`, `pauselayouthd.json`,
  `pauselayoutgarden*.json` (+ controller), `vendorpanellayout.json`, `vendorpanellayouthd.json` (+ controller),
  `hudmonsterhealthhd.json` (+ controller, controller/pc), `controller/pc/handheld/mainmenupanelhd.json`; new sprites
  for the pause background and the monster life bar.
- Changed: `consolepanelhd.json` (2,959 to 14,982 B), `d2rloader.json` strings (378 to 419 records, all key-only).
- Unchanged byte for byte: `bankexpansionlayouthd.json`, `gameplayoptionspanelhd.json`, `desecratedzones.json`
  (SHA-1 identical in both MPQs).
- Against the native 95032 layouts the new loader copies add: pause `PausePanelMessage:RecreateGame`; vendor
  `VendorPanelMessage:RefreshTradeStock` and widgets `D2RLoaderRefreshStock`, `D2RLoaderTradeRefreshSlot`,
  `D2RLoaderTradeRepairSlot`; monster HUD widgets `MonsterLife`, `MonsterResistances`, `NormalMonsterBackground`,
  `UniqueMonsterBackground`; character create `CharacterModelDropdown` and `@d2r:`-qualified texts. No widget was removed
  (name diff shows only additions).

**Overlap with PD2R** (case-insensitive path compare of the loader MPQ against `files/data` and the installed mod): only
D6's three files. **No new collision in 1.4.0.** PD2R ships none of the new layouts, so the loader's 1.4.0 versions apply
on top of CASC for pause, vendor, character create and the monster HUD (CI-LOG-04, CI-LOG-09).

### Config (D2)

- **F** New global keys in 1.4.0 (target `d2rloader\config\d2rloader.toml` vs a 1.3.1 slot, parsed with `tomllib`):
  `d2rcore.game_rules.item_percent_stat_fix = true`, `shared_stash_gold_per_tab = 2500000`,
  `d2rcore.items.relocate_blocked_monster_drops = true`, `d2rcore.player.drop_mercenary_equipment_on_hire = true`,
  `d2rcore.stash.use_shared_gold_for_payments = true`, `d2rcore.gold.*` (enabled false), `d2rcore.shop.*`
  (stock_refresh_enabled false), `d2rcore.monster_hud.*` (enabled false), `d2rloader.advanced.ask_before_mod_extensions`,
  `trusted_mods`, `entity_pool_mb`, `custom_shader_cast_shadows`. The mod-local template adds `[d2rcore.fonts]`,
  `custom_character_models` and `[d2rloader.advanced] suppress_global_extensions`.
- **F** The target's `<mod>\d2rloader\config\d2rloader.toml` and its `.bak` (both 10:24, before the 10:25 session) are in
  the **1.4.0 template order** (stash section after player, `[d2rcore.gold]` last, 1.4.0-only comments). The `.bak`
  (core-ui's backup, copied with `CopyFileW`, which keeps the source's write time) has `# add_shared_tabs = 0` and
  `# set_materials_limit = 99` (commented defaults); the live file has `add_shared_tabs = 19`, `set_materials_limit = 255`.
  The 1.3.1 slot copy keeps a `[d2rcore.stash]` block with both values right after `[d2rcore.save_format]`. The mod's
  `save_format` and `item_stat_ranges` values survived in both.
- **H** (medium): 1.4.0's configuration sync re-rendered the mod-local file into its own template and did not carry the
  mod's active stash values; core-ui's repair (`stash_tabs.cpp:247,259`) then rewrote them. The 10:25 log then reads
  `mod.toml.d2rcore.stash.add_shared_tabs 19`. Alternative: the launcher's update wrote the file; it cannot explain the
  1.4.0-only comments. See B3-01.
- **F** The 1.4.0 startup log prints a "Settings" block with the global values (`add_shared_tabs 0`,
  `set_materials_limit 99`) next to the mod.toml values (19, 255); which one is in force needs the runtime (lane D covers
  the stash itself).

### Tables (D3, D4)

- **F** Compiler snapshot: `compilerRevision` 3 to **4**, `gameVersion` 3.3.0/93847 to 3.4.0/95032, `runtimeRevision`,
  `descriptorSetRevision`, `linkFormatRevision` unchanged (2) (`d2rloader\data\compiler\<ver>\manifest.json`, both copies).
  Note: 1.3.1 on the slots runs D2R 95032 with a 3.3.0 snapshot; 1.4.0 builds a 3.4.0 one.
- **F** 367 files in both snapshots; every BIN differs (header bytes), only one BIN changed size (`propertygroups.bin`).
  TXT differences 3.3 to 3.4: `propertygroups`, `runes`, `setitems`, `sets`, `uniqueitems`; **all headers identical**
  (md5 of line 1). PD2R ships its own `runes`, `setitems`, `sets`, `uniqueitems` and no `propertygroups` (3.4 adds one row
  there, game-side, not loader-side).
- **F** The 1.3.1 control (slot log) compiles PD2R as: "the mod has no custom BIN set", compiled-code BINs written,
  `Custom table ready: d2rloader/core-ui/automap (RotW, 1423 rows x 40 bytes, revision 1)`,
  `Compiled 189 tables from TXT in 578 ms: 22 game, 167 mod`.
- **F** The compiler validation messages (no final line feed, duplicate column, invalid column name, too many rows,
  different table schema, custom BIN set) exist in both binaries (string scan); no new TXT rule text found in 1.4.0.
- **F** The only target run of PD2R on 1.4.0 (`<target>\d2rloader\logs\d2rloader.log`, 10:25:59) ended in GameGraphics
  (monitor report: exit code `0xCFFFFFFF`, no exception context) before any table, string or sound phase. **No 1.4.0 table
  or string evidence exists yet.**
- CI-LOG-07 ("only the active mod can replace base game tables"): PD2R is the active mod; core-ui registers only its own
  path `data/global/excel/d2rloader/core-ui/automap.txt`, which the mod's copy overrides. Not affected (static).

### Strings (D5, D7)

- **F** Mod strings: 10,897 records, 10,781 distinct ids, max id 51,686, none above 65,535, 1,674 ids and keys not in
  95032; 118 duplicate keys and 116 duplicate ids (vanilla itself has 126/121). Free 16-bit slots after vanilla and mod
  ids: about 51,700. Loader 1.4.0 adds 419 key-only records (1.3.1: 378). **No loader key equals a mod key.**
- **F** The namespace, layout-reference and table-cell rules (README "Resources and Companion MPQs", LOCALIZATION.md) are
  already in the SDK at `bb0b48e` (1.3.1 era): not new. CI-SDK-13 changed only the numbering of custom keys (sorted,
  every non-original string takes a slot). PD2R has no namespace, no `namespace:Key` cells in any table (regex scan of
  `files/data/global/excel`), and its plugin code uses only `d2r:` keys (`plugin/core-events/map_events.cpp:130-143`).
- Pool-overflow message ("custom localization keys exceed the two-byte game table string pool") exists in both binaries.

### Assets (D8)

- **F** New in 1.4.0 (string scan): `.d2rlm` model packages, "Added %zu saved model LOD records to the model LOD table",
  `D2RLPixelShader` materials, cast-shadow option (CI-LOG-09). PD2R ships a full `model_lod_desc.bin` and no `.d2rlm`
  package or `<mod>\d2rloader\models` folder. **H** (low): merging saved LOD records into the table PD2R replaces is
  harmless while no package is installed.
- `hudmonsterhealthhd.json`: the 1.4.0 option text says "A mod that ships its own hudmonsterhealthhd.json keeps its
  layout". PD2R ships none, so with `monster_hud.enabled = true` the loader's bar replaces the native one.

### Install layout and trust (D10, D11)

- **F** (SDK README 213-258, CI-SDK-08/10): every `.dll` directly in `<mod>\d2rloader\plugins` (17 for PD2R) is hashed;
  first 1.4.0 start and every change of a DLL prompts; D2RCore holds the files open while the game runs. The helper DLLs
  in `<mod>\d2rloader\` root and `d2rl-buffhud.mpq` are outside the list. The target has `trusted_mods = ["PD2Resurrected"]`
  (owner set), so the target log says "loaded without a check"; players will see the prompt.
- **F** `tools/install.ps1:51` refuses to install while D2R/D2RLoader from that folder runs, so the lock does not hit the
  dev installer. The launcher's Update while PD2R runs would hit locked DLLs (lane E).
- **F** `release.toml`: `[d2rloader] version = "1.3.1-beta"`, `[catalog] loader_versions = ["1.3.1-beta"]`,
  `loader_from_game = true` (pins the official `D2RLoader.exe` found in `--game`), `required_settings` checks
  `d2rloader/config/d2rloader.toml` key `d2rcore.save_format.mode = extended`, `[packs] plugins` group = the 4 own DLLs.

### Data that 1.4.0 native rules now read (D12)

- **F** `item_percent_stat_fix` (target mod template comment): "true applies to ItemStatCost stats with op 1, and to stats
  with op 13 that change physical damage". PD2R ItemStatCost: op 1 = `skill_staminapercent`,
  `skill_passive_staminapercent`; op 13 damage = `item_maxdamage_percent`, `item_mindamage_percent`. Data that this rule
  now changes: ED (`dmg%`) on items without base damage together with flat damage, e.g. PD2R's ED jewel prefixes
  (Ruby, Realgar, Cinnabar, Rusty: `itype jewl`) socketed into armor with a flat-damage jewel, the unique "Protector's
  Stone", and rare/crafted non-weapons with both. The mod toml does not set the key, so the default **true** applies.
- Other defaults that are on and touch PD2 behaviour: `relocate_blocked_monster_drops`, `drop_mercenary_equipment_on_hire`
  (the native version of the companion "Mercenary Drop On Hire", which did not load on the target run),
  `use_shared_gold_for_payments`. Off by default: monster HUD, vendor stock refresh, gold pickup.
- Changelog-only rules with data inputs (CI-LOG-05): stat overflow clamp, poison/burn regen, Thorns duplicate fix, last
  Uber Ancient drops encounter loot, Identify limit; terror zone online/offline split (CI-LOG-15) next to PD2R's
  `desecratedzones.json` override. Prime evil threat, `decideAura`, `TownChanged`, `StartItem` need ABI 5 plugins: data
  alone does not trigger them.

## 3. Offline checks

| Check | Command / method | Result |
|---|---|---|
| Loader MPQ diff | local MPQ extractor on copies of both `d2rloader.mpq`, file list diff, SHA-1 of overlaps | 20 files added, 1 removed, 2 changed; 3 overlaps with PD2R, all unchanged in the loader |
| Path collision scan | loader MPQ paths vs `files/data` and `<target>\<mod>` MPQ folder, case-insensitive | no new collision |
| Layout message/widget diff | `onClickMessage` and widget names, native 95032 vs loader 1.4.0 | additions only (section 2) |
| Global/mod config diff | `tomllib` flatten, target vs slot | section 2 key list |
| TXT structure (loader rules we can check) | script over 80 repo and 157 installed TXT: final LF, duplicate header column, ragged rows | 0 issues |
| Custom table bytes | `automap.txt`: 37,527 B, 1,424 CRLF lines, ends with LF, 10 columns every row | same as on 1.3.1, where it loads |
| Compiler snapshot diff | `manifest.json` 3.3.0 (baseline) vs 3.4.0 (target) | compilerRevision 3 to 4; 5 TXT changed, headers same |
| String id/slot scan | script over mod, vanilla 95032 and loader `d2rloader.json` | fits; no key collisions |
| ED-with-flat-damage scan | script over magicprefix/suffix, uniqueitems, setitems | 4 jewel prefixes, 1 unique, 0 set items |
| Loader-side compiler | `d2rl compile` / `-compilebins` exist in the 1.4.0 binary (string scan) | **not run**: it runs inside D2RLoader with the game and writes BINs into the mod; no standalone compiler ships (no `D2RLCompiler` in the install) |
| `tools/pd2_diff.py` (table-diff gate) | `--scope alpha` | **not run to completion**: the audit worktree has no `pd2-data/` (exit 2). It is a PD2 parity gate and does not depend on the loader |

## 4. Compatibility table

| Feature | Classification | Evidence | Confidence |
|---|---|---|---|
| D1 manifest / metadata | at risk (low) | log reads all fields on 1.4.0; no `d2rloader.version` or namespace needed | medium |
| D2 mod-local toml | **at risk** | B3-01 | medium |
| D3 TXT compilation | untested-blocked | compilerRevision 4; target run died before tables | low |
| D4 core-ui custom table | untested-blocked | format unchanged, same rules text; CRLF accepted by 1.3.1 | medium |
| D5 strings | at risk (low) | slot scan fits, no collisions; no runtime proof | medium |
| D6 overriding layouts | at risk (low) | loader copies unchanged; new options may want panel entries | medium |
| D7 plugin layouts in mod | at risk (low) | rules unchanged since 1.3.1 | medium |
| D8 HD assets | at risk (low) | LOD merge new, no package installed | low |
| D9 patches | not applicable | none shipped | high |
| D10 trust prompt / locks | partially functional (UX) | B3-05 | high |
| D11 release metadata | **confirmed broken for a 1.4.0 release** (static config) | B3-04 | high |
| D12 native rules on PD2 data | at risk (balance) | B3-02, B3-03 | medium |
| New loader layouts (pause, vendor, char create, monster HUD) | at risk (low) | additions only; core-ui draws on vendor grids | medium |

## 5. Findings

| ID | Severity | Root cause | Finding | Player impact | Confidence | Fix |
|---|---|---|---|---|---|---|
| B3-01 | Medium | not in change-index (config sync; new 1.4.0 template keys CI-LOG-04) | The mod-local `d2rloader.toml` was rewritten into the 1.4.0 template with the stash values as commented defaults (`.bak` evidence); only core-ui's run-time repair put `add_shared_tabs = 19` / `set_materials_limit = 255` back | If core-ui does not load or its stash part is off (image check, B1), the Maps/Bossing/tier pages and 255 stacks fall back to 0 tabs / 99; each sync may cost one extra restart | medium (cause H) | Required after lane R confirms: the installer writes the keys inside the template's own `[d2rcore.stash]` section, and re-checks after the first 1.4.0 start |
| B3-02 | Medium | CI-LOG-05 | `item_percent_stat_fix` defaults to true and the mod does not set it: ED on non-weapons with flat damage (ED jewels in armor, Protector's Stone, rares/crafts) now counts | Damage above PD2 values; table-diff gate does not see it | medium (PD2's rule is the standard one: H) | Required decision: set `item_percent_stat_fix = false` in the mod toml (via `loader_settings`) for PD2 parity, or record a deviation |
| B3-03 | Low | CI-LOG-04 | Defaults on: relocated blocked drops, drop old merc gear on hire (supersedes the companion that failed to load), shared gold pays shops/repairs/hire | Small behaviour changes from PD2 | high (that they apply), low (impact) | Optional: choose per key in the mod toml; drop the merc companion if the native one is kept (lane C) |
| B3-04 | Medium (release) | version bump | `release.toml` pins loader 1.3.1-beta and `loader_versions = ["1.3.1-beta"]`; with `loader_from_game` a build staged from a 1.4.0 game would ship a 1.4.0 exe under a 1.3.1 label; saves made on 1.4.0 do not open on 1.3.1 (CI-LOG-02) | Launcher compatibility checks wrong or blocking | high | Required before any 1.4.0 release: bump both, decide whether 1.3.1 stays listed (lane D save break, lane E launcher) |
| B3-05 | Low | CI-SDK-08, CI-SDK-10 | 17 mod-folder DLLs trigger the trust prompt on the first 1.4.0 start and after each update that changes a DLL (the `plugins` pack moves every release); files are locked while PD2R runs | One prompt per update; launcher updates during play fail on locked files | high | Optional: release note line; launcher closes the game first (lane E) |
| B3-06 | Low | CI-LOG-04, CI-LOG-09 | 1.4.0 loader layouts now replace native pause, vendor, character create and monster HUD layouts under PD2R (Recreate Game, Refresh Stock slots, model dropdown) | New buttons appear; core-ui vendor-grid numbers and settings-host's loot filter route need a look | medium | Optional: eyeball; ship own layouts only if something breaks |
| B3-07 | Info | compilerRevision 4 | Table compile, custom table and string loading are unproven on 1.4.0 because the only target run stopped in GameGraphics | none known | n/a | Runtime check (section 6) |

## 6. Runtime requests for lane R

1. Startup on the 1.4.0 target slot with the PD2R build installed, then copy `d2rloader\logs\d2rloader.log`. Expect, as on
   1.3.1: `Custom table ready: d2rloader/core-ui/automap (RotW, 1423 rows x 40 bytes...)`,
   `Compiled 189 tables from TXT ...: 22 game, 167 mod`, `String tables loaded`, sound tables loaded, no
   "two-byte game table string pool", "too many rows", "custom BIN set" or "BIN was made for a different table schema"
   lines. Note the count if it differs from 189/167.
2. B3-01: before the first 1.4.0 start, copy `<mod>\d2rloader\config\d2rloader.toml` (1.3.1 layout, stash block at the
   top) and delete any `.bak`; after the start, diff the file, check for a new `.bak`, and grep `<mod>\d2rloader\logs\core-ui.log`
   for `add_shared_tabs was` / `set_materials_limit was`. Then start once more and repeat (does each start strip them?).
3. Second start: `Validated the current base compiler snapshot` and mod sounds load (first-start silent sounds rule).
4. Eyeball in town (screenshots, full frame + close-up): pause menu (Recreate Game row), Options panel D2RLoader entries
   (do the new options show beside PD2R's own `gameplayoptionspanelhd.json`), a vendor's trade window (item numbers from
   core-ui on the vendor grid, no overlapping Refresh slot), the settings-host Loot Filter entry still opens its panel,
   the Sacrifice Altar layout text not raw `@SacrificeAltarAction`.
5. B3-02: one fact check, no fight: in town, socket an ED jewel and a +max damage jewel into a helm (cheat spawn) and read
   the character's damage with `item_percent_stat_fix` true vs false in the mod toml.

## Open questions

- Q-B3-1: Does 1.4.0's config sync keep mod-written keys in any position, or only inside the template's own sections?
- Q-B3-2: Does 1.4.0 read the global or the mod value for `[d2rcore.stash]` when both exist (the log prints both)?
- Q-B3-3: Does the 1.4.0 options panel inject its new settings into a mod's own `gameplayoptionspanelhd.json`?
- Q-B3-4: Is PD2's own rule for ED on non-weapon items the standard one (owner or live PD2 check, #1914 rule)?

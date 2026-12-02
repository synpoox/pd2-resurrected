# Loader 1.4.0 change index (lane A1)

Shared technical index of what changed between loader 1.3.1-beta and 1.4.0-beta,
from the upstream PluginSDK history and the public loader changelog. Other lanes map
their components to the IDs here (`CI-SDK-nn` = SDK commit, `CI-LOG-nn` = changelog-only).

Sources (all read-only):

- Upstream PluginSDK clone `lanes/PluginSDK-upstream`, HEAD `27491ca`. Commands used:
  `git log v0.3.0..HEAD`, `git diff 03a5af9 HEAD -- include tests README.md`.
- Ecosystem pin: toolkit `third_party/PluginSDK` = `03a5af9` (in the audit worktree the
  submodule is not initialised; `git submodule status` shows `-03a5af9...`).
- Loader changelog https://d2rloader.net/changelog.html (fetched 2026-12-02; 1.4.0-beta
  dated 2026-12-02 on the page, 1.3.1-beta dated 2026-09-24; no intermediate versions).
  Changelog items are paraphrased; read the page for exact wording.
- https://d2rloader.net/docs.html (extension folder options only, nothing on D2RCore rules).

Confidence tags: **V** = verified from header/diff/README text (cited); **H** = hypothesis.
Neither the changelog nor the SDK is exhaustive: the loader can change behaviour that
neither mentions.

## 1. Commit list v0.3.0..HEAD (oldest first)

Tag `v0.3.0` = `bb0b48e` (2026-09-22). Ecosystem pin is `03a5af9`. Rows below the line
are NOT adopted by the ecosystem.

| ID | Commit | Date | Kind | Meaning |
|---|---|---|---|---|
| CI-SDK-01 | 717f727 | 09-24 | doc + comments | Rel32 patch source and target must be RVAs inside D2R.exe; plugin DLL or VirtualAlloc relay is not a valid target (1.3.1 already enforces). Native bytes may already be changed by the loader. |
| CI-SDK-02 | 9b06f39 | 09-29 | new API (appended) | Item details, widget getters/setters, input listeners. `D2RL_SDK_VERSION` 0.3.0 -> **0.4.0** (ABI stays 4). |
| CI-SDK-03 | 41e0c62 | 10-01 | new API + semantic | Custom player pages (README: up to 247 pages in extended saves, page ids up to 252); `ItemPreviewShowStatRanges`; missing page plugin -> recovery copy instead of load failure. |
| CI-SDK-04 | 8995b7d | 10-14 | doc-only | SECURITY.md. |
| CI-SDK-05 | 03a5af9 | 10-14 | new API (appended) | `WidgetService::getWidgetScreenRect` (offset 200, table 208 B). **Ecosystem pin.** |
| --- | --- | --- | --- | --- not adopted below --- |
| CI-SDK-06 | 21e956f | 10-15 | build-only | CMakePresets toolchain path. |
| CI-SDK-07 | 3ae9857 | 10-17 | doc / semantic | Plugin DLL import search rule; HTTP cookies. |
| CI-SDK-08 | bafb1b0 | 10-17 | doc + http.h comments | Async HTTP contract; mod trust prompt. |
| CI-SDK-09 | 4d62dc5 | 10-17 | constant + semantic | `Network::MaxPayloadSize` 224 -> 4096. |
| CI-SDK-10 | eeb7ba4 | 10-17 | doc-only | Trust prompt button "Always allow this mod". |
| CI-SDK-11 | 4f55227 | 10-18 | new API (appended) | Client command observers and wrappers (`client_commands.h`, NetworkService +4 fn). |
| CI-SDK-12 | fe8a8e3 | 10-19 | new API (appended) | Server command observers and wrappers (`server_commands.h`, NetworkService +4 fn). |
| CI-SDK-13 | c9e7fc2 | 11-06 | semantic + tool | String reference numbering rule; "treat every command as retried"; shader pack tool. |
| CI-SDK-14 | e931dfc | 11-06 | enum value (appended) | `Http::Result::BudgetExhausted = 13`. |
| CI-SDK-15 | f7528e0 | 11-16 | doc / semantic | Saved custom page ownership = plugin id + logicalId (scope no longer part of identity). |
| CI-SDK-16 | 28ab117 | 11-28 | new service | `ServiceId::ChatCommand = 22`. |
| CI-SDK-17 | 760c956 | 11-28 | enum value (inserted, VK order) | `Input::Key::Shift/Control/Alt = 0x10/0x11/0x12`. |
| CI-SDK-18 | 8c0f742 | 11-29 | new API (appended) + limit | `WidgetService::releaseHandle` (offset 208, table 216 B); handle cap 256 -> 16,384. |
| CI-SDK-19 | a8bdb40 | 11-29 | new service | `ServiceId::Combat = 23` (crushing blow, timed state). |
| CI-SDK-20 | f723a3f | 11-30 | new API (appended) + flag | Character-created listener (LifecycleService 56 -> 72 B); `ItemCreateFlag::StartItem = 2`. |
| CI-SDK-21 | 45b0b44 | 11-30 | enum value (appended) | `GameplayEventKind::TownChanged = 9`. |
| CI-SDK-22 | f78a211 | 11-30 | new API (appended) | Combat: item effect, proc cast, reflected damage, skill cost; burn/poison via timed state. |
| CI-SDK-23 | 1f417b4 | 11-30 | new API (appended) | Combat: per-type damage after resistance. |
| CI-SDK-24 | 720d237 | 11-30 | **ABI 5** + new service | `ServiceId::Stat = 24`; `decideAura` in reserved slot of `ProviderRegistration`; prime evil mark bits; `D2RL_PLUGIN_ABI_VERSION 5`. |
| CI-SDK-25 | 27491ca | 12-01 | doc-only | Aura callback also runs with `aura_enchanted_selection = "3.1"`. |

## 2. SDK revision vs loader version

- **1.3.1-beta (2026-09-24)**: changelog says SDK 0.3.0, ABI 4. Tag `v0.3.0` (`bb0b48e`,
  09-22) plus doc commit `717f727` (09-24, README says "D2RLoader 1.3.1 checks this range").
  Best match: `v0.3.0`..`717f727`. **V** (changelog + dates).
- **1.4.0-beta (dated 2026-12-02 on page; loader files 2026-12-01)**: changelog says SDK
  0.4.0, ABI 5, chat/combat/stat services, aura + prime evil, town + character-created,
  command callbacks, 4 KiB, BudgetExhausted-style memory limit, releaseHandle and 16,384
  handles, Shift/Ctrl/Alt. That is the full content of `27491ca`. Best match: HEAD
  `27491ca`. **V** for content, **H** that no unpublished loader-side change exists.
- **The pin `03a5af9` is a pre-release snapshot of the 1.4.0 SDK line**, not a 1.3.1 SDK.
  Its `version.h` already says `D2RL_SDK_VERSION "0.4.0"` with ABI 4 (since `9b06f39`).
  Item details, widget getters/setters, `getWidgetScreenRect`, input listeners and
  multiple custom pages are listed in the **1.4.0** changelog, not 1.3.1. **V**.
  Consequence (**H**, needs binary check): plugins built at the pin that require those
  fields may get a shorter table or `Unsupported` on a 1.3.1 loader (the game slots), and
  only work fully on 1.4.0.
- Doc inconsistency: README line 10 still says "Plugin ABI: 4" while version.h and README
  line 371 say 5. **V** (`README.md:10`, `:371`).

## 3. ABI contract

### Negotiation (V)

- `version.h`: `D2RL_PLUGIN_MIN_ABI_VERSION 2`, `D2RL_PLUGIN_ABI_VERSION 5` (was 4),
  new `D2RL_PLUGIN_ENCOUNTER_AURA_ABI_VERSION 5`. Roles ABI 3, HTTP ABI 4 unchanged.
- The plugin declares its ABI in the `.rc` manifest and `PluginInfo::abiVersion`; the loader
  rejects unsupported ABIs before loading the DLL; `PluginContext::abiVersion` carries the
  accepted ABI (README 380-382). `PluginInfo`, `PluginContext`, `PluginApi` (`context.h`,
  `lifecycle.h`) are **unchanged** in `03a5af9..27491ca` (not in the diff).
- Loader 1.4.0 accepts ABI 2..5 (changelog: "still accepts plugins that use ABI versions 2
  through 4"). Loader 1.3.1 accepts 2..4 (changelog: ABI remains 4). An ABI 5 plugin will be
  rejected by 1.3.1 (**H**, follows from max = 4).
- Each service has its own `AbiVersion` passed in `QueryService`; `Has<Service>Field`
  checks `serviceVersion == AbiVersion && serviceSize >= fieldEnd`. **Every service
  AbiVersion stayed 1** in this range (widgets, network, lifecycle, encounters; new ones
  also 1). So no ABI 4 plugin's QueryService breaks on a version number.

### Layout changes 03a5af9 -> 27491ca (V, all from `git diff`; removed lines are only appends or reformatting)

| Struct / enum | Change | Old -> new | Safe for ABI 4 binary? |
|---|---|---|---|
| `WidgetService` | `releaseHandle` appended | 208 -> 216 B | Yes (appended). |
| `NetworkService` | 8 fn appended at 64..120 | 64 -> 128 B | Yes. |
| `LifecycleService` | 2 fn appended at 56, 64 | 56 -> 72 B; `LifecycleServiceRequiredSize` redefined to 56 (same value) | Yes. |
| `Encounters::ProviderRegistration` | `reserved[2]` -> `decideAura` + `reserved` | 48 B, `decideAura` at 32 | Yes **only because** loader reads `decideAura` solely from ABI>=5 plugins (encounters.h comment; README 320). |
| `HeraldDecision` / `BossDecision` flags | new bits `1<<4` / `1<<1` | sizes 72 / 64 unchanged | Yes. |
| `Network::Result` | `LimitReached 16`, `AlreadyRegistered 17` appended | | Yes (old values identical). |
| `Http::Result` | `BudgetExhausted 13` appended | | A new value an ABI 4 plugin's switch does not know; treat as default/error. |
| `GameplayEventKind` | `TownChanged 9` appended | | Old listeners: see open question Q3. |
| `ItemCreateFlag` | `StartItem 1<<1` | `AllItemCreateFlags` grows | Yes. |
| `Input::Key` | Shift/Control/Alt 0x10-0x12 | numeric VK values, no renumbering | Yes. |
| `ServiceId` | 22, 23, 24 appended | | Yes. |
| `Network::MaxPayloadSize` | constant 224 -> 4096 | compile-time only | Yes; see CI-SDK-09. |

**Static verdict: an ABI 4 plugin built at `03a5af9` is binary compatible with loader
1.4.0 by the headers.** Every change is an append, a new enum value, a new service, or a
reserved field the loader gates by ABI. No field was inserted, reordered or resized, no
enum value renumbered, no callback signature changed, no service AbiVersion bumped.
What headers cannot prove (could break silently): loader-side behaviour changes in
section 4/5, a loader that fills appended fields in a table but returns a shorter
`serviceSize` than expected, and the D2RCore lock (CI-LOG-01), which is not an ABI matter
but can stop plugins that patch D2RCore.

## 4. Per-change semantics of existing APIs (V unless marked)

- **CI-SDK-01 patch targets.** Rel32 source and target must both be inside D2R.exe
  (`PatchCallRel32`, `PatchJmpRel32`, `MutationService::stageRel32Patch`). Native bytes may
  already be changed by the loader or other plugins; check expected bytes, identify live
  code via `DiagnosticsService`. Inline hook at function entry catches every caller.
- **CI-SDK-03 / CI-SDK-15 custom pages.** 1.3.1: one custom page, no saved ownership.
  1.4.0: many pages, saved ownership in extended saves (char version `0x44520006`, item
  version 6). Identity = plugin id + `logicalId`; scope no longer part of it. Page numbers
  can change with load order. Missing page plugin -> recovery copy in `D2RLoader Backups/
  Recovery`, then load without those items (inventory.h comment). Changelog: 1.3.1 cannot
  read the new save; items on a custom page need the original page plugin active until the
  character is loaded and saved once.
- **CI-SDK-07 DLL search.** Imported DLLs are searched only in the plugin folder, game folder,
  System32 (not PATH, not cwd). `LoadLibrary`/delay-load do not get this rule: use full
  paths. Non-plugin DLLs in `plugins/` are listed as skipped (README 188-198).
- **CI-SDK-08 / CI-SDK-10 trust prompt.** Mod-bundled `.dll` directly in
  `mods/<mod>/d2rloader/plugins` and `.json` directly in `.../patches` are hashed (path,
  size, SHA-256) into one extension hash. Prompt on first run and when files change.
  **D2RCore opens every listed file at start so other programs cannot change, rename or
  delete them**, re-hashes, and on mismatch loads **none** of the mod's plugins/patches.
  `trusted_mods` in `d2rloader.toml [d2rloader.advanced]` skips checks; "Always allow this
  mod" adds to it; `ask_before_mod_extensions = false` disables. Global plugins never
  prompt; `-server`/`-client-test` never prompt. Files loaded later by `LoadLibrary` are not
  covered (README 213-258).
- **CI-SDK-08 / CI-SDK-14 HTTP.** `timeoutMs` covers send to last body byte; callbacks on a
  loader worker thread, at most 8 worker threads; cancel returns `Busy` once response is
  queued or running; new `BudgetExhausted` result (response memory budget). HTTP only to
  localhost; HTTPS cannot redirect to HTTP.
- **CI-SDK-09 message limit.** Host/client channel payload 4096 B (1.3.1: 224). One message
  = one packet; same limit both directions; over limit -> `PayloadTooLarge`; byte-based
  rate limit -> `RateLimited`. Shared plugins must match host/client by id, version, ABI,
  scope and flags, so peers normally run the same build.
- **CI-SDK-13 strings.** All loaded custom string keys are sorted and numbered in that
  order (stable for the same package set); original IDs keep their slots. Keys registered
  after tables were read get no new numeric reference (key lookups still work); reloading
  data tables renumbers. Changelog: "Fixed numeric references to original strings; custom
  string keys get consistent IDs". **H**: any home-made code that cached numeric custom
  string IDs from 1.3.1 numbering may see different numbers.
- **CI-SDK-13 command wrappers.** Treat every client command as possibly retried by the host
  (result 4); wrappers may see the same command more than once. Unit updates with unit type
  >= 6 or too short are `Ignored` before wrappers.
- **CI-SDK-18 widgets.** One handle per distinct path, same path returns same handle; cap
  16,384 per plugin (256 before 1.4.0); at cap `findPanel`/`findWidget` return `Unavailable`.
  Released handle -> `StaleHandle`, value never reused. All widget calls on the UI thread.
- **CI-SDK-24 aura.** `decideAura` runs whenever the game assigns Aura Enchanted auras
  (incl. Herald/boss with policy, bound demons, reload of a bound demon); must be
  deterministic from `request->seed`. Invalid aura or non-Success keeps native. Runs with
  both `aura_enchanted_selection` "3.1" and "3.2" (default "3.2") (CI-SDK-25).
- **CI-SDK-24 prime evil mark.** Affects only the loader's prime evil threat rule, not other
  game code reading MonStats prime evil flag; lasts for the current game; boss mark covers
  clones.

## 5. New native capabilities (may duplicate, conflict with or supersede home-made hooks)

All V from headers/README unless marked. Map home-made hooks to these IDs.

| ID | Capability | Hook point / contract |
|---|---|---|
| CI-SDK-16 | Chat `/command` service | Client chat thread; names ASCII `[A-Za-z0-9_-]`, max 32 B, case-insensitive; **native commands take priority**; reply max 512 B to local system chat, sends no packet; registrations during load visible after load succeeds. |
| CI-SDK-11 | Client command (client->host) observers/wrappers | Observer on host game thread after the handler; wrapper before lower layers; limits 8 per plugin / 64 total observers, 8 per opcode / 64 total wrappers; outcomes Done/Rejected/PassThrough; flags Handled/Dropped/Ignored; owners Native/D2RLoader/Plugin. Return quickly, never block. |
| CI-SDK-12 | Server command (host->client) observers/wrappers | Same model on client game thread; e.g. `CorrectPathCommand` 0x2B max 50 points. |
| CI-SDK-19 | Crushing Blow / Open Wounds / timed state | `Origin`: Native, ItemCrushingBlow, MirroredBlades, ItemOpenWounds, ItemSlow, Burn, Poison. Damage in 8.8 fixed point; zero cancels; loader writes life, marks kill, shows overlay. Timed state runs after curse resistance/immunity, before existing state rule. |
| CI-SDK-22 | Burn (state 115) / Poison (state 2) | value = damage per frame (8.8), statId 74; Native refreshes only when value >= existing; UpdateExisting also writes lower; stacking poison = same source. Changelog also "Updated poison/burn regen" (CI-LOG-05). |
| CI-SDK-22 | Item effect (handlers 1..40) | Before handler runs; `Skip` stops it (returns 0). Argument = stat id bits 32..47, layer low 32. Mirrored Blades replaces handler 16 with its own rule. |
| CI-SDK-22 | Item proc cast (handlers 20, 21, 30) | Two calls: Pending (can Cancel) then Cast/Failed/Cancelled (read-only, all listeners). |
| CI-SDK-22 | Reflected damage (handlers 6, 10, 11, 12) | Before damage applied; set damage, cold duration, resultFlags (<= 0xFFFF). Changelog: "Fixed duplicate Thorns effects" (CI-LOG-05). |
| CI-SDK-22 | Skill cost (players) | Check then Payment phase, use the same rule in both; resource 6 life / 8 mana; Blood Mana flag; charged item skills send no event; client display uses its own code. |
| CI-SDK-23 | Per-type damage after resistance and absorb | One event per type with damage > 0 before resistance (also for immune targets); Physical/Fire/Lightning/Cold/Magic/Poison; attacker may be a missile or Invalid. |
| CI-SDK-24 | Stat rule service | Rule per stat id (0..32767), priority, unitMask, up to 8 dependencies; runs on the game thread calculating the stat; faulting rule changes nothing; no stat writes in rules. `readUnitStat` (Base/Effective/Native), `refreshUnitStat`, `setUnitStat` (server thread, server unit only; persisted like native). Changelog: final stat rules. |
| CI-SDK-24 | Encounter `decideAura`, prime evil mark | See section 4. **Requires ABI 5 build.** |
| CI-SDK-21 | Town entry/exit | `TownChanged` after the causing `LevelChanged`; currentValue 1 in towns (levels 1, 40, 75, 103, 109); first after LocalPlayerReady has previous -1; old loader returns `Unsupported` at registration. |
| CI-SDK-20 | Character created + StartItem | Synchronous on authoritative game thread after charstats start items, before first save; not for loaded characters; ItemService calls work in callback; `StartItem` marks item as a start item. |
| CI-SDK-17 | Shift/Control/Alt keys | VK 0x10..0x12 in input listeners/bindings. |
| CI-SDK-13 | Shader pack tool | `tools/shader_pack.py`, `shaders/d2rl_models_p.hlsli` for `.d2rlm` custom models (CI-LOG-09). |

Ordering/threading summary (V): combat listeners on game server thread inside the effect,
highest priority first then registration order, each sees earlier changes, host only (MP
clients do not run them). Stat rules: priority then registration order. Chat: client chat
thread. Command observers/wrappers: game thread of host (client commands) or client (server
commands). HTTP: up to 8 loader worker threads. Widgets: UI thread. Character-created:
synchronous game thread. Pointers in events valid only during the callback.

## 6. Changelog-only items (CI-LOG-*), 1.3.1-beta -> 1.4.0-beta

Paraphrased from the changelog. Items already covered by an SDK ID are not repeated.

| ID | Item | Why it matters for lanes |
|---|---|---|
| CI-LOG-01 | **Release launcher blocks direct changes to D2RCore.dll**; plugins/patches that change it or rely on replaced game code must be checked. | Any byte patch or hook into D2RCore, or into game code the loader replaced, is at risk. See section 7. |
| CI-LOG-02 | Extended save format changes; 1.3.1 cannot read the next save. Retail save format unchanged. | One-way migration of test characters. |
| CI-LOG-03 | TCP/IP: 1.3.1 and 1.4.0 cannot join each other; join checks also compare .ds1/.dt1, animdata.d2, string keys; four-character Setup Checksum; LAN Only; host/guest message handling reworked with size/value/state checks. | Mixed-version tests impossible; stricter message validation may reject odd packets. |
| CI-LOG-04 | New built-in gameplay options: Recreate Game, Show monster details (life, level, auras, resistances), Refresh Stock button in trade window, gold pickup range/while casting, shared stash gold for shopping etc., per-tab shared stash gold limit (`shared_stash_gold_per_tab`, default 2.5M), drop old merc equipment on hire, loot relocation toggle, configurable Show Item Ranges key. | Possible duplicates/conflicts with home-made monster info, vendor refresh, gold, stash and merc features. |
| CI-LOG-05 | Gameplay rule fixes: improved item stat ranges and runeword previews; ignored percentage item bonuses fixed (`item_percent_stat_fix = false` restores old); duplicate Thorns fixed; stat overflow now kept in 32-bit range; poison/burn regen updated; monster behaviour; only last Uber Ancient drops encounter loot; Identify limit removed. | Balance and test baselines may shift without any mod change. |
| CI-LOG-06 | Plugin and memory patch limits raised to 256; log explains active-mod selection. | |
| CI-LOG-07 | Plugins may replace resources with bundled files; active mod's files take priority; **only the active mod can replace base game tables this way**. | Global plugins replacing tables via bundled files may be refused. |
| CI-LOG-08 | Up to 247 custom inventory pages for extended-save plugins; four-character item codes; Warlock name for class id 7. | |
| CI-LOG-09 | `.d2rlm` model packages in `mods/<mod>/d2rloader/models`; custom player models; blink, MMD soft transparency, shadow control for custom shaders. | |
| CI-LOG-10 | Plugin text and drawings moved to a separate render pass independent of the debug interface. | Overlay draw order/visibility may differ (H). |
| CI-LOG-11 | Plugin key bindings follow default changes unless the player saved a custom one; bindings saved by 1.3.1 stay until reset. | |
| CI-LOG-12 | Developer console: Tab completion, hints; console clicks no longer reach the game; stricter value checks for cheats/spawn commands; locally run commands no longer accepted as remote cheats; `cubeinputs` puts the Cube in inventory. | Test tooling using `cheat` commands may hit stricter validation. |
| CI-LOG-13 | Startup: loader loading screen (logo videos removed), better logs, VC++ runtime check, separate crash reporter, plugin logs stay open for the session, D2R 3.4 support. | Plugin log files locked for the session (H for tooling that rotates logs). |
| CI-LOG-14 | Renderer pool 48 MiB; `entity_pool_mb` up to 2,040 MiB; crash fixes (floor item limit, oversized items, rare affixes, 256+ bone animations), memory leak, large 2D texture upload. | |
| CI-LOG-15 | Online and offline Terror Zone settings separated; difficulty and online Expansion conversion checks. | |
| CI-LOG-16 | Mod sound fixes; invalid sound references skipped; checks for missing HD fonts and shop inventories. | Silent skip may hide data errors. |

## 7. Restrictions on modifying D2RCore or loader-replaced game code

Everything the docs say (V):

1. Changelog 1.4.0: the release launcher now **blocks direct changes to D2RCore.dll**;
   plugins or patches that change that file or rely on replaced game code should be checked
   with their authors; the expanded SDK offers supported APIs instead.
2. README (CI-SDK-01): D2RLoader can change native function bytes before plugins load; other
   plugins can too; check expected bytes, identify live code (DiagnosticsService); an
   executable address does not prove behaviour or that call-through is safe.
3. Rel32 patches: source and target must be inside the D2R.exe image; plugin DLL functions
   and VirtualAlloc relays are invalid targets (1.3.1 already rejects).
4. Prime evil mark changes only the loader's own threat rule (loader-owned code).
5. Mod extension files are locked and hash-checked at start (trust prompt section).
6. `core_exports.h`: D2RCore ordinals 1-99 are "advanced" exports (unchanged in range).

Not stated anywhere read: what "blocks" means technically (integrity check of the file on
disk, of in-memory pages, or write-protection), and which game functions the loader
replaces. Both are for the binary lanes.

## 8. Open questions for binary/runtime lanes

- Q1. What does the 1.4.0 launcher block exactly: on-disk D2RCore.dll hash, in-memory
  write protection of D2RCore pages, or both? Does it also cover hooks placed in D2RCore by
  plugins at runtime (`installInlineHook` targets inside D2RCore)?
- Q2. Which D2R.exe functions does 1.4.0 replace or pre-patch (new in 1.4.0 vs 1.3.1)?
  Especially combat (crushing blow, open wounds, thorns, poison/burn), stat calculation,
  aura assignment, item effect handlers, gold pickup, vendor refresh. Home-made hooks there
  may now hit loader code.
- Q3. Do ABI 4 gameplay-event listeners that do not filter `kind` now receive
  `TownChanged` (9), or does the loader deliver new kinds only to ABI 5 plugins?
- Q4. Does loader 1.3.1 (slots) return the 208-byte WidgetService and the item-detail /
  multi-page fields that the `03a5af9` pin assumes? If not, pin-built plugins behave
  differently on slots (1.3.1) than on target (1.4.0).
- Q5. Does the 1.4.0 loader really fill appended service fields for ABI 4 callers (check
  `serviceSize` returned for Widget/Network/Lifecycle to an ABI 4 plugin)?
- Q6. Do the file locks on mod plugin DLLs break install-while-running flows and the
  toolkit installer? Do plugin logs held open for the session break log readers?
- Q7. Does "only the active mod can replace base game tables" refuse table resources
  bundled with global plugins (`d2rl-<id>.mpq`)?
- Q8. Did custom string numeric IDs change for our packages between 1.3.1 and 1.4.0
  (CI-SDK-13 sorting rule)?
- Q9. Does the stat overflow clamp (32-bit) or `item_percent_stat_fix` change any value our
  tables or plugins rely on?
- Q10. Does the stricter host/guest message validation or cheat-command validation reject
  anything our test harness sends?
- Q11. Commit `41e0c62` is titled "252 custom player page slots" but README:1078 and the
  changelog say 247 pages (last page id 252); README:10 still says ABI 4. Confirm the
  actual page limit and accepted ABI range from the binary.

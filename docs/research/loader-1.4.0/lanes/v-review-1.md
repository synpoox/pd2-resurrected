# Lane V1: independent review of lanes A1, A2, B1, B2

Request loader140-V1. Read-only review: no fix, no game start, no slot touched. Done 2026-12-02.

Severity classes for audit errors: **wrong** (the evidence says otherwise), **unsupported** (no evidence given or found),
**overstated**, **understated**, **missing** (not covered). "Confirmed" means I re-derived it from the cited source, log or binary.

## 0. Before anything else: the target logs come from a different build

The plugin DLLs in the target install's mod `d2rloader\plugins` (dated 2026-12-01 23:54) are not the build lane R installed and
B1 compiled from `next` 562385d9:

| DLL | Target install (bytes, SHA-256 prefix) | Audited build (lane R table) |
|---|---|---|
| aa-settings-host | 259,584, `94F22E7E325F7388` | 259,584, `54773F15F7427253` |
| core-events | 506,368, `EA3015DDBC75575C` | 505,856, `734446A95D24FCE0` |
| core-rules | 686,080, `8BCFDB40DC7A235A` | 684,544, `E7E80F2679E1C0B3` |
| core-ui | 472,064, `0E1FF268023A6510` | 473,088, `BF77A17B5851B442` |

Every B1/B2 statement of the form "the target log shows part X off/on" is evidence about that other build. Line-level claims
about 562385d9 are still right where I checked them (below), but the join "this line caused that log line" is **unsupported**
until either the target build's revision is identified or lane R reruns the audited build on 1.4.0. Settling: find the commit
that produced the target DLLs (build date 2026-12-01 late) and diff its plugin sources against 562385d9.

## 1. Evidence checks (critical/high findings and a sample of lower ones)

### Confirmed

| ID | Claim | What I checked |
|---|---|---|
| B1-01 | core-events `nativestats` crashes on 1.4.0 | `maps/native_stats.cpp` PlayerTick (182-193) calls `LevelOf(player)` before any map check; LevelOf (79-83) calls `Engine<..>(rva::UnitRoom)`, which is `imageBase + 0x34b440` with `imageBase == 0` off the known image (`d2r.h` 216-223, `d2r.cpp` Bind). The part's `uses` = {PlayerTick, GameCounter} both resolve, so `parts::SkipReason` installs it (target log: nativestats ON). The call is unconditional: an access violation at address 0x34b440 on the first server player tick, **in town too**. crash_guard only logs (VEH, never handles), so the game dies. |
| B1-01 (area) | `nativearea` same pattern | `native_area.cpp` LevelOf 57-61; DropItemAtHook (179) calls LevelOf first, then ItemIsEthereal, CorruptItem, SetItemSockets by fixed RVA. |
| B1-02 | core-ui `split` uses fixed RVAs | `stack_split.cpp` 226-242 (`rva::UnitStatEntries`, `rva::SetUnitStat`); `item_quantity.cpp` 182-183 `Engine<StatFn>(d2r::sig::UnitStat.rva)` (the `.rva` member, not the live entry); `cells.cpp` 120, `stacking.cpp` 11. The `plugin.cpp` 64-80 comment "split is SDK only (no RVA)" is false. |
| B1-03 | corruption and Ormus ring use fixed RVAs | `corruption_roll.cpp` 52-89 (B1 cites line 45: off by a few lines): UnitStat, CubeRecipe, CubeRecipeCount, ApplyCubeMod. `maps/ormus_ring.cpp` 42-55: CorruptItem, SendItem, ItemStorePage. |
| B1-04 | part counts | core-events 34 parts, 5 ON (nativestats, nativearea, nativeunique, anyamaps, ormusring), 29 off; core-ui 15 parts, 7 ON, 7 off, lock FAILED. Matches the target logs (with the section 0 caveat). |
| A2/B1 | 361 of 367 signatures, 0 from the cache | Target logs. The six misses recomputed from `signatures.h` and `cache_6ab3782c`: cache-only (no signature) DamageTypeStepSlot and RecordOffsets; code signatures not found PoisonApply (0x4518c0), PoisonApplyHook (0x4518c9), SpawnCheatKey (0x40fc39); Rip-kind PathSetTargetXY (0x342a50). 366 shared entries + RecordOffsets = 367; the cache has 366 rows. |
| A2 | PE facts | D2RLoader 1.4.0 stamp 0x6b0f6e7a, SizeOfImage 0x64a5000, DllCharacteristics 0xc100; 1.3.1 stamp 0x6ab3782c, 0x5643000, 0x8100; `.text` 0x1caf000 in both. D2R.exe stamp 0x6ad81202, `.text` 0x15dadc0 (smaller than the embedded image's code). |
| A2/B1 | D2RCore exports | 1.4.0: 902 (269 forwarders, 709 named, `GetLevelIdFromUnit` and `ApplyPoison` present); 1.3.1: 763 (269 forwarders, 612 named, no `ApplyPoison`). |
| A1 | SDK version range | upstream `version.h` (27491ca): minimum 2, ABI 5. The pin 03a5af9 is ABI 4. Removed lines in the include diff 03a5af9..27491ca are reformatting or appends only: ABI 4 layouts are prefixes of the ABI 5 ones. Upstream README line 10 still says "Plugin ABI: 4" while line 371 says 5 (A1's inconsistency note is right). |
| B2 | counts | core-rules: 126 `.cpp`, 63 rule macros, InstallInlineHook 26, HookBySignature 30, RedirectCall 44, PatchWrite* 27, PatchBytes 40, ScanUnique 83, VirtualProtect 8: all match B2. My count of fixed-RVA name uses is 194 including comments against B2's 170; not material. |
| B2 | bosses off on target | core-rules log: bosses 0/1, "umod 30 table entry is not a loader thunk" (`boss_aura.cpp` 127-134 expects `ff 25` within image+0x10000000). Merc gear installed, relay reserve held. |
| A2 | AnyaGiftExecute | 0x546cc0 in both the baseline (1.3.1) log and the target log. |

### Overturned or downgraded

| Where | Severity | Claim | Evidence | Correction / settling |
|---|---|---|---|---|
| B1 R-2 (drop trigger for nativearea) | **wrong** | "drop an item" triggers the crash | `DropItemAt` (0x444680) is the per-item treasure-class drop call, not the player's inventory drop | Trigger is a monster kill, chest or any TC drop. In town: a cube or vendor path that rolls a TC, else it needs out-of-town (owner) |
| B1 (rathmalife) | **wrong** | off because signatures are missing | DamageTypeStepSlot has no signature at all (cache-only), and the part has no `uses`, so it is off by the image guard | Reword: "off by the image guard; DamageTypeStepSlot is cache-only and will never resolve by scan" |
| B1-02 (StatService as the replacement) | **wrong** for core-ui | StatService replaces UnitStat/SetUnitStat in split | upstream `StatService`: `setUnitStat` works only on the server thread and on a server unit (client unit returns Unsupported); stat rules never apply to item stats. core-ui runs on client item units on the UI thread | Reads can move to a client-safe getter if one exists; the write path for split has no SDK equivalent. Keep signature-resolved natives (live `Entry.address`) for split |
| B2-08 (Rel32 API) | **overstated** | RedirectCall is hit by the 1.4.0 Rel32 change (CI-SDK-01) | `item/thunk_hooks.cpp` 39: RedirectCall stages its own bytes through `stageBytePatch`, not the Rel32 API | Not affected by CI-SDK-01. The real exposure is in the same file: ThunkSlotRva/SwapThunkSlot (section 5) |
| B1-06 (entity pool superseded) | **overstated** | the loader's entity pool supersedes `entity_pool.cpp` | core-events grows six pools (entity, renderer, json, object, jobs, texture); 1.4.0 covers entity and renderer (`entity_pool_mb`, log "HD entity pool initialized: 70 MiB") and newly exports InitializeEntityPool, RegisterObjectPool, RegisterUiSystemPool | "Partly superseded (2 of 6)". Double-growth of the entity and renderer pools on 1.4.0 is an open risk: memory diff in lane R |
| B1-05 (optional widget setters) | **understated** | widget setters can be used optionally | `item_quantity.cpp` 1-4: on 1.3.1 WidgetService is 64 bytes ("widget 1 (size 64, needs 208)") and OverlayService draws nothing | They work only on 1.4.0; on 1.3.1 the feature degrades. This is existing evidence for A1 Q4 |
| B2-03 / A2 (PathSetTargetXY) | **overstated** | the function at 0x342a50 changed | the signature is Rip-kind: a call-site pattern (`e8 ?? ?? ?? ?? 84 db 74 20 44 0f b6 45 d7`); a miss means that call site's bytes changed | Settle by reading the bytes at the old call site in a 1.4.0 dump; the callee may be intact |
| B2-07 vs A2 (crash vs hang) | **unsupported** (both) | the target "crashed" (B2) / "hung" (A2) | Windows Application Hang 1002 (AppHangB1) at 10:25:57 and 10:26:20; monitor exit 0xCFFFFFFF in Phase 11; loader log ends 10:26:03 with the entity pool line, about 21 s after start; no FAULT line | Evidence fits "window stopped responding and was closed" during first-run init. Neither crash nor hang is proven. Rerun and wait 5 minutes |
| A2 (start count) | **understated** | two 1.4.0 starts on the target | compiler cache written 10:23:44 and `loader-state.json` 10:24:55, before the two counted sessions | At least three starts; the first one's outcome (and whether a trust dialog was answered) is unknown |
| B1/B2 (root-cause attribution) | **overstated** | root cause is CI-LOG-13 ("D2R 3.4 support") | the game build inside the loader did not change (section 2) | Attribute to CI-BIN-04 (the header stamp the loader exposes changed) |
| B2 H1 | **wrong** | "stamp 0x69a774a9 set by 1.4.0, matches no file" | section 2: the value is in the 1.3.1 image's debug directory | Reword: it is the embedded game image's own link stamp, also present under 1.3.1 |
| A1 Q3 | **answered** | open: do ABI 4 listeners get TownChanged | a `GameplayEventListener` registers one `kind`; an ABI 4 plugin cannot name the new kind | No: answered from the header, close Q3 |

## 2. Root-cause claim (image stamp, guard, "same image")

**What the guard really keyed on.** `build_guard::Matches` compares the PE TimeDateStamp at `context->exeBase` with 0x6ab3782c.
0x6ab3782c is D2RLoader 1.3.1's own file stamp (header of the 1.3.1 executable). So the guard was always a *loader-build* guard,
not a game-build guard. On 1.4.0 the header stamp at `exeBase` is 0x69a774a9, the guard fails, `Bind()` leaves `imageBase = 0`,
and every `Engine(uint64_t)` call returns the bare offset. This part of the audit is **confirmed** and is the full mechanism of B1-01.

**Where 0x69a774a9 comes from.** In a memory dump of the 1.3.1 loader image (size 0x5643000), 0x69a774a9 occurs three times, at
0x20dc850/86c/888: the three IMAGE_DEBUG_DIRECTORY entries (CodeView RSDS type 2, type 12, type 13 POGO) in `.rdata`. RSDS GUID
`ecee7f67-668f-4869-837a-24aad1cfe4b7`, age 1. The only PE header in that dump is at 0, with stamp 0x6ab3782c and an empty
header debug-directory pointer. So 0x69a774a9 is the embedded game image's link stamp, already present under 1.3.1; 1.4.0
exposes the original header instead of the loader's. This **strengthens** A2's "same embedded game build" hypothesis and
refutes "not stored in any file / set by 1.4.0" (B2 H1; A2's wording only for the dump).

**Does 13/13 justify "same image"?** Partly. Supporting: the 13 sites A2 lists, 10 of the PD2R-log RVAs equal 1.3.1 RVAs written
in source comments (`pad_binds.cpp` 99/360, `hotkeys.cpp` 9, `stash_home.h` 216, `item_quantity.cpp` 147, `monsters_remaining.cpp`
15/21/23, `anya_maps.cpp` 2, `ormus_ring.cpp` 3), AnyaGiftExecute 0x546cc0 identical, and 361 signatures resolving. Limits: A2's 13
sites are partly from other plugins' logs (they include 0x44a9b0, 0x846170, 0x856220; the PD2R logs give 0x546cc0, 0x5e9ba0,
0x14751e0), 13 RVAs out of thousands is a sample, and bytes *do* differ at loader-owned sites (A2's own table). The honest claim
is "same game code layout, different loader patches on top": **overstated** as "code did not move" without that qualifier.

**Falsifiers.** (a) A 1.4.0 dump whose debug directory has a different stamp or RSDS GUID. (b) Any of the 361 scanned RVAs that
differs from `Cache6ab3782c`. (c) `.text` differences outside the loader-owned site list (compare the 1.4.0 dump's `.text` with
the 1.3.1 dump's, SHA-256 prefix `4a205f303962d9b4` at 0x1000 size 0x1caf000, masking A2's sites).

**Design consequence the audit misses.** A fix that adds `Cache69a774a9` keyed only on the game stamp would match every future
loader that ships the same game build, including ones that move loader-owned detours (A2's 0x433d20 example). Key known-image
trust on game stamp *and* loader build, or rely on the per-entry byte checks that `Entry.address` already gives. Prefer removing
`Engine(uint64_t)` calls over adding a second stamp.

## 3. Contradictions between lanes

| Topic | Lane X says | Lane Y says | Evidence supports |
|---|---|---|---|
| Target failure mode | B2-07: crash | A2: hang | Neither: AppHangB1 + 21 s session + no FAULT line = not-responding window closed. Possibly slow first-run init (section 1) |
| Origin of 0x69a774a9 | B2 H1: set by 1.4.0 | A2: embedded image stamp (hypothesis) | A2, now with direct evidence from the 1.3.1 dump's debug directory |
| ABI 5 needed for new services | B1-02/07/08, B2 §2.6: needs ABI 5 | A1: ABI 4 is layout-compatible | A1. `version.h` 18: ABI 5 added only the encounter aura callback (`decideAura`) and the prime-evil mark. Stat (24), Combat (23), ChatCommand (22), command observers, TownChanged, CharacterCreated, `releaseHandle` are services with their own AbiVersion 1 and no plugin-ABI gate in the headers |
| `split` uses RVAs | core-ui `plugin.cpp` comment: SDK only | B1-02: fixed RVAs | B1-02 (source) |
| rathmalife off reason | B1: missing signatures | target log: image guard | the log and `parts::SkipReason` |
| Mandatory `decideAura` | B2-02: mandatory migration | B1-08: ABI 5 is refused by 1.3.1 | Both true, so B2-02 cannot be "mandatory" while 1.3.1 is supported: it needs two builds or a 1.4.0-only release decision |
| Number of 1.4.0 starts | A2: two | file times | at least three |

## 4. SDK replacement recommendations

Checked against upstream headers at 27491ca. Rule: an ABI 5 plugin is refused by 1.3.1 (minimum/maximum check in the 1.3.1
loader), so anything that needs ABI 5 is a "1.4.0-only build" decision, not a drop-in.

| Recommendation | Data | Timing / thread | Side | Ordering | Verdict |
|---|---|---|---|---|---|
| StatService for core-ui split (B1-02) | unit stat get/set | `setUnitStat` server thread only | server unit only; rules skip item stats | n/a | **Not a replacement** for the client write. Keep natives, resolved by signature |
| StatService rules for core-events stats (B1-07) | stat value hooks | rules run in each process, client too | both | per-rule, unspecified across plugins | Usable for derived player stats; check that client-side evaluation does not double-apply what the server already applied |
| CombatService for crushing blow / curses (B2) | `CrushingBlowEvent` gives divisor, life, resistance, nativeDamage, damage | host only | server | `TimedStateEvent` runs *after* the curse resistance/immunity checks | Crushing blow: fits. Curse rules that change immunity or resistance *before* the check cannot use `TimedStateEvent`; keep the hook |
| ItemEffectEvent (B2) | handlers 1-40 can be skipped | host | server | n/a | Only handlers 1-40: PD2 effects outside that range still need hooks |
| `decideAura` for boss auras (B2-02) | `AuraDecision.auras[2]`, level 1-99, deterministic from the seed | encounter creation | server | ABI 5 only | The secondary aura applies only "for a Herald or with a policy": PD2's second-aura rule for plain bosses may not be expressible. Needs ABI 5, so 1.3.1 loses bosses unless two builds ship. Optional, not mandatory |
| TownChanged / CharacterCreated (B1) | event kinds | UI thread for gameplay listeners | client | one kind per listener | Fine; an ABI 4 plugin can register them if the service accepts the new kind values (test, see 6) |
| ChatCommandService (B1) | commands | | | conflicts with the loader console command set not checked | Optional |
| Native gold, shared stash, merc equipment options in 1.4.0 config (R-CFG-1) | config keys | | | can double-apply with PD2R's own rules | **missing** from B1/B2: map each new `d2rcore.*` key to the PD2R rule it overlaps (gold pickup, shared gold, `drop_mercenary_equipment_on_hire` vs merc gear, `monster_hud` vs core-ui monsters remaining) |

Mandatory vs optional: the only mandatory change is removing `imageBase + offset` calls (or restoring a valid `imageBase`). Every
service migration is optional and several are 1.4.0-only.

## 5. Coverage gaps

1. **Build identity** (section 0): the target DLLs are not 562385d9. Highest priority.
2. `item/thunk_hooks.cpp` ThunkSlotRva/SwapThunkSlot use `d2r::imageBase` and assume the `FF 25` thunk form. Users: `charms.cpp`
   149/155, `stash_stacks.cpp` 240-262. With `imageBase == 0` they compute wrong slot addresses; not in B2's list.
3. `boss_aura.cpp` reads the offsets UnitData, UnitType and UnitClassId without RecordOffsets; `anya_maps.cpp` reads ItType, ItCode,
   GameDifficulty the same way. Offsets survive (same game build) but nothing checks them.
4. `merc_rules.cpp` PatchMercGear: on a failed MutationService patch it shows a MessageBox and calls TerminateProcess. Combined
   with 1.4.0's `drop_mercenary_equipment_on_hire` and its integrity watcher, this is a possible hard exit not assessed.
5. Whether the 1.4.0 integrity watcher covers import-thunk slots that SwapThunkSlot rewrites.
6. `monsters_remaining.cpp` 233-236 copies live entry bytes for one of its three hooks only; the other two are not checked.
7. A1 Q4/Q5: `serviceSize` returned to an ABI 4 plugin on 1.4.0 for Widget/Overlay.
8. CI-LOG-10 (render pass) impact on core-ui drawing: no lane covers it.
9. The trust prompt (lane R R-BLOCK-1) is a shipping issue for players too, not only for tests: no PD2R lane covers the install
   and first-start flow.
10. The first 1.4.0 start (10:23-10:24) and what answered its trust dialog.
11. Legacy ABI handling in 1.4.0 (does it warn or refuse ABI 2-3 companions); chat-command name clashes with the loader console.

## 6. Runtime experiments needed

| # | Experiment | Settles |
|---|---|---|
| X1 | Dump the 1.4.0 loader image after start; read the debug directory (stamp, RSDS GUID), compare the 361 resolved RVAs with `Cache6ab3782c`, diff `.text` against the 1.3.1 dump masking loader sites | section 2 falsifiers |
| X2 | Start the target with the audited build (hash check first), answer the trust dialog, wait at least 5 minutes at the menu | crash vs hang vs slow first start |
| X3 | Join a town game with `nativestats` on, then with it off (off-file) | B1-01 in town; expect a FAULT at 0x34b440 |
| X4 | From an ABI 4 test plugin, QueryService Stat (24), Combat (23), ChatCommand (22) and register a TownChanged listener, on 1.4.0 and 1.3.1 | whether the new services need ABI 5 (section 3) |
| X5 | An ABI 5 test plugin returning `auras[1]` for a plain Aura Enchanted boss | whether PD2's second aura is expressible |
| X6 | Read the bytes at the PathSetTargetXY call site and at 0x342a50 in the 1.4.0 dump | B2-03 |
| X7 | Memory diff with core-events entity_pool on and off on 1.4.0 | double pool growth (B1-06) |
| X8 | Trigger `charms` and `stash_stacks` thunk swaps on 1.4.0 (town: stash) | gap 2 |

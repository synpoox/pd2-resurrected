# Lane V3: independent review of the decision documents

Reviewer lane V3. Audit only: no code changed, no game started, nothing posted. Read: migration-options.md, epic.md,
upstream-requests.md, remediation-classes.md, lanes/r-runtime.md (R1 and R2), v-review-2.md (corrections table), plugin code
(core-events off list), toolkit `shared/plugin-common` (build_guard, off_switch), the upstream SDK clone at `27491ca`, and upstream
issues #12, #14, #16, #17, #19, #20 (read-only). File names below are short: MO = migration-options.md, EP = epic.md,
UR = upstream-requests.md, RC = remediation-classes.md, RR = lanes/r-runtime.md.

## Findings

| ID | Document and line | Claim | Verdict | Evidence | Proposed correction |
|---|---|---|---|---|---|
| V3-01 | MO 100; MO 39-41; MO 266; MO 317-319; EP 20, 172-173 | Under option A a player who reaches 1.4.0 hits a fault on join that writes no save, so nothing is destroyed; the fail-closed fix must wait because it turns this "accidental stop" into a game that converts saves | wrong (premise) | The trust dialog has a "Start without plugins" button (RR 124-126). With PD2R data and no plugins the game runs and Save and Exit writes saves (RR 159). The stash page version changed with and without plugins (RR 338-339). The 18:05:40Z backup set, made by the no-plugin session, holds the version 5 originals, so that session converted the saves (RR 360, 365-366) | State that a converting path exists today through "Start without plugins"; keep the release order as harm reduction, not as the line that keeps saves safe; P1 must name that button |
| V3-02 | MO 225-227, 265; EP 18, 107-113 (M-TK-05) | Key the image guard on the debug record both images share, plus per-site byte checks; a loader update then only disables the sites the loader took over | unsupported as a safety claim | Same RSDS record in both images (RR 321-324), yet 1.4.0 rewrote 578,518 bytes in 8,511 ranges (RR 207-213) and redirects 3,229 call sites (RR 216-218). Upstream #16 reports whole functions turned to `int3` while call sites stayed. The guard exists so that "a D2R or D2RLoader update must never make the plugin patch random code" (`build_guard.h` 1-8). An RSDS key cannot tell loader builds apart, so every future loader build passes it and only 16-byte entry checks remain; record offsets (`RecordOffsets`) and callees deeper in a hooked function are not covered (RC 47-48) | Keep a list of accepted loader stamps and fail closed on an unknown stamp; use the RSDS record only to pick the address set and the cache key |
| V3-03 | EP 107-115; MO 431-471 | The new guard is a toolkit design task | missing decision | AGENTS.md: "Plugins keep the ADR 0004 image check: on an unknown PE stamp they load, log it, and leave every part off." M-TK-05 as written drops that rule for any loader with the same game build | Add an owner decision: change the image-check rule or keep fail-closed on unknown stamps |
| V3-04 | MO 27, 204, 270, 335; EP 21 | On 1.4.0 an ABI 4 plugin "gets" the ChatCommand, Combat and Stat services; the service question is answered, so stage 2 needs no upstream answer | overstated | R2-6 logged the query result and `serviceSize` only; the probe has no hooks and calls no function (RR 371-395). Network size 128 does cover every wrapper field (`network.h` 945-976), so the table is there. Not shown: a wrapper call, a Combat listener that fires for an ABI 4 plugin (`combat.h` 398-405), the `TownChanged` kind (`lifecycle_events.h` 107-112: a loader without it answers Unsupported at registration), or fields the plugin passes in. The loader already gates one plugin-passed field by ABI (`encounters.h` 157-158, `decideAura`), so size checks alone do not prove the rest | Say "the tables are served"; extend the M-TK-04 probe to register one listener per service, one `TownChanged` listener and one client command wrapper on 1.4.0 |
| V3-05 | MO 312-313; MO 146 | If new players can only get 1.4.0 they "cannot play PD2R at all" | overstated | "Start without plugins" runs PD2R data on 1.4.0 (RR 159); the premise that 1.3.1 cannot be obtained is a working assumption (MO 74-75, decision 4) | "can only play PD2R data without its engine parts, and that converts saves"; mark the dependence on decision 4 |
| V3-06 | MO 338 | Save protection "does not exist" | overstated | The loader's backup keeps the version 5 originals from the first 1.4.0 save (RR 365-367); the ten-session rotation is static only | "only the loader's rotating backup exists" |
| V3-07 | EP 47; EP 330-336 (M-LA-03); MO 397 (P10) | A player who starts PD2R on another loader version has a copy of the save folder from before that start | overstated | M-LA-03 copies only when the launcher runs. On 1.4.0 the launcher blocks Play (MO 71, E-06), so 1.4.0 players start D2RLoader directly; a player who never opens the launcher after updating gets no copy | Narrow the done-when to launcher starts, and add the loader backup and the notes as the cover for direct starts |
| V3-08 | MO 464-467 (decision 17) | The off list would switch the same parts off on 1.3.1 too ("not tested") | holds | `core-events/plugin.cpp` 163 reads the list from `context->pluginConfigPath` with no loader or image condition; `off_switch.cpp` 22-30 builds `<config name>-off.txt`; `parts.cpp` 13 marks the part off. The plugin id `core-maps` is the same under both loaders (b1-plugins 41). On 1.3.1 it would turn off native map stats, native area and the Ormus ring that work there | Replace "not tested" with "by code"; note the log names the file `core-events-off.txt` (plugin.cpp 165) while the file read is `core-maps-off.txt` (RR 301), so support text must name the real file |
| V3-09 | MO 190-191 | 30, 13 and 7 parts are off and "expected to return with RC-01" | overstated | Three of them (wanderer, mercai, descdam) are off because `RecordOffsets` has no signature (RR 275-277); they need RC-03. RR names 29 core-events parts against its own count of 30 (RR 275) | "return with RC-01, except three that need RC-03"; recount core-events |
| V3-10 | MO 24; MO 351 | Same debug record, so same game build; start in 7.3 s with 17 plugins; no integrity stop | holds | RR 321-324; RR 438; RR 291 | none |
| V3-11 | EP 185-187, 397-398; EP 231 | Stage 1 passes when the detour count equals the control's minus the sites "listed as loader-owned or unresolved" | missing criterion | That wording lets the six unresolved addresses ship as a list; M-PD-08 (RC-03) is "required" but is not in M-PD-12's blocked-by and not in the stage 1 criteria | Add "M-PD-08 done, or each unresolved address a listed deviation approved by the owner" to stage 1 and to M-PD-12's blocked-by |
| V3-12 | EP 392-413 | Stage 1 criteria | missing criterion | The fail-closed checks (target without off list, wrong-identity fixture) sit in stage 0 only (EP 384-386); stage 1 re-keys the guard (M-TK-05) and those checks are not repeated | Add to stage 1: a fixture with changed bytes at one site turns off only that part; an unknown loader stamp keeps every part off (if V3-02 is taken) |
| V3-13 | EP 166-174 (M-PD-05) | Blocked by M-PD-04 only | wrong order (minor) | Its done-when needs a target join, save and exit; `start` times out and clicks fail on 1.4.0 until M-TK-01 (RR 167-168) | Add M-TK-01, or state the check is keys-only by hand as in R2 |
| V3-14 | EP 289-295, 330-336; RC 13 | M-PD-21 and M-LA-03 are required | sub-issue without root cause | R2-EXIT-1 has no RC row ("not yet classified", RC 13); M-LA-03 cites no RC though it is RC-24's protection | Add an RC row for R2-EXIT-1; tie M-LA-03 to RC-24 |
| V3-15 | EP 366-368 | Critical path about 20 working days | holds, roughly | Sizes on the path add to about 18 to 25 days in series; M-PD-08 and M-PD-21 are left off the path although stage 1 needs them | Add both, or say why they run beside it |
| V3-16 | RC 26-28 | "No PD2R plugin has run on 1.4.0 (R-BLOCK-1)" | wrong (stale) | R2-1 ran all 17 plugins on 1.4.0 (RR 263-292); RC 9 itself cites R2 | Rewrite the evidence-level paragraph after R2 |
| V3-17 | UR 63, 254, 297; UR 20, 243 | Question 1 (new services for ABI 4) is "pending runtime" and ranks second | wrong (stale) | Settled by R2-6 (RR 380-395); MO 299 and EP 446 already drop it. UR worked in only R2-1 to R2-4 | Move question 1 to "answered", drop it from the ranking (V3-04 limits stay) |
| V3-18 | UR 312 against MO 265 | RC-01: "Reading the PE stamp works today" against "key on the debug record" | inconsistent | The two decision documents recommend different guard keys | Pick one; V3-02 argues for the stamp list |
| V3-19 | UR 159-161 (#16 draft, point 4) | Suggest the debug record as a candidate `gameImageId` | reads as conflicting | #16 test note 5 asks that `gameImageId` differ between the two loaders; the record is equal in both | Ask for a separate game-build id beside `gameImageId`, or drop the candidate |
| V3-20 | UR 152-158 (#16 draft, points 1 and 3) | Additions to #16 | partly duplicate | #16 already asks lookup by call site or original entry (proposed `FindByRva`, test note 2) and lists watcher tolerance as an undocumented fact with "the integrity watcher treats a registered wrap as legitimate" | Keep only what is new: entry jumps without a thunk, a `kind` field, and the D2RCore import-table stop |
| V3-21 | UR 177-178 (#20 draft, point 2) | "With the trust dialog or an error dialog open, terminating either process as the same user is refused" | unsupported | R-PROC-1 was seen once, with the trust dialog open, on one pid; the error dialog of R-SMOKE-T2 closed normally and the forced path was not tried again (RR 139-144) | "Seen once with the trust dialog open"; drop "error dialog" and "either process" |
| V3-22 | UR 171-176 (#20 draft, point 1) | "Same findings in another test setup" | needs a check before posting | #20 says that reporter's harness ran on 1.4.0 and its clicks failed on the window title; ours is ended by the integrity watcher (RR 158-164). Different failures | Say how our setup differs before claiming the same finding |
| V3-23 | UR 49-56, 58, 64 (top five ranked items) | #16 already requested; #20 and #19 already requested; UR-4 new; UR-3 contract limit | holds | #16 body parts 1 and 2; #20 body; #19 and #17 titles; `encounters.h` 157-158 and `version.h` 18-19; `network.h` 227 | none |
| V3-24 | MO 141-148 (4.1) | C costs about 45 days, close to B | overstated in C's favour | The doubled check set is a running cost per release (EP 276 "plus a running cost per release"); the table counts about 3 days once | Add the per-release cost of the overlap to C's effort and maintenance rows |
| V3-25 | MO 433-471 (decisions) | Numbered owner decisions | partly not the owner's; hidden defaults | 15 (a never-released test-slot build) and the "merge P3 into #2614" part of 2 are engineering calls agents can make; 7 hides an eight-week end date; 5 hides "before the tenth session", which rests on a static rotation count; 12's default posts the #20 draft with V3-21 unfixed | Fold 15 into stage work; state the eight weeks and the ten sessions as proposals with their source; fix the drafts before 12 |
| V3-26 | MO 95-101, 119-127 (options A and D) | A and D scoring | mostly fair | D is scored as waiting for every row and then reduced to per-row use, which is fair. A's "safer for saves" and "cannot start at all" are the unfair parts (V3-01, V3-05) | Correct A per V3-01 and V3-05 |

## Overall judgment

The recommendation's shape (hold 1.3.1, protect saves first, gate G2) follows from the evidence.
Two premises do not. Saves are not kept safe today by the fault on join: "Start without plugins" already converts them (V3-01).
The debug-record guard is an inference that removes the one thing the guard was built to do, refuse an unknown loader build (V3-02, V3-03).
"One binary" is shown for loading and service tables, not for any call, listener or event (V3-04).
The off-list reading is correct by code (V3-08).
upstream-requests.md is stale on question 1 and its #16 and #20 drafts need trimming before any post (V3-17, V3-19 to V3-22).
Strongest argument against the recommendation: listing both loaders invites players to move between them on one shared save folder, and one move locks it (R2-5).
The documents answer this only for launcher starts (P10) and by notes; direct D2RLoader starts and "Start without plugins" are not covered (V3-07).

## Under the single-loader policy

Owner policy, received during this review: alpha, no backwards compatibility between loader or mod versions, one loader version
per release, cutover to 1.4.0-beta. Effect on the findings: V3-07, V3-24 and V3-26 fall away. V3-04 matters less (an ABI 5 build
needs no size checks against 1.3.1). V3-01 stays true but stops gating the release. V3-02 gets simpler, see below.

**Image guard (point 2b) under one loader.** The RSDS key is not needed. The current guard already fits: swap the expected stamp
to `0x69a774a9` and re-find the addresses for that image. That keeps fail-closed on every other loader build, which is what
`build_guard.h` 1-8 and the AGENTS.md rule ask for. One catch: `ExpectedImage` comes from the toolkit's shared `rvas_93847.h`
(`build_guard.h` 20, 28), so changing it in the toolkit moves every toolkit consumer off 1.3.1 at once. The stamp must become a
per-plugin value or a list, or other mods that stay on 1.3.1 lose their engine parts.

**Smallest set of work before a 1.4.0-only release.**
1. Guard and addresses: accept stamp `0x69a774a9` (per plugin, see above), re-find the six missing addresses (RC-01, RC-03).
2. Fail closed on an unknown image (RC-02): the fault on join must not return on the next loader update.
3. SDK pin at `27491ca`, manifests at ABI 5 (RC-13).
4. Loader-owned sites: padlock through the client command wrapper, shared life through Combat and Stat, boss aura through
   `decideAura` (RC-04, RC-05, RC-06). Probe X5 first: whether PD2's second aura is expressible is not shown.
5. Altar page registration outside the part gate (RC-09): item loss, not compatibility.
6. Verify sweep with the parts on: RC-07, RC-08, RC-12, stash gold above the cap, visible tab count, altar item.
7. Exit fault bisect (R2-EXIT-1).
8. Native option choices and companion decisions as deviation rows (RC-11, RC-23).
9. Release metadata, launcher manifest and guidance list 1.4.0 only (RC-21); one-line player note that saves become one-way.
10. Tooling to run 6 and 7: start line and stop (RC-41), harness input (RC-40), or the owner at the controls.

**What in the epic becomes unnecessary.** M-PD-19 and M-LA-02 (overlap); M-LA-03 and the release condition of M-PD-05 (save
copy as a blocker; the note stays); the query and size-check helper of M-TK-04 and the "native path on 1.3.1" halves of M-PD-14
and M-PD-15; the RSDS design of M-TK-05; M-TK-06's multi-version list (one value swap); the deferral of M-PD-17 (now required);
M-PD-18 merges into the cutover; owner decisions 7, 16 and 19, and most of section 5's deferral table. M-TK-02 stays for test
slots.

**Most dangerous evidence gap.** No build with the engine parts on has ever run on 1.4.0: 165 of 226 detour sites, and every
item and stash rule, are unseen there (RR 315-317; G2 not run). Four detour sites near changed bytes are unattributed (RC 44). A
cutover has no older loader to fall back to, so a wrong write in the stash gold, the extra tabs or the altar page reaches every
player's save. Run G2 with the harness working before anything else is sized.

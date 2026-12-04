# modkit validation errors

What modkit's validation (`python -m modkit build .`) reports on the committed `files/data`, and what is left alone. `modkit build` prints only the first 15; `out/validation.md` groups them with 3 examples per kind.

**Rule:** a PR whose fix changes gameplay is not merged until an in-game test shows it works and breaks nothing else (Hell, a level 90+ character). A data-only edit that leaves behaviour unchanged merges on review and CI ([AGENTS.md](../../AGENTS.md), "Merge gate"). Tool tests, the diff gate and CI don't show what D2R does with the data.

Counts, full `validate.validate` list after `modkit build` ([#171](https://github.com/synpoox/pd2-resurrected/issues/171); toolkit d7fd924, 2026-12-04, `migration/loader-1.4.0`):

| State | Errors |
|---|---|
| Audit (2026-12-04) | 81 |
| After the modkit false-positive fixes (Step 1) | 44 |
| After the data fixes (Step 2) | 25 |

320 findings "need a plugin" and 207 are warnings; neither fails the build. The plugins provide the former (function numbers above D2R's, free slots, extended saves, `mod.json` `pluginValues`).

## Fixed

Blank where PD2 names a row no table defines (1.13c finds no row, so the game behaves as before), or holds a note in a number column (1.13c reads 0). Two property codes are lowercased (1.13c looks codes up in any case). One deviations row covers them.

| Table | Rows | Column | Was |
|---|---|---|---|
| missiles | leapattacknova | ExplosionMissile | `doubledamage1` |
| missiles | sharptoothchainpoison | ProgOverlay | `sharptoothchainpoisontrail` |
| monprop | fenris, firegolem | prop2, prop2 (N), prop2 (H) | `inc_splash_radius` |
| properties | phasing | set3 | `phasing` |
| properties | map-mon-splash | set1 | `skill/chance/level` (PD2's own note, [origin-bugs](../pd2/origin-bugs.md)) |
| runes | Ferocity | T1Code6 | `Thorns` (now `thorns`) |
| setitems | Naj's Circlet | prop3 | `Light` (now `light`) |
| skills | Bash | srvmissilea, srvmissileb | `bashgroundspike`, `bashgroundsmoke` |
| skills | Holy Light | srvmissilea | `holylight` |
| skills | Whirlwind, Blade Dance | aurastat2 | `item_attackrate` |
| skills | proc_SplashDamage, Skeleton Splash | skilldesc | `proc skill (special, melee splash)` |
| skills | RathmaSummon | summon | `rathmaBoneGolem` |
| skills | RathmaBoneSpear | castoverlay | `sorceress_cast_cold` |
| uniqueitems | Skullder's Ire | prop7, prop8 | `*vit`, `*enr` (commented-out codes) |

Also restored: the 18 `lvlmaze` rows of the retired Cartographer maze levels (138-141, 152-153, 158-169), exactly as before #2517 removed them. Their `levels` rows stay, and nothing leads to them: this does not make any map reachable.

## Left alone (25)

| Errors | Where | Why |
|---|---|---|
| 9 | monstats `TreasureClass(H)`, `TreasureClassChamp(H)`, `TreasureClassUnique(H)` on ubermephisto, uberdiablo, uberbaal: `Uber Soul` | PD2 names a TC no table defines. An empty TC may not mean "no drop" in D2R, so blanking could change drops; needs a game check |
| 3 | monstats tcextradrop TreasureClass, Champ, Unique: `Special` | same as above |
| 2 | monstats NameStr chainlightningsentry, cantorboss | no such key in PD2's strings (1.13c shows "An evil force"); the fix is a name the owner picks |
| 1 | monpreset row 3 `Place` `rathma` | names a monster id nobody defines; a spawn place, so blanking could change what spawns |
| 3 | skills ItemTgtDo `10` (FingermageBossNova, RathmaTeethNova, LeoricSummonNova) | D2R allows 0 or 1; how 1.13c reads 10 as a flag is unchecked |
| 2 | states restrict `2` (delerium, cowset) | outside D2R's range; behaviour unchecked |
| 1 | states colorshift `115` (black) | outside D2R's list; behaviour unchecked |
| 1 | uniqueitems String of Ears nolimit `6` | D2R allows 0 or 1; unchecked |
| 2 | skills EType `magic` (IskatuMagicOrb, SharptoothUnholyOrb) | an empty EType means physical, which may not match 1.13c's "no row"; changing to `mag` needs live PD2 evidence |
| 1 | skills calc2 Bone Wall `par34 in par34` | skills have no parameter 34; unchecked |

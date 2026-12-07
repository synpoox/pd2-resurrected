# Warlock mechanics: static decode of D2R's skill functions (G1-G18)

Answers the mechanics questions of [rebalance-proposal.md](rebalance-proposal.md) section 9.2 (#2984) by reading D2R's
own functions in the image. No game was launched, no hook or table was changed.

- **Image:** D2R 3.4 (build 95032) memory-layout dump `C:\d2r-dumps\95032\D2RLoader_dump_pid8884.exe` (image base
  `0x140000000`, file offset = RVA). Every RVA below is an RVA in that image. The toolkit's 93847 anchors read the
  same there (srvdo 11 `0x5562b0`, `CurseStatValue` `0x55bfb0`, the dispatch tables), so the RVAs match the toolkit's
  `knowledge/d2r-93847-addresses.md`.
- **Tools:** capstone recursive disassembly of the dump; the skills.txt column offsets come from the image's own
  skills.txt field-descriptor builder (`0x305cfc`-`0x30606d`: name, type, record offset). Offsets used here: calc1-10
  `+0x190`..`+0x1b4`, Param1-14 `+0x1b8`..`+0x1ec` (Param11 `+0x1e0`, Param12 `+0x1e4`), `SrcDam` u8 `+0x24d`,
  `aurafilter` `+0x70`, `aurastat1/2` `+0x74/+0x76`, `auralencalc` `+0x80`, `aurarangecalc` `+0x84`, `aurastate`
  `+0xa0`, `auratargetstate` `+0xa2`, `pettype` `+0x112`, `petmax` `+0x114`, `sumskill1` `+0x118`, `localdelay`
  `+0x238` (type 0x1c: a compiled formula, like calc1-10).
- **Tables:** `files/data` skills/missiles/states/monstats/difficultylevels rows; D2R's own `monpet.txt` (not in
  `files/data`, read from the 93847 CASC extract `%USERPROFILE%\source\repos\d2r-extract\data\global\excel\monpet.txt`,
  179 rows). D2R's skills rows carry designer notes (`*calc6 desc`, `*Param11 Description`, ...) that agree with every
  decode below.
- **Verdicts:** **confirmed** (the code answers it), **refuted** (the code contradicts the question's premise),
  **needs-runtime** (static reading cannot settle it; listed for #2985).

## Out-of-image entry points

Some slots jump through `.maho` thunks (`0x3e2b4xx`-`0x3e2b7xx`, `jmp [ptr]` into heap code at `0xc0de58xxxxx`) that the
dump does not hold. The toolkit lists srvst 64, srvdo 23, srvdo 157, srvhit 49; this decode adds three more that the
Warlock reaches:

| Slot / call | Thunk | Used by | Effect on the decode |
|---|---|---|---|
| srvst 64 | `0x3e2b6f4` | Bind Demon start | channel start not readable |
| srvdo 23 | `0x3e2b700` | Hex Bane, Hex Siphon, Hex Purge cast | hex cast not readable (on-hit handler is, aura event 36) |
| srvdo 157 | `0x3e2b6fa` | the three sigils' placement | placement not readable (zone tick is, missile do 14) |
| **srvdmg 16** | `0x3e2b658` | `echoingstrike` missile `pSrvDmgFunc` | Echoing Strike's extra damage step not readable (**not in proposal 9.2's list**) |
| call `0x3e2b52c` | | monpet.txt row lookup (Bind Demon do, Consume do) | lookup itself not readable; its result is used as the monpet record |
| call `0x3e2b526` | | monpet formula evaluation | as above |
| call `0x3e2b6ee` | | Bind Demon target validation (srvdo 158) | the generic validity test is not readable |
| call `0x3e2b652` / `0x3e2b64c` | | echo hit (no-target path), Psychic Ward stun, cloud ticks, echo cast id | side calls; noted where they sit in a path |

## Answers

### G1 Echoing Strike: damage per cast, out and back, Hex Bane per echo, speed

**Verdict: confirmed (split and hit rules); needs-runtime (final number, speed).**

- srvdo 166 `0x522e70` (shared by Echoing Strike, Blade Warp, Mirrored Blades): count = `calc5`, share = `calc6`. With a
  `srvmissilea` it calls the spawner `0x523370`: one missile per count, spread alternately left and right; each gets
  missile field 4 = `calc1` (`0x3bad90(m,4,calc1)`) and field 10 = its index, and stat **360
  `skill_missile_damage_scale` = `calc6`** (`0x2f7d10(m,0x168,calc6)` at `0x52360a`) unless `calc6` is 100. When
  **Param11** (`+0x1e0`) is set, the first missile is exempt. Echoing Strike: Param11 0, so every echo is scaled;
  `calc5 = 1 + MirroredBlades.blvl/5` (1 at 0 hard points, 5 at 20), `calc6 = (100/calc5)/2` (50% at 1 echo, 10% each at
  5). Param12 = 1 makes the missiles take a separate cast id (`0x3e2b64c(game)` instead of `0x34b6c0(unit)`).
- Missile damage build `0x465420` (`0x465aca`-`0x465aef`) multiplies every damage field of the hit (physical, fire,
  burn, lightning, magic, cold, poison: `+0x18,+0x20,+0x24,+0x2c,+0x30,+0x34,+0x38`, `0x449e50`) by stat 360 / 100.
- Echo hit srvhit 34 `0x460180`: builds the damage (`0x465420`), applies it (`0x462e40`), and keeps a per-missile hit
  registry (`0x324a50` check / `0x324820` record: missile, target type, target id, expiry frame). A target cannot be hit
  again by the same echo until its entry expires, so the return pass can re-hit it only after that window. On its first
  qualifying hit an outbound echo raises unit event **15 `hextrigger`** on the caster and turns into a returning echo
  (`0x3bd3d0(m, flags|4)`); missile do 44 `0x457a10` then re-paths it to the owner every few frames.
- So per target: 1 echo x 50% x (out + back) = 100%, 5 echoes x 10% x 2 = 100% (2 or 4 echoes: 25%/12% -> 100%/96%;
  3 echoes: 16% -> 96%). The table's "total stays ~100%" holds **if** every echo hits both ways.
- Hex Bane: its flat magic is a stat on the caster, folded into each echo's damage before the stat-360 scale; each echo
  also fires `hextrigger` once (aura event 36 puts or refreshes the hex debuff). Whether srvdmg 16 (out of image) adds or
  removes anything after the scale cannot be read: needs-runtime.
- Speed (cast rate vs attack speed) is set by the client animation and the start function, not in srvdo 166:
  needs-runtime.

### G2 Crushing blow, open wounds, leech, PD2 splash, procs on echoes, mirrors, Cleave

**Verdict: partly confirmed (mirrors and Cleave take full melee hits; mirrors' crushing blow rule); needs-runtime (echoes; splash).**

- Mirrored Blades' extra blades and every Cleave target take a full melee hit through the same pair generic melee uses:
  `0x567070` (builds the hit, ElementalDamage) + `0x44b2b0` (resolves it). Mirrors: `0x5230a0`; Cleave: area callback
  `0x51ea00`. So leech, open wounds and on-strike procs follow normal melee rules on them.
- Duplicate blades get a dedicated crushing-blow roll, `ApplyMirroredBladesCrushingBlow` (`0x51d7b4`, name string
  `0x1d3be58`): divisor `calc7` for melee, `calc8` for event 6 (missile), `calc9` against players. Mirrored Blades:
  8/16/20 melee, 16/32/40 ranged, 20/40/50 player by level. Echoing Strike's `calc7-9` are blank.
- PD2 splash in PD2R wraps srvst 37 / srvdo 13 (Fend, Zeal, Fury) and routes PD2's srvdo 163 rows to 190
  (`plugin/core-rules/skill/fend_splash.cpp`, `desecrate.cpp`). Cleave (srvst 68, srvdo 164) passes through neither, so
  it gets PD2 splash only if an item-splash path fires on any melee hit: needs-runtime.
- Echoes are missiles: their damage comes from the missile build plus srvdmg 16 (out of image). Crushing blow, open
  wounds and procs on echoes: needs-runtime.

### G3 Mirrored Blades: share or bonus; melee or missile

**Verdict: confirmed: a share (reading A), with the first blade at full damage.**

- Melee path `0x5230a0`: blade multiplier is a u8 SrcDam in 1/128. Blade 0 gets the row's `SrcDam` (128 = 100%) because
  **Param11 = 1** ("should calc6 only apply to attacks after the first"); blades 1..n-1 get `calc6 x 128 / 100`.
  `calc6 = dm12(50,120)` = 109% at 20; `calc5 = min(2 + lvl/5, 5)` (5 from level 15). `calc1` (skill damage %) is 0.
- Per swing at 20: 1.00 + 4 x 1.09 = **5.36x** weapon damage on one target (proposal's reading A says 5.45x: it treats
  all five blades at 109%).
- With a throwing or missile weapon (srvdo 166: `0x3b7490` and `0x33b290` give the weapon's missile) the blades are
  thrown missiles through the spawner with the stat-360 scale instead of melee hits.

### G4 Psychic Ward: damage types absorbed, stun on bosses, per-attacker limit

**Verdict: confirmed (physical only; no boss or per-attacker gate in the handler); needs-runtime (boss stun outcome).**

- Aura event 40 `0x524470` (event `absorbdamage`): reads the pool stat (`aurastat1` `psychicward`, x256) from the
  `aurastate` list and subtracts the absorbed amount from damage field **`+0x18` only**, the physical field (the field
  order `0x449e50` scales). Fire, cold, lightning, magic and poison pass untouched. At 0 the state is removed
  (`0x3354c0`).
- Aura event 37 `0x5200a0` (event `damagedinmelee`): builds a hit on the melee attacker with result flags `0x24` and
  stun length `calc1`, through the generic hit `0x44ce80`. No boss, unique or per-attacker test in the handler: every
  melee hit received stuns its attacker. Whether bosses keep the stun is up to the generic hit (and a `.maho` call
  `0x3e2b652` just before it): needs-runtime.

### G5 Hexes: debuff on the target, one at a time, curse stacking, Eldritch Blast's nova

**Verdict: confirmed (on-hit debuff, nova targets); needs-runtime (cast entry srvdo 23).**

- Aura event 36 `0x51fda0` (events `domeleeattack`, `domissiledamage`, `hextrigger`): puts the hex's `auratargetstate`
  on the struck unit for `calc1` frames with the hex's aurastats (`0x433d20`, `0x574480`); for `hexpurgedebuff` (217)
  it also installs aura-event function **39** (`sWarPurgeOnHitDebuff`) on the target.
- One at a time: the three hex states share state group 6 on the caster and their debuffs share group 7 on the target
  (`states.txt`), and no hex state has `curse=1`, so a hex stacks with a curse. The cast itself (srvdo 23) is out of
  image: replacement order on recast is needs-runtime.
- **Eldritch Blast's nova** (srvdo 165 `0x523690`, per-unit callback `0x523ab0`): searches `aurarangecalc` (5) with
  `aurafilter`, but damages **only units carrying a hex debuff** (any state of group 7) and refreshes that debuff's
  expiry to now + the hex skill's `calc1` (read from the state's `modifierlist_skill` / `modifierlist_level`, stats
  350/351). Unhexed units in range take nothing. Life and mana steal come from `calc1`/`calc2` into the hit.

### G6 Blade Warp: range, levels.txt Teleport, `disable_tele`, `localdelay` formula

**Verdict: confirmed.**

- Missile `bladewarp` srvhit 42 `0x460a40`: reads the destination level record (`0x32c4a0`) byte `+0xe`, the
  `levels.txt` **Teleport** column, exactly as Teleport's srvdo 27 `0x554c40` does: 0 = no warp, 2 = path collision test
  `0x350a20` with mask `0x804`, 1 = free; then moves the caster (`0x491ca0`). It **obeys levels.txt Teleport**.
- No state test in that path, and PD2R's `disable_tele` rule (`plugin/core-rules/skill/teleport.cpp`) is keyed to
  Teleport, Blink, LucionBlink and MonBloodwarp: Blade Warp **ignores `disable_tele`**.
- Range: the missile's own row (`Range` 20 frames at `Vel` 36); it warps where the missile hits.
- `localdelay` is parsed as a compiled formula (field type 0x1c) and evaluated with the skill level by the server skill
  dispatcher `0x43acb0` (`0x43b192`) and the client (`0x216025`): `max(51 - lvl, 25)` works.
- Side finding: Blade Warp runs through the same spawner with `calc6 = skill('Mirrored Blades'.clc6)` and Param11 0, so
  its missile (and the explosion it spawns: missile create `0x5371a0` copies stat 360 to sub-missiles) is scaled by
  Mirrored Blades' `calc6` (50% at Mirrored Blades 0, 109% at 20). See contradiction X6.

### G7 Two-hander plus grimoire: damage column; Levitate's requirement cut

**Verdict: needs-runtime.**

- The charstats columns `TwoHandedOffHandRestrictItemType` / `TwoHandedDamageAsOneHanded` have no name string in the
  image, and no reader of Levitate's `passive_mastery_item_req_percent` (stat 203) was found by immediate search. Which
  damage column a two-hander uses with a grimoire, and which requirements the cut covers, need a runtime check.

### G8 Demon pool; Blood Oath redirect; `passive_summon_resist` cap

**Verdict: confirmed.**

- Pool: the three demon summons use srvdo 56 `0x55c080`, which hands {monstats row, `pettype` `demon`, `petmax`} to the
  generic summon helper `0x4350e0`: the cap counts pets by pettype, so Goatman, Tainted and Defiler **share one pool**
  of `petmax` (1/2/3 by Demonic Mastery hard points). Bind Demon uses its own pettype.
- Blood Oath, aura event 35 `0x51f4d0` (event 16 `absorbresisteddamage`): takes `min(calc1, 100)`% of the player's
  **post-resist** damage (field `+0x134`), removes it from the player, and **splits it evenly across all current
  demons** (count by pettype, capped at `calc2` = 3; per-demon share = redirect / count). Each demon gets a hit
  (`0x520720` -> `0x44ce80`) with the share written straight into the post-resist total field, hit flag `0x1000`: no
  element field is set, so the demon's own resists do not reduce it. Whether the demon's damage reduction applies to that
  field is a detail of the generic hit: needs-runtime if it matters.
- `passive_summon_resist` (stat 349): read only by `0x55ec60`, called from the summon setup paths `0x55b040` (srvdo
  56) and `0x55e440`. It adds the owner's value to the pet's fire, lightning and cold resist (each skipped if the pet
  already has that element's absorb, stats 142/144/148) and always to poison. **No cap**: a demon whose base resist plus
  this reaches 100 is immune.

### G9 Tainted Fire Ball damage vs tooltip; AI cast rate; Goatman attack-speed stacking

**Verdict: needs-runtime.** Pet missile damage with the pet's fire mastery, AI cast rate and attack-speed stacking are
monster-side runtime behaviour; nothing in the Warlock functions settles them.

### G10 Blood Boil: demons erupting per cast

**Verdict: confirmed: every demon erupts.**

- srvdo 160 `0x520f80`: counts demons (pettype), picks the life-cost formula by count (`calc1` for 1, `calc2` for 2,
  `calc3` for 3: `ln12` = 15 - (lvl - 1), whole, halved, thirded, each at least 5%), and runs callback `0x521320` on **each** demon (`0x4ffa70` /
  `0x4ff990`). Each demon pays its share of life and makes its own area hit (ElementalDamage `0x437d00`, area
  `0x4327d0`): up to 3 eruptions per cast.

### G11 Bind Demon: which rows bind, kept stats, health cap, gates, aura pool, Death Mark

**Verdict: refuted premise (target filter exists: monpet.txt); confirmed (gates, chance, cap, Death Mark); needs-runtime (kept affixes, aura pool, validation).**

- srvdo 158 `0x520cf0`: needs the bind channel state on the caster and a live target, passes the validity test
  `0x3e2b6ee` (out of image), then looks up the target's **monpet.txt** record (`0x3e2b52c`); **no record, no bind**.
  It evaluates `bindchancecalc` (record `+0x74`) and binds on `rand % 100 <= chance` (`0x51ef90`). Load-time messages
  `monpet.txt entry %d ... monster class` (`0x1d08720`) confirm the file is keyed by monster class.
- D2R's monpet.txt has 179 rows: the five hirelings and the Warlock's own three demons (no bind formulas: cannot be
  bound), 149 vanilla demon rows, and 22 superunique rows. **No PD2-only monstats row is listed**, and PD2R does not
  ship a monpet.txt, so map monsters and Lucion's spawns cannot be bound.
- Gates (monpet `calc2`): Bind Demon **hard** points >= 15 for unique and minion, >= 10 for champion, 0 for normal; the
  22 superunique rows need >= 20. `calc1`: a roll only every 12th channel frame. Chance = `calc3` + `calc4`, where
  `calc3` = Bind Demon `dm34` + **Death Mark hard points (1% each)** and `calc4` = missing life % / 20 (unique, minion),
  / 10 (champion), / 5 (normal) (the row's `(elte==1+elte==4)` is a precedence slip), only while life is under 99/85/80/
  75/65/60/50/45/40% depending on the row.
- Health cap (`BoundStat1 maxhp`): min(max life, 12,000 / 13,200 / 13,600 / 20,000 + 5% of that per extra player) by
  row group. That is the only `BoundStat`.
- Kept stats and affixes on conversion (`0x51ef90`), the Aura Enchanted aura pool, and the validity test: needs-runtime.

### G12 Sigils: one at a time; Lethargy on prime evils; Rancor targets, own demons, Hell uptime

**Verdict: confirmed (zone tick, filters, Hell uptime); needs-runtime (one at a time, Rancor on own demons).**

- Each sigil missile runs missile do 14 `0x4592a0`: every `Param1` (6) frames it calls srvdofunc `Param2` with the
  missile's skill and level (`0x435490`): 30 for Lethargy and Death, 61 for Rancor.
- srvdo 30 `0x55c840` (the vanilla curse function) applies `auratargetstate` within `aurarangecalc`, filtered by
  `aurafilter`, for `auralencalc` frames **divided by `difficultylevels.txt` `AiCurseDivisor`** (record `+0x18`: 1 / 2
  / 4). Lethargy and Rancor have `auralencalc` 12: Normal 12 frames, Nightmare 6, **Hell 3 frames on a 6-frame
  re-apply: about 50% uptime in Hell**. The proposal's lever (`auralencalc` 48) gives 12 frames in Hell, full uptime.
- Area filter bits, read in `0x439c10`: `0x4000` skips monstats `boss` (`0x3aeff0`, flags byte bit 6), `0x40000`
  skips `primeevil` (`0x3b0250`, bit 7). Lethargy (`aurafilter` 3) and Rancor (2) have neither: **Lethargy reaches
  prime evils and bosses**.
- One sigil at a time (`calc3` = 1 "Missile Limit", shared `aurastate` `sigil`) is enforced by srvdo 157, out of image;
  Rancor's srvdo 61 effect on the caster's own demons depends on how filter 2 treats allies: needs-runtime.

### G13 Sigil Death: execute on champions, uniques, map bosses; explosion type and chaining

**Verdict: confirmed (thresholds, filter, explosion trigger); needs-runtime (chain count).**

- Aura event 34 `0x51f7b0` (events `damagedinmelee`, `damagedbymissile`): on a monster target, threshold = **`calc2`
  (10%) for champion, unique and superunique** (type flags `0xe`, `0x38e870`), `calc1` (13%) otherwise; if life after
  the hit / max life <= threshold, the hit kills (flag `0x400`).
- Who carries the state: Sigil Death's `aurafilter` is 278530 = `0x44002`, so **bosses (`boss`=1) and prime evils are
  skipped**. PD2's map bosses without the `boss` flag (`darkwandererMap`, `nihlathakMap`, `butcherMap`, ...) are
  reached; `summonerMap`, the act-boss Map rows, ubers, Lucion and Rathma are not.
- Aura event 33 `0x42f300` (event `killed`) casts `sumskill1` (Sigil Death Explosion, 403) through `CastEventSkill`
  `0x5896e0`; its srvdo 153 `0x5241e0` calls the corpse-explosion body `0x55da50`: `calc1-2` % of the victim's base life,
  `calc3` 50% as fire (EType fire), radius `Param3` 8 half-squares.
- Chaining: a victim killed by the explosion inside the sigil carries the state, so its own `killed` event fires another
  explosion; nothing in event 33 blocks it. How far a pack chains: needs-runtime.

### G14 Ring of Fire: hits per cast on a large target; hit-recovery lock

**Verdict: partly confirmed; needs-runtime (count, hit recovery).**

- srvdo 154 `0x523db0`: `calc2` missiles (16, 32 from level 10) in a ring (`0x435ae0`). Each `ringoffire` missile
  pierces and explodes on hit (srvhit 1, radius `sHitPar1` 3); srvdmg 17 `0x4549f0` scales the damage by
  `DmgCalc1`/100 = 100 + 5 per frame flown (up to +50% at the edge). Each missile is separate, so a large target touched
  by several missiles or explosions takes several hits; the count per cast and any hit-recovery lock need a runtime
  check.

### G15 Miasma: cloud stacking; Chains' speed stat; Abyss tick count

**Verdict: needs-runtime (static leans "stacks").**

- Cloud do 41 `0x455690` deals damage itself each tick through the generic area helpers `0x466530` / `0x466ea0`
  (each builds its own damage, `0x465420`); neither looks for another cloud, so clouds from separate casts stack in
  image code. A `.maho` call (`0x3e2b652`) sits in the per-target path, so confirm at runtime.
- Abyss by table: `abysscenter` ticks every `Param1` 12 frames over `Range` 50 frames (about 4 ticks), then
  `abyssexplode`. Chains' speed stat: not decoded.

### G16 Apocalypse: debuff length; stacking with Lower Resist and Conviction; value on immunes

**Verdict: confirmed (immune path); needs-runtime (length).**

- srvdo 123 `0x577420` creates the `apocalypse` missile; its srvhit 23 `0x4533c0` runs srvdofunc `sHitPar1` = 163
  (`0x520a00`): damage (ElementalDamage) and, per unit in `aurarangecalc` (callback `0x51e4b0`), the `apocalypse` state
  whose fire-resist value goes through **`CurseStatValue` `0x55bfb0`**, the same per-target adjuster the curse function
  (`0x55a7e0`, Lower Resist's path) and the aura stat code call. On an immune it therefore gets the curse rule (the
  toolkit reads a fifth of the cut on an immune), **not full value**.
- It is a separate state from Lower Resist's curse and Conviction's aura, so the three stack (each through the same
  adjuster).
- Apocalypse has no `auralencalc`; the length passed to the state list could not be read with certainty:
  needs-runtime.

### G17 Flame Wave: which missile deals the burn

**Verdict: confirmed.**

- `flamewavefire` and `flamewavelingerfire` have no hit or damage function; their do 6 `0x458360` spawns `SubMissile1`
  (`0x3a`) = `meteorfire` (do 5, srvdmg 3). The burn is dealt by `meteorfire`, so PD2's merged `meteorfire` row decides
  it (proposal's defect stands).

### G18 Consume: bonus per demon type

**Verdict: confirmed: data, in D2R's monpet.txt.**

- srvdo 159 `0x521970`: after the base Consume state it looks up the consumed demon's monpet record (`0x3e2b52c`) and
  adds up to five `consumestat`/`consumecalc` pairs (`0x521cc0` loop).
- `wargoatman`: damage % +20 + Consume level x1/x3/x5 (by difficulty), crushing blow 5 + Death Mark hard points.
  `warbighead` (Tainted): fire mastery min(lvl+9, 20), fire pierce min(lvl+4, 15). `warputriddefiler`: magic mastery
  min(lvl+9, 20), magic pierce min(lvl+4, 10). A consumed bound demon uses its own row (a resist, sometimes a max
  resist, pierce, `item_allskills` or an aura).

## Contradictions with the proposal (stop for the owner)

| # | Proposal | Assumption | Decoded |
|---|---|---|---|
| X1 | 1.2 H3; 3.1 Bind Demon; D5 | "The table has no target filter"; 303 demon rows, 132 PD2-only, may bind | A target needs a row in D2R's monpet.txt (179 rows, none PD2-only); PD2-only map monsters and Lucion's spawns **cannot** be bound. Gates, chance and health cap are monpet data, not engine code (G11) |
| X2 | 1.2 C2; 3.1 Blood Oath | 25% of damage taken "goes to a demon" | Split evenly across all demons (up to 3); each takes redirect / count, unresisted (G8) |
| X3 | 1.2 C1; 3.3 Sigil Death | Execute "any non-boss under 13%"; the fix edits `calc1` only | Champions, uniques and superuniques use `calc2` (10%, flat at every level), which the proposal leaves untouched; prime evils are excluded too (G13) |
| X4 | 3.1 Consume | "Extra per-demon bonus is engine-side" | It is data: monpet.txt `consumestat/consumecalc` (G18). Tuning it means shipping a monpet.txt override |
| X5 | 9.2 | Out of static reach: srvdo 23, 157, srvst 64 | Also srvdmg 16 (Echoing Strike's damage function), the monpet lookup/evaluation and Bind Demon's validity test |
| X6 | 1.2 H1; 3.2 Blade Warp | Landing damage "about 1.1k magic" | Blade Warp's missile is scaled by Mirrored Blades' `calc6` (stat 360): half at Mirrored Blades 0, 109% at 20 (G6) |

Close to, but not against, the proposal: Mirrored Blades is a share (reading A) but blade 1 is at 100%, 5.36x rather
than 5.45x (G3); Hell halves the sigils' uptime as suspected (G12); all three demons erupt (G10); Psychic Ward absorbs
physical damage only, so C2's layering holds against physical attackers only (G4); Eldritch Blast's nova hits only
hexed units (G5).

## Left for the runtime checks (#2985)

G1 (srvdmg 16; speed), G2 (echo on-hit effects; Cleave splash), G4 (boss stun outcome), G5 (hex recast order), G7,
G9, G11 (kept affixes, aura pool, validity test), G12 (one sigil at a time; Rancor on own demons), G13 (chain depth),
G14, G15, G16 (debuff length). The list with what to observe is on #2985.

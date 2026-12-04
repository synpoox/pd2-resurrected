# The Countess extra drop PD2 never wired

PD2 S14 sets up a second Countess drop but nothing ever triggers it, so the Countess in PD2 drops only her normal
treasure class. The port keeps that parity ([#2808](https://github.com/synpoox/pd2-resurrected/issues/2808), owner
decision 2026-12-04). Found statically during [#171](https://github.com/synpoox/pd2-resurrected/issues/171) Step 4:
`pd2-data/s14-alliance` tables and the PD2 client DLLs, no game launched.

## What PD2 built

- Skill `ExtraDrop` (PD2 Id 361, port id 433): `srvstfunc 14`, `summon tcextradrop`, `summode DT`, `ItemEffect 1`.
  It summons its monster already in death mode, so the monster dies on arrival and drops its TC.
- Monstats `tcextradrop` (PD2 class 735, port 752): a killable `Dummy` (Bone Wall base) whose TCs are `Special`
  in Normal (no such TC, so no drop), `Countess (N)` in Nightmare and `Countess (H)` in Hell.
- `Countess (N)`/`(H)` are the Countess's own drop: `Picks -2`, one `Countess Rune` roll plus one `Countess Item` roll.

Intended effect: one extra full Countess drop (rune and item) in Nightmare and Hell, none in Normal.

## Why it never fires

- No PD2 table names `ExtraDrop`, `tcextradrop` or skill 361 outside their own rows (monstats skills, superuniques,
  monprop, item, set and rune properties). PD2's `countess` monstats row (734), the class of superunique The Countess,
  has only `CountessFirewall`.
- No PD2 DLL contains the names. An immediate scan of ProjectDiablo.dll and D2Game.dll for 0x169 (361), 0x2de (734)
  and 0x2df (735) finds only the corruption stats 360/361 (cube code, ProjectDiablo `0x3649d0`), a `classId < 0x2e0`
  threshold for PD2-added monsters (ProjectDiablo `0x2ef6c0`), and stock code. D2Game's compares with 0x1b0/0x1b1
  are monsters 432/433 (`barricadedoor1/2`), not the port's skill id.

Limit: PD2's online realm runs server code these files do not include. Nothing in the client points to a server-only
hook.

## In the port

Nothing spawns `tcextradrop`. Its `Special` cells are blank (no TC drop either way, see
[modkit-validation](../../process/modkit-validation.md)). If the owner ever wants the intended drop, the data-only way is
`Countess (N)`/`(H)` with `Picks -4`, `Prob1 2`, `Prob2 2`: no dummy and no plugin (the extra roll then uses the Countess's item level, not the dummy's).

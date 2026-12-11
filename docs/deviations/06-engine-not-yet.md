# Deviation list: Engine rules, not yet

Part of the [deviation list](README.md) index.
<!-- split by docs/deviations/_split.py (#2870) -->

## Engine rules

### Not yet

| Deviation | Status | Why | Work item |
|---|---|---|---|
| Sharptooth's Armageddon | not yet | PD2 server hit 60 and client hit 65 (`ProjectDiablo.dll` RVAs `0x3a8360` and `0x3a6890`) create the explosion and a ring of five fire missiles. The server adds one to the missile level and spawns the control missile's minion. The shipped control uses D2R server hit 56 (93847 RVA `0x452ca0`), which uses the first server hit sub-missile. The shipped rock uses D2R client hit 55 (RVA `0x1afb30`), which creates each populated client hit sub-missile once. Neither path calls the port's ring handlers 68 and 72. The Slot3 Hell check at `goto 2` showed the meteor and fire after spawning `SharpToothBoss`. The static comparison establishes the missing ring | [#3227](https://github.com/synpoox/pd2-resurrected/issues/3227) |
| Loot allocation | not yet | stand-in: D2R's own behaviour | [#2127](https://github.com/synpoox/pd2-resurrected/issues/2127) |
| Native dungeons: the boss blockers are blank | not yet | stand-in: blank OperateFn 9 (`merge/standins.tsv`): PD2's barriers lock a dungeon's boss until it dies; the boss swap itself is built (`maps/native_area.h`) | [#533](https://github.com/synpoox/pd2-resurrected/issues/533) |

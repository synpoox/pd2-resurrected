# Deviation list: Engine rules, not yet

Part of the [deviation list](README.md) index.
<!-- split by docs/deviations/_split.py (#2870) -->

## Engine rules

### Not yet

| Deviation | Status | Why | Work item |
|---|---|---|---|
| Sharptooth's Armageddon | not yet | PD2's control and rock missiles both use server hit 60 and client hit 65, with five secondary missiles at missile level +1. The shipped rows take D2R Armageddon's server hit 56 on the control and client hit 55 on the rock (`merge/standins.tsv`). The ported 68 and 72 handlers are available separately. The focused `goto 2` check with `SharpToothBoss` is pending | [#3170](https://github.com/synpoox/pd2-resurrected/issues/3170) |
| Loot allocation | not yet | stand-in: D2R's own behaviour | [#2127](https://github.com/synpoox/pd2-resurrected/issues/2127) |
| Native dungeons: the boss blockers are blank | not yet | stand-in: blank OperateFn 9 (`merge/standins.tsv`): PD2's barriers lock a dungeon's boss until it dies; the boss swap itself is built (`maps/native_area.h`) | [#533](https://github.com/synpoox/pd2-resurrected/issues/533) |

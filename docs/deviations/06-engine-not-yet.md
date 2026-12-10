# Deviation list: Engine rules, not yet

Part of the [deviation list](README.md) index.
<!-- split by docs/deviations/_split.py (#2870) -->

## Engine rules

### Not yet

| Deviation | Status | Why | Work item |
|---|---|---|---|
| Force Move | not yet | stand-in: move-only skill: a third-party plugin will provide it; until then its functions are blank | third-party plugin |
| PD2 object operate functions | not yet | stand-in: blank (`merge/standins.tsv`): boss blockers, the Uber Ancients' statues and the PvP tomes (75, 76, 78) do nothing when clicked. PD2's portal operate 77 (the `xactportal` objects) is built since [UB2](https://github.com/synpoox/pd2-resurrected/issues/227), as D2R's operate slot 60, its map event altars' operate 79 since [MS8](https://github.com/synpoox/pd2-resurrected/issues/222), as slot 35, and its seal operate 80 (Zhar's portals and tome) since [#531](https://github.com/synpoox/pd2-resurrected/issues/531), as slot 64 | [MS2](https://github.com/synpoox/pd2-resurrected/issues/217), [MS8](https://github.com/synpoox/pd2-resurrected/issues/222) |
| Sharptooth's Armageddon | not yet | stand-in: D2R's Armageddon (`merge/standins.tsv`); the throwing potions' shit 68 / chit 72 are built but not game-checked on it | [IR5](https://github.com/synpoox/pd2-resurrected/issues/240) |
| Skill on block (`item_skillonblock`, 5 live rows) | not yet | Cast Triggers from d2r-tools maps `[on_block] stat_id = 379`. The stat listens on `doactive` / 20 in `itemstatcost.txt`. The in-house port activated on loader 1.4.0-beta. A live block proc still needs verification. | [IR2](https://github.com/synpoox/pd2-resurrected/issues/237) |
| PvP maps and the Monastery map: no item spell | not yet | stand-in: blank pSpell (`merge/standins.tsv`); maps use item spell 16 since [MS2](https://github.com/synpoox/pd2-resurrected/issues/217) (core-events), the uber keys since [UB2](https://github.com/synpoox/pd2-resurrected/issues/227) and Uber Tristram's key since [UB3](https://github.com/synpoox/pd2-resurrected/issues/228); PvP is cut and PD2 refuses the Monastery map | [UB3](https://github.com/synpoox/pd2-resurrected/issues/228) |
| Map events and invaders (AiThink4, `MapEventNotify*`, Invader monsters) | not yet | stand-in: D2R's own behaviour | [MS8](https://github.com/synpoox/pd2-resurrected/issues/222)-[MS11](https://github.com/synpoox/pd2-resurrected/issues/225) |
| Loot allocation | not yet | stand-in: D2R's own behaviour | later release |
| Act 3 quest 5 patch | not yet | stand-in: D2R's own behaviour | [W37](https://github.com/synpoox/pd2-resurrected/issues/245), [W38](https://github.com/synpoox/pd2-resurrected/issues/246) |
| Skill palette, NPC patches | not yet | stand-in: D2R's own behaviour | [W37](https://github.com/synpoox/pd2-resurrected/issues/245), [W38](https://github.com/synpoox/pd2-resurrected/issues/246) |
| Player death handler and two more PlrModes hooks | not yet | stand-in: D2R's own behaviour | [W37](https://github.com/synpoox/pd2-resurrected/issues/245), [W38](https://github.com/synpoox/pd2-resurrected/issues/246) |
| State remove function 12 (`skilldelay`) | not yet | stand-in: D2R's own behaviour | [W38](https://github.com/synpoox/pd2-resurrected/issues/246) |
| Shift-click identify with a Tome of Identify | not yet | the Mass Identify companion was removed ([#1467](https://github.com/synpoox/pd2-resurrected/issues/1467)), so no plugin does it; PD2 uses one charge per item, and the Horadrim Almanac stays IR5's ([#189](https://github.com/synpoox/pd2-resurrected/issues/189)) | [IR2](https://github.com/synpoox/pd2-resurrected/issues/237) |

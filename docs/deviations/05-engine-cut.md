# Deviation list: Engine rules, cut

Part of the [deviation list](README.md) index.
<!-- split by docs/deviations/_split.py (#2870) -->

## Engine rules


One row per unbuilt core-rules rule ([core-rules.md](../features/core-rules.md)); delete it when the rule is built and its game check passes. **Stand-in** is what the port runs meanwhile. "Closest D2R function" rows have lines in `merge/standins.tsv`: each skill
or missile that would point at PD2's function number uses a D2R function that plays alike, or none. "Same number" rows
keep PD2's number, which already holds a D2R function (a `verify` row: it may be the same rule). "D2R's own behaviour"
rows have no table hook: D2R does what it does.

### Cut

| Deviation | Status | Why | Work item |
|---|---|---|---|
| Ranged pickup of potions and of clicked gold (PD2's 0x16 handler `0x10394370`: healing, mana and rejuvenation potions (PD2 raw item types 76-78) and gold taken at D2Common #10522 <= 5 without the wall test) | cut | PD2's client sends that message from range only for gold (its auto pickup, ported at distance 3); a clicked potion or gold makes D2R's client walk to it first (<= 4 with a wall test), so the handler's range is not ported. Live PD2 picks up only gold from range (owner, [#1863](https://github.com/synpoox/pd2-resurrected/issues/1863)). On loader 1.4 the loader's own gold pickup (`d2rcore.gold`) replaces the port ([#2717](https://github.com/synpoox/pd2-resurrected/issues/2717)) | |
| Account stat command (`/accountstats`) | approximated | [#2798](https://github.com/synpoox/pd2-resurrected/issues/2798) restores the report for unranked local profiles with separate hardcore and softcore totals. PD2 also partitions realm totals by ladder status. | [Player persistence](../player-persistence.md#account-statistics) |
| Corrupted zones | cut | cut by decision (map [#143](https://github.com/synpoox/pd2-resurrected/issues/143)): D2R's Terror Zones stay in their place |  |
| Level life regen cap (30, `bloodwarp` lifts it) | cut | PD2 caps it only in the PvP arenas (levels 157, 159, 166), and PvP is cut ([#151](https://github.com/synpoox/pd2-resurrected/issues/151)) ([ms3-map-stats](../research/maps/ms3-map-stats.md)) |  |
| Leech on PD2's PvP levels: PD2's leech step (`0x103039f0`) zeroes life and mana leech there | cut | PD2's PvP levels are cut ([#151](https://github.com/synpoox/pd2-resurrected/issues/151)); the rest of the step, missile hits halving both, is ported ([#2009](https://github.com/synpoox/pd2-resurrected/issues/2009), core-rules `leech`) |  |


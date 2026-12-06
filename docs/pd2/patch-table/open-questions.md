# PD2's patch table against our ports: Open questions

Part of the [PD2's patch table against our ports](README.md) index.
<!-- split by docs/features/core-rules/_split.py (#2867) -->

## Open questions

- Answered by [#1874](https://github.com/synpoox/pd2-resurrected/issues/1874): the records [item-durability](../../research/items/item-durability.md) cites (D2Game `+0xec4f`, `+0x13033`, `+0xa16be`) sit before the range parsed here, and all three are ported ([Item durability and throwing stacks](records-outside-range-1.md#item-durability-and-throwing-stacks)).
- The extra records' "unclear" rows were decoded by [#1979](https://github.com/synpoox/pd2-resurrected/issues/1979); the rows still marked unclear say what is left (most need D2R's matching function or a live PD2 check).
- [ir3-combat-stats](../../research/items/ir3-combat-stats.md) calls `0x103046a0` dead code, but D2Common's missile fill (`+0x6bd1a`, `+0x6bf87`) is routed to it here.
- The table-base globals the installers use (`0x105ddeb0` and the others) are filled at run time through `0x103a5f20(module, offset)`. The table names below come from w37's reads and from which of our docs name the functions, not from those offsets.


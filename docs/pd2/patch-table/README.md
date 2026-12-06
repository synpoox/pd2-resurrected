# PD2's patch table against our ports

Answers [#1817](https://github.com/synpoox/pd2-resurrected/issues/1817). PD2's pet AI changes were missed ([#1790](https://github.com/synpoox/pd2-resurrected/issues/1790), [summon-ai](../summon-ai.md)) because nobody checked PD2's own code patches against what we ported. This page walks every record of `ProjectDiablo.dll`'s patch table and every function PD2's start-up installers write into a 1.13c table. It maps each one to the feature it changes and records our status. Static reads only; nothing was run in game.

**Build.** The patch table was parsed from the installed `C:\Games\PD2\ProjectD2\ProjectDiablo.dll` (sha256 `e7eec256…`), file offset `0x49b028`-`0x4a0744`. That is 1115 records of 20 bytes `{dll, offset, value or target, type, length}` ([plrmodes](../plrmodes.md)). The legacy Ghidra program `ProjectDiablo-legacy-2ff6c327.dll` (`2ff6c327…`, table at VA `0x1049d028`) holds the same 1115 records with the same offsets, types and lengths; only the PD2 target addresses differ. References labeled `PD2.gpr` for `ProjectDiablo.dll` refer to that legacy program. The tables below give PD2 addresses in the installed baseline build except for the installer section, which uses legacy addresses. 1.13c addresses are RVAs of the PD2 install's 1.13c `D2Game.dll` (`24b293b8…`), `D2Client.dll` and `D2Common.dll`.

**Record format.**
- **Module ids.** `dll` 0 is D2Client, 2 is D2Common and 3 is D2Game: a call rewrite's offset lands on an `e8` rel32 in that module in 338 of 350 D2Game, 331 of 342 D2Client and 50 of 55 D2Common records. The apply's name table (PD2.gpr `0x1049ab90`, 8-byte rows) confirms them and names the rest: 1 D2CMP, 4 D2Gfx, 5 D2Lang, 6 D2MCPClient, 7 D2Net, 8 D2Sound, 9 D2Win, 10 Fog, 11 Ijl11, 12 Storm, 13 D2Gdi, 14 D2DDraw, 15 D2Direct3D, 16 D2Glide, 17 D2Multi, 18 D2Launch, 19 SmackW32, 20 Binkw32, 21 Bnclient. Each row holds the name pointer at +0 (`0x1049ab90`) and the module base, filled at run time, at +4 (`0x1049ab94`) ([Records outside the parsed range](records-outside-range-1.md#records-outside-the-parsed-range)).
- **Type 1.** Rewrite the rel32 at `offset`, usually a call's, to `target`. Most targets are small register-to-stack thunks (`0x103a…`) that call the real PD2 function; the tables give that function.
- **Type 0.** Write `length` copies of `value`'s low byte (the apply `memset`s them). With length 0, it writes the 32-bit `value`: a pointer into a 1.13c function table, or a larger buffer size.

**Method.**
1. A script parsed the records, found the 1.13c function around each site (Ghidra, PD2.gpr), followed the thunks and grouped the records into units: one per redirected callee and PD2 target, or per run of adjacent bytes.
2. Each unit was read: the decompiled PD2 function against the vanilla code it replaces.
3. Each unit was checked against `plugin/`, `docs/research/`, `docs/pd2/`, `docs/deviations.md`, `docs/roadmap.md` and `docs/features/`, by address and by name.

Status is one of five:
- **ported**: the code or data that does it.
- **deviation**: a `docs/deviations.md` row covers it.
- **missing**: a GitHub issue now tracks it.
- **unclear**: read only partly (not fully decoded), so whether D2R needs it is not settled; #1979 tracks the decode.
- **not needed**: client-only work D2R already does, a feature cut on the roadmap, or no behaviour change. The row says which.

"Undecoded" rows are read only partly. Their issues ([#1847](https://github.com/synpoox/pd2-resurrected/issues/1847) and [#1979](https://github.com/synpoox/pd2-resurrected/issues/1979) for the extra-records rows) ask for one issue per real rule once decoded.

<!-- split by docs/features/core-rules/_split.py (#2867) -->
## Sections

- [Summary](summary.md)
- [Missing features and their issues](missing-features.md)
- [Open questions](open-questions.md)
- [Patch records by feature, part 1 of 3](records-by-feature-1.md)
- [Patch records by feature, part 2 of 3](records-by-feature-2.md)
- [Patch records by feature, part 3 of 3](records-by-feature-3.md)
- [Records outside the parsed range, part 1 of 3](records-outside-range-1.md)
- [Records outside the parsed range, part 2 of 3](records-outside-range-2.md)
- [Records outside the parsed range, part 3 of 3](records-outside-range-3.md)
- [Installer table writes](installer-table-writes.md)

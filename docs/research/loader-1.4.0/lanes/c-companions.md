# Lane C: d2r-tools companion plugins

Request `loader140-C`. Audit only of d2r-tools `main` @ac4b552b. Detail (touchpoints, RVAs, mapping table, commands):
d2r-tools `docs/reverse-engineering/loader-1.4.0/README.md`. IDs: [change-index.md](../change-index.md).
V = verified, S = static, H = hypothesis.

## Inventory

d2r-tools SDK pin `717f727` (ABI 4), behind the toolkit pin `03a5af9` and HEAD `27491ca` (ABI 5). All plugins declare ABI 4,
which 1.4.0 accepts (V). No version gates; guards fail open.

| Plugin | Released | Engine access | Shipped by PD2R |
|---|---|---|---|
| dps-counter | 1.0.1 | signatures, 1 hook (damage apply 0x44a9b0) | yes, 1.0.1 (release-2026.11.24.1) |
| potion-counter | 1.0.1 | signatures, calls only | yes, 1.0.1 (release-2026.11.18.2) |
| cartographer | 0.1.3 | 94 signatures, 29 hooks, 1 byte patch | retired (#2367); target has `cartographer.dll.back` |
| better-xp-bar | 1.0.1 | fixed RVAs, calls only | no |
| multispec | 1.0.1 | fixed RVAs, calls only, D2RCore ordinal 14 | no |
| player-bars | 1.0.0 | signatures, calls only | no |
| quick-npc | 1.0.1 | fixed RVAs, 2 MutationService hooks | no |
| scrollable-waypoints | 1.0.1 | 1 signature hook | no |
| better-auras | unreleased | fixed RVAs, 10 hooks | no |
| better-automap | unreleased | fixed RVAs, 2 hooks, key-slot write | no |
| monster-count | WIP | fixed RVAs, hooks | no |

PD2R core-rules leaves 0x44a9b0 free for dps-counter (`sacrifice.cpp:47`) and hooks unit death 0x44db20, the same entry
better-auras hooks (not shipped together).

## Key facts

- D2RLoader.exe 1.3.1 vs 1.4.0: game sections identical in VA/size; only loader sections changed (`.maho` 0x2a00 -> 0x3a00,
  `.seija`/`.koishi` moved). Sections are virtual, so code bytes need a memory dump (V headers).
- Target logs (1.4.0): dps-counter and potion-counter resolve the same RVAs as 93847 and turn on (V, load only).
- D2RCore export ordinals 1..8, 14 unchanged (V).
- Builds: 11/11 clean at the pin and at HEAD, same 15 pre-existing warnings; tests not run (V).

## Compatibility (1.4.0)

| Plugin | Classification |
|---|---|
| dps-counter | at risk (low-medium): load V, damage feed untested, CI-SDK-23 combat code nearby (H) |
| potion-counter | at risk (low): load V |
| better-auras | at risk (high), unreleased: C-01 |
| better-xp-bar | at risk, likely partially functional: C-02 |
| better-automap | at risk, likely partially functional: C-03 |
| multispec, quick-npc, player-bars, scrollable-waypoints, cartographer, monster-count | untested-blocked |

## Findings

| ID | Root cause | Severity | Confidence | Fix |
|---|---|---|---|---|
| C-01 | better-auras calls unguarded fixed address 0x3e2b64c in `.maho` (Q2) | high | medium | required before release |
| C-02 | better-xp-bar guard includes thunk displacement | medium | medium | required (guard after `FF 25`, or CI-SDK-24) |
| C-03 | better-automap compares Tab slot to fixed thunk 0x3e2b16c (CI-LOG-01, Q2) | medium | medium | required before release (CI-SDK-17) |
| C-04 | fixed RVAs for image 0x6ab3782c in 6 plugins | medium | medium | verify (RR-01, RR-08) |
| C-05 | combat/stat services (CI-SDK-19/22/23/24) near dps-counter and better-auras hooks (H) | medium | low | verify RR-05 |
| C-06 | d2r-tools SDK pin behind toolkit | low | high | optional |
| C-07 | build at HEAD declares ABI 5, rejected by 1.3.1 slots | medium | high | required on bump |
| C-08 | suite.json says loader 1.3.1 | low | high | required next release |
| C-09 | trust prompt: PD2R-bundled companions re-prompt on bump, locked while running (CI-SDK-08/10) | low | high | installer note |
| C-10 | native widget/key/combat services cover home-made code | info | high | optional |

## Runtime requests (lane R)

- RR-01 d2r-tools set on a 1.4.0 slot (Slot10/11 or another), town: every plugin's load log.
- RR-02/03/06 town: better-xp-bar text, better-automap Tab and wheel, multispec panel, player-bars, potion belt squares,
  waypoint scroll, quick-npc Ctrl+click trade.
- RR-04 town: better-auras aura select (C-01 crash check).
- RR-05 owner-run: dps-counter numbers in a fight. RR-07 owner-run: cartographer maps.
- RR-08 dump the 1.4.0 in-memory image for static signature and guard checks.

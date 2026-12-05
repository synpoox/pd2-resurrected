# Level 99 full-set glow

[#2082](https://github.com/synpoox/pd2-resurrected/issues/2082) changes the HD binding of `maxlevel_aura`. The legacy `Extra\\AuraThorns.dcc` from `d2data.mpq` and D2R's gold `AuraFanatic.dcc` have the same 20-frame loop and (-51, -90) anchor in a 94 × 118 envelope. Their aligned nontransparent masks overlap 99.8–99.9% by intersection over union. Both draw outward rays around an open centre. D2R's `fullsetgeneric` state points to `aura_fanatic`. Its HD mesh and billboard produce the same expanding, character-centred glow, with softer edges and depth blending.

## Rebuild the particle

Use [Nugwa628's HDKit FX at 4029d2d](https://github.com/Nugwa628/d2rAI-toolkit/tree/4029d2dc6c986243fab55fab569c3ea61d7c4018/hdkit/fx), as in [the Invader portal work](invader-portal-particles.md). Extract `data/hd/vfx/particles/overlays/paladin/aura_fanatic/aura_fanatic.particles` from D2R CASC (authored against 3.4 build 95032). Run from the upstream toolkit:

```sh
python -m hdkit.fx.cbvm tint aura_fanatic.particles mesh-green.particles 11 1.05 1.58 0.51 1
python -m hdkit.fx.cbvm tint mesh-green.particles maxlevel_aura_green.particles A 0.92 1.58 1.29 1
python -m hdkit.fx roundtrip maxlevel_aura_green.particles
python -m hdkit.fx.cbvm check aura_fanatic.particles maxlevel_aura_green.particles
```

The mesh binds `Color.Color` to stream `11` and the billboard binds it to `A` on all four platform graphs. The matching float4 stores occur only in those renderers' scripts. The edits affect six mesh stores and four billboard stores across shared and platform-specific scripts. Each tint preserves alpha and leaves the geometry, transform, events and timing intact. The billboard's stock gradient still contributes colour, so it uses a different tint from the mesh. The values were tuned against the legacy in-game glow.

The merge rule copies the native overlay, changes its particle dependency and component path together, and includes the authored particle in the import. The stock mesh and textures resolve from D2R. Keep the mod's toolkit pin for build and import.

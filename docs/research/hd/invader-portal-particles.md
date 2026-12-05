# Invader portal particle colours

For [#2193](https://github.com/synpoox/pd2-resurrected/issues/2193), the Invader unit uses a recolour of `vfx_town_portal_NewStuff_NewRed.particles` extracted from D2R 3.4 build 95032. Both paths in `invaderportal.json` point to `vfx_invader_portal_black.particles`. The unit's model, hit test and selection data are outside the change.

## Decoded fields

The five stock portal effects are PopcornFX 2.9.5 containers with magic `0xCA000B11`. All five round-tripped byte-for-byte through the [upstream HD effects decoder](https://github.com/Nugwa628/d2rAI-toolkit/tree/4029d2dc6c986243fab55fab569c3ea61d7c4018/hdkit/fx). The project's build and game tools use the repository's existing toolkit pin.

| Stock variant | Bytes | Objects | PC layers | PC renderers |
| --- | ---: | ---: | ---: | ---: |
| NewStuff | 699,806 | 6,421 | 45 | 26 |
| NewStuff_NewRed | 667,587 | 6,104 | 45 | 26 |
| NewStuff_RedVersion | 531,341 | 4,970 | 43 | 27 |

- `CLayerCompileCacheRendererParticleInput` links `Color.Color` and `Light.Color` to float4 layer fields. Field 4 of `CLayerCompileCacheField` is the constant slot when present and different from `0xffffffff`. Each float4 slot in field 0 of `CLayerCompileCache` occupies 32 bytes, with two copies of the four little-endian floats. `light` uses slot 1 in New Red, with approximately `(1, 0.202, 0.065, 1)` versus `(0.065, 0.235, 1, 1)` in NewStuff. `portalBack` already has `(0, 0, 0, 1)` in slot 4.
- Other fields are written by PopcornFX CPU VM scripts. For example, `New Wavelets` and `Overlapping Wavelets` feed `Color.Color` from float4 stream `15` in their respective layers. Stream identifiers are local to a layer. The recolour matches each renderer binding to its own scripts, then inserts a multiply by `(0, 0, 0, 1)` at each corresponding colour store. It zeros RGB in the constant-backed fields and their compiled copies as well. The edit covers each distinct graph referenced by the PC, Switch, PS4 and PS5 entries.
- Some surfaces sample `GradientRemap.GradientMap`. The shader applies particle colour after sampling the gradient. The edit retains the texture paths and animated alpha. Additive blending contributes no visible colour at zero RGB. `Transparency.Type = 2` enables alpha blending for `portalBack`, `portalEdge-Pulse`, `Russels Waves START` and `New Wavelets`, drawing the black centre and rim over the scene.

## Evidence

Matched offline renders at 0.5, 2 and 5 seconds showed the red flare and ring in the stock effect. Zeroing RGB removed the flare and left a faint ring. Alpha blending the four shape layers produced a black centre with an animated dark rim. The edited container and its scripts round-tripped byte-for-byte, and the offline VM ran the stock and edited variants.

## Legacy parity (#2833)

[#2833](https://github.com/synpoox/pd2-resurrected/issues/2833) reported that the effect above draws a hard, opaque black oval in game, while Legacy draws a see-through dark portal with a thick black smoky rim. Legacy measures ground ≈27, rim ≈0 and interior ≈18 (67% of the ground).

- Cause: `portalBack` is a `Diablo_Smoke_Mesh` sphere (`fx_mesh_portalSphere_01`) whose textures are all `default/White`. Its `Color.Color` is constant slot 4, so at `(0, 0, 0, 1)` with alpha blending it covers the portal completely. The dark wavelet rim then draws black on black and disappears. An offline render of the #2193 file matches the reported in-game shot.
- Fill: slot 4 alpha 1 → 0.45 in both `portalBack` layer objects (157 and 4493, all four platform graphs). Offline, the interior reads 65% of the ground.
- Rim: the multiply by `(0, 0, 0, 1)` that #2193 put before the colour store in the 12 `New Wavelets` and `Overlapping Wavelets` scripts becomes `(0, 0, 0, 4)`. Their black ring then stacks to Legacy's thickness, with the same meshes, masks and animation. RGB stays 0, and the weighted OIT resolve (`accum.rgb / accum.a`) of a black layer can only darken, so alpha above 1 cannot brighten anything.
- Checks: the file round-trips byte for byte. A CPU VM diff over every layer field at 0.5, 2 and 5 s changes only `portalBack` field `3` and the two wavelet colour streams `15`. Plateau-shaped fade curves and `copy_layer` duplicates were tried and dropped: the curves made no visible difference, and the duplicates attached to the wrong spawn event.

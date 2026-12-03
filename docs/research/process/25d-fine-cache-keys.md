# 2.5D map cache: fine code keys (#2505)

`tools/pd2_25d_install.py` caches each map's four steps (stage 1x, upscale, stage 4x, light + verify) under
`CACHE/maps/<key>` (#2459, #2463). Before #2505 a step's key held the whole file of its tool and of every `pd2_25d_*`
module it imports, and the installed tree's key held every `pd2_25d_*.py`. So:

- an edit to `pd2_25d_light.py` re-keyed stage 1x of all 132 maps (the stage imports `model_class` from it), and with it
  stage 4x and light;
- a comment, a docstring or a function no step runs re-keyed every map of that step;
- an edit to `pd2_25d_automap.py` (it builds no image) re-keyed the installed tree.

## What `PD2R_25D_FINE_KEYS=1` changes

`code_used(tool)` starts at the tool's `if __name__ == "__main__"` block and follows, by name, every top-level def,
class and assignment of a `tools/` module that reached code names (`H.draw`, `from M import x`, a bare name), plus each
reached module's import-time statements. Each is hashed as its AST without docstrings. `code_of` returns it when the
variable is set; the installed key then holds `code_used` of install and the three step tools instead of every file.

Limits: a name read by string (`getattr(module, "x")`) is not followed (none of the step tools does this); toolkit and
MXL code are keyed as before (MXL by its pinned files, the toolkit not at all).

## Measured (2026-12-03, `migration/loader-1.4.0` at cbe14c69)

| | current keys | fine keys |
|---|---|---|
| Hashing the code keys of 132 maps x 3 steps | 4.48 s | 0.21 s (each source parsed once per process) |
| Stage 1x re-keys, 26 pipeline commits on the 2.5D branch (c0cbfd96..b69488e5) | 4 | 3 (f37fba42 edited light only) |
| Installed-tree re-keys, 38 commits c0cbfd96..migration head | 10 | 9 (53104f68, automap only) |

Each stage 1x re-key is 132 rebuilds of stage 1x, stage 4x and light (upscale hits when the 1x atlases are unchanged).

## The one-time re-key

Turning the variable on changes every key once: every map's four steps miss on the first build (the upscale's
Real-ESRGAN tile cache still hits, so no GPU drawing unless the atlases changed) and a new installed tree is published.
Measured clean CPU time per map: 9 s (djinnsdomainboss) to 60 s (shadowsofwestmarchv1); the outputs were byte-identical
to the cached ones (tree sha of every step). The old entries stay until pruned (#2506).

To activate (owner approval first): set `PD2R_25D_FINE_KEYS=1` for every lane and install that shares
`PD2R_25D_CACHE`, run one install, then make it the default in a follow-up PR. Lanes without the variable keep the
current keys and still hit the old entries.

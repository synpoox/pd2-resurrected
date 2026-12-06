"""MXL2012-D2R's floor and sprite colour corrections, vendored for pd2_art_register.py (#2921): match_paving_tone,
lift_shadows, void_floors and clear_void_floors, with the diamond helpers void_floors needs. Copied unchanged from
MXL2012-D2R tools/maps_upscale.py @ af17598350f8cd3e3c385aea43b8bfab20e2a800 (lines 55-135 and 200-216); the
licence below is theirs. Each takes a whole atlas (pixels at `scale` x, classic source, places, rects); a one-cell
atlas is one tile.

MIT License

Copyright (c) 2026 mxl2012-d2r contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
import numpy as np


def match_paving_tone(pixels, source, places, rects, scale, mains=(20, 22)):
    """Match the broad colour of each imported complete floor variant to its DT1 variant, keeping painted detail and
    alpha: the tiles of main index `mains` (Tran's paving), every complete floor tile when mains is None. Native (1x)
    art is the DT1 already; near-black void fill is left to clear_void_floors."""
    if scale <= 1:
        return
    for key, (ax, ay) in places.items():
        if (mains is not None and key[1] not in mains) or rects[key] != (0, 0, 160, 79):
            continue
        src = source[ay:ay + 79, ax:ax + 160]
        if mains is None and src[..., :3][src[..., 3] == 255].max(initial=0) < VOID_DARK:
            continue
        tile = pixels[ay * scale:(ay + 79) * scale, ax * scale:(ax + 160) * scale, :3]
        yy, xx = np.ogrid[:79, :160]
        interior = (40 - abs(yy - 39) - abs(xx - 79.5) / 2 > 4) & (src[..., 3] == 255)
        if not interior.any():
            continue
        reduced = tile.reshape(79, scale, 160, scale, 3).mean(axis=(1, 3))
        delta = src[..., :3][interior].mean(axis=0) - reduced[interior].mean(axis=0)
        if np.max(np.abs(delta)) > 2:
            tile[:] = np.clip(np.rint(tile + delta), 0, 255)


def lift_shadows(pixels, source, places, rects, scale, most: float = 6.0, least: int = 50):
    """Lift the darkest values of each sprite in an imported atlas to its DT1 variant's, keeping midtones, highlights,
    hue and alpha: a repaint whose mortar and ironwork go darker than classic's (Duncraig) reads near-black in HD, where
    no key light can brighten it. Per sprite with at least `least` opaque DT1 pixels, the lift is the classic minus the
    painted 2nd percentile of display luma (0 to `most`), added to every channel and fading to nothing at the classic
    lower quartile (a quadratic toe, monotonic since the lift is at most half the quartile)."""
    weights = np.array([0.2126, 0.7152, 0.0722])
    for key, (ax, ay) in places.items():
        x0, y0, x1, y1 = rects[key]
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0:
            continue
        src = source[ay:ay + h, ax:ax + w]
        opaque = src[..., 3] == 255
        if opaque.sum() < least:
            continue
        tile = pixels[ay * scale:(ay + h) * scale, ax * scale:(ax + w) * scale, :3]
        reduced = tile.reshape(h, scale, w, scale, 3).astype(np.float64).mean(axis=(1, 3))
        classic = src[..., :3][opaque].astype(np.float64) @ weights
        lo, knee = np.percentile(classic, [2, 25])
        lift = float(np.clip(lo - np.percentile(reduced[opaque] @ weights, 2), 0.0, min(most, knee / 2)))
        if lift < 1.0:
            continue
        luma = tile.astype(np.float64) @ weights
        toe = lift * np.clip(1.0 - luma / knee, 0.0, 1.0) ** 2
        tile[:] = np.clip(np.rint(tile + toe[..., None]), 0, 255)


VOID_DARK = 12  # a floor whose every opaque DT1 pixel has all channels under this is void fill (sprite_scene.BLACK)


def void_floors(source, places, rects, dark: int = VOID_DARK) -> list:
    """The complete floor diamonds that are only near-black fill (Tran's (0, 4, 18): flat (8, 4, 4)). Classic shows them
    as plain black under its ambient light."""
    out = []
    for key, (ax, ay) in places.items():
        if rects[key] != (0, 0, 160, 79):
            continue
        tile = source[ay:ay + 79, ax:ax + 160]
        opaque = tile[..., 3] == 255
        if opaque.any() and is_diamond(tile) and tile[..., :3][opaque].max() < dark:
            out.append(key)
    return out


def clear_void_floors(px, source, places, rects, scale, pad):
    """Make void floors (void_floors) plain black in the final albedo and return the guide atlas for pad_floor_edges with
    their colour black too. Imported 4x art painted them black inside, and pad_floor_edges blended the DT1's (8, 4, 4)
    back in along every edge: a faint diamond outline around each void cell in game. A tile whose art was repainted
    brighter (mean of any channel at or over VOID_DARK) is art, not void, and stays as painted. Alpha is kept."""
    guide = source.copy()
    for key in void_floors(source, places, rects):
        ax, ay = places[key]
        art = px[ay * scale:(ay + 79) * scale, ax * scale:(ax + 160) * scale]
        if art[..., :3][art[..., 3] > 0].mean(axis=0).max() >= VOID_DARK:
            continue
        guide[ay:ay + 79, ax:ax + 160, :3] = 0
        px[max(0, ay - pad) * scale:(ay + 79 + pad) * scale, max(0, ax - pad) * scale:(ax + 160 + pad) * scale, :3] = 0
    return guide

def diamond_alpha(h: int, w: int, scale: int, grow: float = 1.5) -> np.ndarray:
    """(h*scale, w*scale) uint8: the floor diamond inscribed in the tile's rectangle, edge anti-aliased over one pixel,
    `grow` classic pixels wider."""
    H, W = h * scale, w * scale
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2.0, H / 2.0
    d = np.abs(xx + 0.5 - cx) / (W / 2.0 + grow * scale) + np.abs(yy + 0.5 - cy) / (H / 2.0 + grow * scale / 2.0)
    edge = (1.0 - d) * (H / 2.0)            # distance inside, in output pixels (along y)
    return (np.clip(edge + 0.5, 0, 1) * 255).astype(np.uint8)


def is_diamond(px: np.ndarray) -> bool:
    """The tile's alpha is (nearly) the full floor diamond."""
    h, w = px.shape[:2]
    ideal = diamond_alpha(h, w, 1, 2.0) > 127      # classic diamonds are 4 px wider per row than the inscribed one
    got = px[..., 3] > 0
    return (got & ideal).sum() / max((got | ideal).sum(), 1) > 0.93

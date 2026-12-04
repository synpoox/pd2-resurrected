"""Pack the owner-supplied #2810 map art into the existing map item paths.

Run from the mod worktree with Pillow and the D2R 93847 units palette in
MODKIT_CACHE (or the pinned toolkit's default cache).
"""

import csv
from pathlib import Path

from PIL import Image

import pd2_art
import pd2_table

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "merge/art/map-items"
DATA = ROOT / "files/data"

MAP_ART = {
    "m30": "purple_rune_01",       # Plains of Torment
    "m31": "purple_rune_02",       # Sanctuary of Sin
    "m32": "purple_rune_03",       # Steppes of Daken-Shar
    "m33": "ember_hourglass",      # Zhar's Sanctum
    "m34": "thornbound_blood_seal", # Warlord of Blood
    "m35": "floating_sanctuary",   # Fallen Gardens
    "m36": "frozen_bell",          # Imperial Palace
    "m37": "void_eclipse",         # Outer Void
    "m38": "ammonite_fossil",      # City of Ureh
    "m39": "amber_scarab",         # Djinn's Domain
    "m40": "mechanical_iris",      # Na-Krul's Abyss
}


def main() -> None:
    with (DATA / "global/excel/misc.txt").open(newline="", encoding="latin-1") as table:
        invfiles = {row["code"]: row["invfile"] for row in csv.DictReader(table, delimiter="\t")}
    dc6, _, images = pd2_art.modkit()
    palette = dc6.palette((pd2_table.D2R_DATA / "global/palette/units/pal.dat").read_bytes())
    for code, source in MAP_ART.items():
        stem = invfiles[code]
        with Image.open(ART / f"{source}.png") as image:
            hd = image.resize((98, 98), Image.Resampling.LANCZOS)
            classic = image.resize((28, 28), Image.Resampling.LANCZOS)
        sprite = DATA / "hd/global/ui/items/misc/pd2" / f"{stem}.sprite"
        images.write_sprite(sprite, (98, 98, hd.tobytes()))
        frame = dc6.encode((28, 28, classic.tobytes()), palette)
        dc6.write(DATA / "global/items" / f"{stem}.dc6", [frame])


if __name__ == "__main__":
    main()

"""Rebuild Decoy's two-shot body and bow banks from the pinned D2R extraction.

    py -3 tools/pd2_decoy_strafe_hd.py --d2r <extracted data directory>

Uses the pinned toolkit's HDKit animation writer. Install the HDKit dependencies
before running this script. Generate the bindings with pd2_sequence_states_hd.py.
"""

import argparse
import csv
import sys
from pathlib import Path

import pd2_table
from pd2_sequence_states_hd import DECOY_STRAFE_ANIMATION, DECOY_STRAFE_CLIP, ROOT

SOURCE_FPS = 60
SEQUENCE_FPS = 25
SAMPLE_FPS = 200
NAVI = Path("hd/character/npc/navi/animation")

# Source frame before the snap and the measured release, for matching body and bow motion.
SOURCES = {
    DECOY_STRAFE_CLIP: (NAVI, "attack1", 21, 23.5),
    "long_bow": (NAVI / "weapon", "attack1_long_bow", 21, 24.5),
    "short_battle_bow": (NAVI / "weapon", "attack1_short_battle_bow", 15, 17.5),
}


def visual_schedule(table: Path) -> tuple[int, tuple[float, float]]:
    with table.open(encoding="utf-8-sig", newline="") as stream:
        rows = [row for row in csv.DictReader(stream, delimiter="\t") if row["sequence"] == "seq_dopplestrafe"]
    steps = tuple(i for i, row in enumerate(rows) if row["event"] == "2")
    if len(rows) != 12 or steps != (2, 6):
        raise ValueError(f"Decoy SQ schedule changed: {len(rows)} steps, releases {steps}")
    # SQ starts before the HD clip reaches its first sampled draw and still has a recovery window after
    # the second missile. These authored offsets align both stock Navi release poses with the live SQ events.
    return len(rows) + 2, (steps[0] + 0.9, steps[1] + 0.45)


def write_banks(d2r: Path, out: Path, frames: int, releases: tuple[float, float]) -> None:
    toolkit = pd2_table.toolkit(ROOT)
    sys.path.insert(0, str(toolkit / "tools" / "hdkit"))
    import numpy as np
    from hdkit.formats import d2r_mesh
    from hdkit.monster3d.s5_death import ClipWriter
    from hdkit.view import gr2

    def retime(writer, wrapper, dimension, times, source_times, quaternion=False):
        curve = gr2.curves.decode(wrapper, dimension)
        if curve.controls is None or len(curve.controls) < 2:
            return
        values = np.array([gr2.sample_curve(curve, t, dimension) for t in source_times])
        if np.allclose(values, values[0], rtol=0, atol=1e-7):
            return
        if quaternion:
            for i in range(1, len(values)):
                if values[i - 1] @ values[i] < 0:
                    values[i] *= -1
        wrapper["CurveData"] = writer.curve_k(times, values.ravel())

    _, donor = gr2.load_tree((d2r / NAVI / "combined.animations").read_bytes())
    writer = ClipWriter(donor)
    middle = sum(releases) / 2
    duration = frames / SEQUENCE_FPS
    times = np.arange(round(duration * SAMPLE_FPS) + 1) / SAMPLE_FPS
    anchors = np.array((0, releases[0] - 0.5, releases[0], middle,
                        releases[1] - 0.5, releases[1], frames)) / SEQUENCE_FPS
    half = np.searchsorted(times, middle / SEQUENCE_FPS)

    for name, (folder, stock_name, peak, release) in SOURCES.items():
        model, tree = gr2.load_tree((d2r / folder / "combined.animations").read_bytes())
        attack = next(clip for clip in tree["Animations"] if clip["Name"] == stock_name)
        source = (0, peak / SOURCE_FPS, release / SOURCE_FPS, attack["Duration"])
        source_times = np.concatenate((np.interp(times[:half], anchors[:4], source),
                                       np.interp(times[half:], anchors[3:], source)))
        for group in attack["TrackGroups"]:
            for track in group["TransformTracks"]:
                retime(writer, track["OrientationCurve"], 4, times, source_times, quaternion=True)
                retime(writer, track["PositionCurve"], 3, times, source_times)
                retime(writer, track["ScaleShearCurve"], 9, times, source_times)
            for track in group["VectorTracks"]:
                retime(writer, track["ValueCurve"], track["Dimension"], times, source_times)
        attack["Name"] = name
        attack["Duration"] = float(times[-1])
        attack["TimeStep"] = 1 / SAMPLE_FPS
        tree["Animations"] = [attack]
        tree["TrackGroups"] = attack["TrackGroups"]
        tree["FromFileName"] = DECOY_STRAFE_CLIP
        bank = DECOY_STRAFE_ANIMATION if name == DECOY_STRAFE_CLIP else DECOY_STRAFE_ANIMATION / name
        target = out / bank / "combined.animations"
        d2r_mesh.write_model(model, tree, target)
        print(f"wrote {target}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d2r", default=pd2_table.D2R_DATA, type=Path)
    parser.add_argument("--out", default=ROOT / "files" / "data", type=Path)
    args = parser.parse_args()
    schedule = visual_schedule(ROOT / "files" / "data" / "global" / "excel" / "monseq.txt")
    write_banks(args.d2r, args.out, *schedule)


if __name__ == "__main__":
    main()

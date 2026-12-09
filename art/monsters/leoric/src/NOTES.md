# Leoric (#3117): how the master was made

Made with the toolkit's monster author (`python -m assetkit.monster3d author run <work>`) on the concept in `../ref/`,
then finished by hand in Blender 4.5 with the scripts in this folder. `run_all.sh` replays the hand steps on the
author's `master.blend`.

## Author phases (toolkit)

- image3d: TripoSG, run locally, seed 48 (a killed qa run had re-rolled it to 49; 48 was restored by hand).
- refine, rig (donor `skeleton1`), texture, clips: as the toolkit makes them. Hand fixes: voxel 0.02, dropped parts,
  joints and props placed by hand on the fit rig.
- qa: `overlap_min` 0.72 for Leoric only (`author.json`, approved by the owner).

## Hand steps (this folder, in order)

1. `dom_bl.py`: the dominant bone of each vertex of the author's mesh (`dom.npz`, used by the recolour).
2. `fist4_bl.py`: the sword (`blade_sel.npy`, the sword's vertices in the author's mesh) is re-seated on skeleton1's
   own weapon grip: blade along `R_weapon_attach` +y, which is how D2R's sword models sit on that bone. The forearm
   is lengthened with new geometry (radius and ulna) and a skeletal fist is modelled round the grip: metacarpals,
   four fingers of three phalanges each, and a thumb lying along the grip toward the tip. All of it is rigid on
   `R_Wrist`.
3. `hang4_bl.py`: NU and WL, the arm hangs down and back and the blade trails behind him, about 40° below horizontal
   (the owner's pose reference).
4. `retime2_bl.py`: A1 and A2 are skeleton1's own 1hs swings, retimed (slow windup, fast strike onto the hit frame,
   2-frame impact hold, slow recovery). The body drops and leans into the impact, and the feet stay planted by leg IK.
5. SC, GH, DT and DD are skeleton1's clips unchanged.
6. `repaint2.py`: the owner's palette (it replaces the concept's browns): black tattered robe, ivory bone, tan armour
   with gold trim, gold crown, grey steel blade, dark leather grip, the green glow kept. The metal is a little
   less rough.
7. `thumbcheck_bl.py`: the angle between the thumb and the guard-to-tip line on every frame of every clip. It fails
   over 30°. The result was worst 17.9° (walk, frame 41).

Then `author run <work> --only export`, `qa` and `integrate`.

## Gameplay

The skeleton summon is removed on the owner's order (`monstats.txt` Skill1, Sk1mode and Sk1lvl cleared).

## Rig pass 2 (`src/rig2/`)

The look is unchanged (same mesh, textures and albedo). The rig and clips were remade from `master.remake.blend` to fix
the 8 rig faults; the result is `master.rig.blend`, from which the HD and Legacy art here were exported.

1. `seat_bl.py`, `sword_bl.py`: the blade is seated in the right fist on a grip bone, the right thumb toward the tip
   (`fidelity grip --seat`: all 8 sectors closed).
2. `fix_bl.py` (`LEO_SMOOTH=30`): weights. The robe is taken off `L_Clavicle`; the sleeves, both forearms and the
   fists are rigid envelopes on their own vertices (an upper-arm envelope tore the shoulder, so the shoulder is left to
   the smoothing); 30 smoothing passes. The skirt panels go on the cloth chain, blended off the thigh and calf.  A sheet
   of sliver faces jutting below the right elbow (the "beak") is cut, a local mesh cut. The black disc at the fist is
   gone: the rest three-quarter view shows the fist closed round the seated grip.
3. `polish2_bl.py` (`LEO_RPDOWN=0.5`): the 8 approved clips re-applied on the new rig from `motion.py`, same motion and
   COF timing. Both hands are on the grip: the left hand is solved where the right fist really is (`hands.json`, `lc.txt`),
   and its wrist roll about the forearm is moved into the forearm roll (it wrung into a ribbon in SC). The right shoulder
   is lowered. Cloth springs are soft-clamped (tanh, 35°) with a per-clip gain so no panel passes 45° (gethit peaked
   at 1100° before); the tabard's hang toward the ground scales with how upright the torso is. In DT and DD a knee
   that would sink below the ground is straightened toward the foot, blended by how far it sinks.
4. Checks: `fidelity gripframes` (thumb 20.2° in every frame of every clip, off hand 0.0 from the axis:
   `gripframes12.json`), `fidelity grip` (`grip12.json`), `stretchloc_bl.py` (worst excess A1 101.6, from 82x stretch
   in the first rig), `fidelity headcheck` 0.016 (limit 0.02), `fidelity lumcmp` vs skeleton1 x0.89, `author check` all
   modes agree. Every frame of every clip at facings 0/16/40 was reviewed at full size (`prev.sh`, `review.py`).

The `rig2/` scripts read the run folder from `LEORIC_WORK` (it holds `master.remake.blend`, `anim/`, `rig2/`, `monster.json` and
`assetkit.toml`), the toolkit checkout from `TK`, and Blender from `BLENDER` (default `blender` on the PATH).

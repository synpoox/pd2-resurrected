# Original monster art

PD2R gives some monsters new art of its own: one Blender master per monster builds both the native HD model and the
classic (Legacy) sprites, so the two renderers show the same design. The route and its commands are the toolkit's
`docs/monster-authoring.md`; this page is how PD2R uses it. Epic: [#3096](https://github.com/synpoox/pd2-resurrected/issues/3096).

## Rules

- Only new art. PD2's sprites and models set the technical contract (modes, frame counts, speeds, events, directions,
  box sizes) and nothing else: never copy, trace or rebuild them.
- Gameplay stays: keep each mode's classic frame count and COF speed and the frame events, so `animdata.d2`, AI and
  hit and cast timing do not change.
- The HD unit reuses a vanilla donor's skeleton, clip slots and state machine, read from the player's own game copy.
  No donor art is shipped.

## Source

`art/monsters/<monster>/monster.json` holds the monster config: unit and folder names, donor, classic token, every
mode's action, frame count, speed and events, and the Legacy output settings. The master `.blend` and its paint maps
sit beside it once the art is approved. The built files go into `files/data` (`hd/character/enemy/<unit>/`,
`global/monsters/<token>/`), with `manifest.json` from `author manifest` recording the toolkit commit, Blender version
and the hash of every input and output.

| Monster | Token | Donor | Status |
|-|-|-|-|
| Iskatu | `!8` | `megademon1` | pipeline proven with a test model ([#3097](https://github.com/synpoox/pd2-resurrected/issues/3097)); art direction waits for the owner ([#3099](https://github.com/synpoox/pd2-resurrected/issues/3099)) |

## Build

From the toolkit root (`PYTHONPATH=.`, `HDKIT_CONFIG` naming a `hdkit.toml` whose `[monster3d]` points at your game
data; Blender 4.5 LTS as `BL`), with the master `iskatu.blend` modelled from `rig.blend` (step 3 of the toolkit guide),
 `M=<mod>/art/monsters/iskatu` and `W` a work folder outside the repo:

```
python -m hdkit.monster3d author rig --monster $M/monster.json $W/rig.json
BL -b --factory-startup -noaudio --python hdkit/monster3d/blender/author_bl.py -- rig $W/rig.json $W/rig.blend
BL -b $M/iskatu.blend -noaudio --python hdkit/monster3d/blender/author_bl.py -- export $W/export
python -m hdkit.monster3d author hd --monster $M/monster.json $W/export $W/stage
BL -b $M/iskatu.blend -noaudio --python hdkit/monster3d/blender/author_bl.py -- render $M/monster.json $W/render --ss 2
python -m hdkit.monster3d author legacy --monster $M/monster.json $W/render $W/data
python -m hdkit.monster3d author check --monster $M/monster.json $W/stage $W/data
python -m hdkit.monster3d author sheet --monster $M/monster.json $W/stage $W/data $W/sheet.png
python -m hdkit.monster3d author manifest --monster $M/monster.json $M/iskatu.blend $W/export $W/stage $W/data $W/manifest.json
```

Then copy the contents of `$W/stage/overlay` into `files/data` and `$W/data/global` into `files/data/global`, add the model
index records (`author index ... files/data/hd/model_lod_desc.bin`), map the monster to the unit in
`merge/monsters-hd.tsv` and `files/data/hd/character/monsters.json` (keys case-sensitive), and check every mode in
game in both renderers.

The toolkit's `examples/monster_author/proto_biped_bl.py` makes a test master on the same rig, for checking the route
without real art.

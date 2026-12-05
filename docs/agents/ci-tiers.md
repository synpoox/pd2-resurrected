# CI tiers

Two CI tiers check a pull request, and some tests run only on the owner's machine. Only `table-diff` proves the mod's
game data matches PD2; a green hosted tier never does.

| Tier | Checks | Runs on | Inputs | Proves |
|---|---|---|---|---|
| Hosted | `hosted / hosted-pin (no game data)`, `hosted / hosted-python (ubuntu-latest \| windows-latest, no game data)`, `hosted / hosted-plugin (windows-latest, no game)`, `hosted-portability (no game data)` (`.github/workflows/hosted.yml`, the toolkit's `hosted-mod.yml` and `check_public.py --portability`) | Clean GitHub-hosted runners, `contents: read`, no secrets | The checkout, the public toolkit at `toolkit.version`, pinned pip packages and the pinned SQLite amalgamation | Tool tests on synthetic fixtures and the committed tables, ruff, the plugins compile and pass their ctest checks, no private or machine paths (exceptions: `check_public.allow`) |
| Trusted | `table-diff` (`gate.yml`), `unit` (`tests.yml`) | The owner's self-hosted runner | The above plus D2R's stock files (toolkit `modkit`, CascLib) and the shared build cache | `table-diff` is the parity gate: every PD2 table and HD file still matches the baseline (`tools/pd2_diff.py`). `unit` adds the D2R stock-file tests and the plugin build |
| Local | `py -3 -m unittest discover -s tools/tests` | The owner's machine, with the PD2 extract (`PD2R_CACHE`) and the `PD2R_*` inputs set | The above plus the PD2 extract and the 2.5D inputs | The PD2-extract and 2.5D-input tests, which skip in both CI tiers |

## Rules

- `table-diff` and `unit` stay the required checks. No hosted job takes either name, and a skipped run of either must
  never count as passing (#897, #901): fork PRs fail them on purpose.
- A tool test that needs game data or a local input skips with a reason that starts `trusted-tier:` (it runs on the
  owner's runner or machine only). In a hosted log, every `skipped 'trusted-tier: ...'` line is a check that did not
  run there, not a pass. A skip that starts `windows-only:` needs a Windows junction or kernel32 call and skips on the Ubuntu hosted job. A skip that starts `no toolkit:` means the toolkit, or a toolkit commit a test needs, is
  missing: on the hosted tier only the pin-ancestry check skips this way (its toolkit clone is shallow).
- `hosted.yml` pins the toolkit's `hosted-mod.yml` by commit, apart from `toolkit.version`: bump the two together
  (`test_hosted_workflow` checks that `toolkit.version` is an ancestor of the `uses:` commit).
- `hosted.yml` runs on every pull request (fork PRs included) and on dispatch; in a fork's own Actions, dispatch it.
  The `hosted` checks are not required (S4 dropped by the owner, [fork-validation.md](fork-validation.md)).
- Only a run in this repository that is not a fork PR reaches the self-hosted runner; a fork PR gets `table-diff` and
  `unit` from a maintainer's dispatch of its reviewed SHA ([fork-validation.md](fork-validation.md), #2525).

## What the hosted tier skips

All other tool tests run on both CI tiers. These skip on the hosted tier with a `trusted-tier:` reason. Only the
D2R stock-file group runs in trusted `unit`; the PD2-extract and 2.5D-input groups run only locally (the Local row):

- PD2 extract (`pd2_table.pd2_excel`): `test_act5_monpreset`, `test_monprop_skill_ids`, `test_native_map_items` (type2 per tier),
  `test_skill_icons` (hireable lines), `test_vendor_sell_refusals`. They skip only on CI or on a machine with neither
  `PD2R_CACHE` nor a `pd2-data` folder; an emptied or missing extract fails them (#2858).
- D2R's stock files (toolkit `modkit` with CascLib and a game install): `test_dclone_ring_hd`, `test_hd_unit_copies`,
  `test_invader_dress`, `test_invaders_hd`, `test_panels` (two art rebuilds), `test_pd2_25d_automap` (lvltypes),
  `test_sequence_states_hd` (generator output).
- Local 2.5D inputs (`PD2R_MXL`, `PD2R_S14`, `PD2R_D2R_EXTRACT`, `PD2R_ESRGAN`): `test_pd2_25d_light`,
  `test_pd2_25d_stage` (MXL merge, deterministic build), `test_pd2_25d_upscale` (deterministic 4x build).

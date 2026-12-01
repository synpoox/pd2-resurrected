# Contributing

PD2 Resurrected is a Diablo II: Resurrected mod; players: see the [README](README.md). This page is the one entry point for contributors. Contributions are under the MIT license ([LICENSE](LICENSE)).

Security problems: do not open a public issue; see [SECURITY.md](SECURITY.md).

## What you need, by contribution type

| You want to | You need | Start at |
|---|---|---|
| Not sure where to start | Nothing | [Contribution pathways](docs/contributions/pathways.md): a first task, check and credit for each type |
| Fix or write docs | A text editor and git | [Docs](#docs) |
| Change data tables (items, skills, monsters, strings) | git, Python 3.13 (`py`), the [d2rAI-toolkit](#setup) | [Data tables](#data-tables) |
| Contribute art (icons, HD assets) | Same as data tables, plus [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/releases) only if you upscale PD2 frames | [Art](#art) |
| Test in game, report bugs | D2R and the released mod ([README](README.md)) | [QA](#qa-and-game-testing) |
| Change native plugins (C++) | Data-table setup, CMake, Visual Studio, D2R | [Plugins](#native-plugins) |

None of this needs the owner's drives, test slots, CI runners or any AI tool.

## Architecture in brief

- The mod's data is committed in `files/data/`; those tables are the source ([ADR 0007](docs/adr/0007-mod-data-committed-tables-are-the-source.md)). No Blizzard files or PD2 archives are committed.
- `plugin/` builds the D2RLoader plugins (`core-rules` PD2's engine rules, `core-events` native maps and events, `core-ui` item pictures and stack screens); split by multiplayer scope in [ADR 0004](docs/adr/0004-plugins-split-by-multiplayer-scope.md).
- `tools/` holds the build, install, import and diff scripts; `tests/` their tests and the in-game checks.
- Decisions: [`docs/adr/`](docs/adr/). Terms: [`GLOSSARY.md`](GLOSSARY.md). Docs index: [`docs/README.md`](docs/README.md). Plan: [map issue #143](https://github.com/synpoox/pd2-resurrected/issues/143).

## Setup

Reproducible setup and a diagnostics command are planned ([#2522](https://github.com/synpoox/pd2-resurrected/issues/2522)). Until then, setup is manual:

1. Fork and clone this repository; branch from `main`.
2. Check out the d2rAI-toolkit at the commit in `toolkit.version`. The tools find it through `D2R_TOOLKIT`, else the nearest `d2rAI-toolkit` folder up the tree, and warn when its HEAD differs from the pin.
3. Install D2R (needed for build, install and in-game checks, not for docs).

```bash
py -3 <toolkit>/release/companions.py fetch
py -3 -m modkit build .
py -3 <toolkit>/release/companions.py install --game DIR
```

`<toolkit>` is the toolkit checkout. Run `modkit` and the last command with it on `PYTHONPATH`. `companions.py fetch` downloads the pinned companion plugins in `companions/manifest.json` (SHA-256 checked, never committed); `install` is `modkit install` plus the companions, plugin settings (`companions/config/`) and the vanilla tables the loot filter needs. The data is already committed, so no extract or merge runs per build. Only maintainers bump the toolkit pin.

Run the tool tests before you push (no PD2 data needed):

```bash
py -3 -m unittest discover -s tools/tests
```

## Docs

Edit the Markdown and open a PR. Docs-only PRs (`*.md`, `docs/`, `changelog.d/`, but not `docs/deviations.md`) skip `table-diff`, but `unit` still runs on every PR and shows red on a fork PR by design; a maintainer merges them.

## Data tables

Edit the table or JSON in `files/data/`; never add a JSON patch. D2R JSON keys are case-sensitive (see [AGENTS.md](AGENTS.md), "Mod data"). Anything that deliberately differs from PD2 gets a row in [docs/deviations.md](docs/deviations.md), which is the table-diff gate's input. Check your change with the tool tests and, for a work item's scope, paste the output into the PR:

```bash
py -3 tools/pd2_diff.py --scope P2
```

The gate needs a PD2 install (`pd2-baseline.json`), which most contributors do not have: say so in the PR and a maintainer runs it.

## Art

Put HD assets where the existing ones live (`art/`, `merge/art/`, `files/`); ask in the issue if unsure. Ascendant-specific assets: [docs/contributions/ascendant-assets.md](docs/contributions/ascendant-assets.md). Do not commit Blizzard or PD2 files.

## QA and game testing

Open an issue with the steps to reproduce. Manual regression checks: [docs/testing/TESTING.md](docs/testing/TESTING.md). Console commands: [docs/console-commands.md](docs/console-commands.md). Never install into your own game: test in a copy of D2R.

- **Manual development install:** `tools\install.ps1 -Game <your D2R copy> -Data .` into any D2R folder that is not a test slot. It keeps the copy's savepath and leaves unrelated plugins in its game-wide `d2rloader\plugins`; only our old copies move out.
- **Test slots, at any path:** a slot is whatever your toolkit testing config names (`game.slots_dir`/`slot_dirs`; copy the toolkit's [`testing/testing.example.toml`](https://github.com/synpoox/d2rAI-toolkit/blob/931c80737554126348529f3b3635b18e58a39cc5/testing/testing.example.toml), see its `testing/README.md`). Set `MODKIT_TESTING_CONFIG` to it, lock the slot (`testing/game_slots.py lock <N> <you>`) and set `MODKIT_RUN=<you>`: `install.ps1` refuses an unlocked slot, the config's `install_dir` (your source game) and a slot of another config before writing anything, and installs into the slot's own save folder.
- With no testing config found, only a `D2RLoader-s<N>.exe` in the folder (a slot's loader copy) keeps `install.ps1` off a slot. `-DryRun` on a slot still needs its lock.
- `-DryRun` prints what would be copied and moved and writes nothing. Moved plugins go to `-BackupDir`, else `MODKIT_BACKUPS`, else `backups\` beside the testing config, else `~\.d2r-modkit\backups` (never inside the game folder).

## Native plugins

Plugin layout is above. Shared code (log, guards, the `d2r::api` binding and engine addresses other projects use) comes from d2rAI-toolkit's `shared/plugin-common`, found by the toolkit finder (`D2R_TOOLKIT` or `-DD2R_TOOLKIT=<checkout>`, else a walk up), together with the PluginSDK in its `third_party/PluginSDK` (this repo has no PluginSDK copy of its own); the addresses only PD2 uses live in `plugin/common/pd2_engine.h`.

```powershell
powershell -ExecutionPolicy Bypass -File plugin\build.ps1
powershell -ExecutionPolicy Bypass -File tools\install.ps1 -Game <D2R folder> [-Data <modkit project>]
```

Rules for new rules, hooks and logging are in [AGENTS.md](AGENTS.md), "Plugin code". Game checks for d2rAI-toolkit's `game_checks.py` are in `tests/game/` (setup and run in `core_rules_checks.py`).

## Pull requests

- Branch from `main`. A next/main branch split is planned ([#2444](https://github.com/synpoox/pd2-resurrected/issues/2444)) and is not live.
- The PR body opens with `Closes #<n>` (or `Part of #<n>`); open an issue first if there is none.
- Add `changelog.d/<issue>-<slug>.md`, one plain sentence, for anything a player would notice. Never edit `CHANGELOG.md`.
- Validation has two tiers. Anyone can run the tool tests locally. The `table-diff` gate and `unit` checks run on a self-hosted runner, which pull requests from forks cannot use: they show `table-diff` and `unit` red by design ([#901](https://github.com/synpoox/pd2-resurrected/issues/901)), and a maintainer re-runs them from a branch in this repository. A hosted tier that needs no game data is defined, with what each tier proves, in [docs/agents/ci-tiers.md](docs/agents/ci-tiers.md); it runs on manual dispatch until it is switched on for pull requests ([#2525](https://github.com/synpoox/pd2-resurrected/issues/2525)).
- Data-only changes (tables and JSON in `files/data/`) merge on review plus the gate; no game check. Any other code change gets a brief in-game check (Hell, a level 99 character) before merge. A maintainer can run it for you; say in the PR what you tested.

## Finding a task and getting credit

- Pick an issue labelled [`good first issue`](https://github.com/synpoox/pd2-resurrected/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) or [`help wanted`](https://github.com/synpoox/pd2-resurrected/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22); `area:*` labels show the kind of work.
- Claim it by commenting; a maintainer assigns you; nobody else picks it up. Agents skip assigned and labelled issues. Details: [docs/agents/triage-labels.md](docs/agents/triage-labels.md).
- Credit: a squash merge keeps you as the commit author, so you appear in the repository history and contributor list. For a player-visible change, add a `changelog.d/<issue>-<slug>.md` fragment; end the fragment line with `(#<issue>, thanks @<handle>)`. The fold copies the line verbatim into `CHANGELOG.md`, which keeps it; player patch notes carry no issue numbers or handles, so the maintainer leaves it out there.

## Maintainers and agents

Release, PD2 import, runners, game slots and AI-lane rules are not needed to contribute: [docs/process/maintainer-release.md](docs/process/maintainer-release.md), [docs/agents/maintainer.md](docs/agents/maintainer.md), [AGENTS.md](AGENTS.md).

# Contributor qualification runbook

Checklist for [#2531](https://github.com/synpoox/pd2-resurrected/issues/2531) (epic [#2520](https://github.com/synpoox/pd2-resurrected/issues/2520)):
an independent tester, on a clean Windows machine, follows [CONTRIBUTING.md](../../CONTRIBUTING.md) as a stranger would and
records whether each step works. Nothing here is run by an owner lane, and recruitment stays closed until the owner approves it.

Run it only after the next/main cutover ([#2449](https://github.com/synpoox/pd2-resurrected/issues/2449)) and fork
validation ([#2525](https://github.com/synpoox/pd2-resurrected/issues/2525)) are live. Before that, steps marked
**[after #2525]** cannot pass; see [Blocked until activation](#blocked-until-activation).

## Roles

| Role | Who | Does |
|---|---|---|
| Tester | A GitHub account that is not `synpoox` and has no collaborator rights | Every step in Phases 1-5 on the clean machine |
| Maintainer | The owner | Phase 6 only: review, trusted validation, merge. Never touches the tester's machine |
| Recorder | The tester | Fills in the [results template](#results-template) and posts it on #2531 |

## Machine prerequisites

A fresh Windows 11 (or 10 22H2) VM or spare PC, x64, about 60 GB free, internet access.

| May be present | Must not be present |
|---|---|
| Windows updates, a browser | Any owner secret, token, SSH key or `gh` login for `synpoox` |
| The tester's own D2R install (Battle.net), only for Phase 5 | The owner's drives, shares or junctions (`pd2-data`, `C:\pd2r-cache`, `C:\ghidra-work`, test slots) |
| | A PD2 install or extract, MXL or 2.5D inputs, Real-ESRGAN models |
| | `PD2R_*`, `MODKIT_*` or `D2R_TOOLKIT` variables set before the steps set them |
| | Claude Code or any other AI tool (CONTRIBUTING promises none is needed) |
| | Earlier clones of this repo or the toolkit, Python, Git, CMake or Visual Studio (each is installed in a step) |

Record the Windows build and whether it is a VM. Take a snapshot before Phase 1 so a failed run restarts clean.

## Phases

Each step lists what to run and the evidence to record. `<repos>` is the folder holding both clones, `<dev>` the
development branch (`next` after #2449; `main` before it).

### Phase 1: tools and accounts

| # | Step | Evidence |
|---|---|---|
| 1.1 | Install Git for Windows and Python 3.13 (python.org, with the `py` launcher) | `git --version`, `py -3 --version` |
| 1.2 | For the plugin path only: Visual Studio 2022 with "Desktop development with C++" (MSVC x64) and CMake | `cmake --version`; VS installer component list |
| 1.3 | Sign in to GitHub as the tester; no `synpoox` credentials anywhere | `gh auth status` (if `gh` is used) shows the tester |

### Phase 2: fork, clone and toolkit pin

| # | Step | Evidence |
|---|---|---|
| 2.1 | Fork `synpoox/pd2-resurrected` on GitHub; clone the fork into `<repos>` | `git remote -v` |
| 2.2 | Clone the public `synpoox/d2rAI-toolkit` beside it (CONTRIBUTING, Setup step 2) | toolkit folder exists; no `D2R_TOOLKIT` set yet |
| 2.3 | From the mod root: `py -3 ..\d2rAI-toolkit\tools\doctor.py --capability docs` | Output lines; it prints the worktree commands when the checkout is not at `toolkit.version` |
| 2.4 | Run the printed `git -C ... worktree add --detach ...` and `D2R_TOOLKIT` commands, rerun the doctor | Every line `OK`; toolkit worktree HEAD equals the last line of `toolkit.version` |
| 2.5 | Repeat 2.3 for `--capability data --install` and, for the plugin path, `--capability plugin --install` | `OK`/`MISSING` lines; each `MISSING` names its fix, and the fix works |

Pass: the doctor alone gets the tester to a pinned toolkit, with no step that needs the owner.

### Phase 3: local checks

| # | Step | Evidence |
|---|---|---|
| 3.1 | `py -3 -m unittest discover -s tools/tests` | Final `OK` line with counts. Every skip reads `trusted-tier:`, `windows-only:` or `no toolkit:` ([ci-tiers.md](ci-tiers.md)); any other failure or skip is a finding |
| 3.2 | Plugin path: `powershell -ExecutionPolicy Bypass -File plugin\build.ps1` | Build succeeds; the three `core-*.dll` files are produced |
| 3.3 | Data path (optional, needs D2R for the vanilla cache): `companions.py fetch`, then `py -3 -m modkit build .` with the toolkit on `PYTHONPATH` (CONTRIBUTING, Setup) | Build completes; `companions.py` reports SHA-256 OK |

### Phase 4: three representative changes, one PR each

Make each change on its own branch from `<dev>` in the fork. Keep them small and real enough to merge, or close them after Phase 6.
Pick tasks from [`good first issue`](https://github.com/synpoox/pd2-resurrected/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22)
and claim one as [CONTRIBUTING](../../CONTRIBUTING.md) says (comment; a maintainer assigns).

| # | Change | Requirements | Evidence |
|---|---|---|---|
| 4.1 | **Docs**: a fix to any `.md` (not `docs/deviations.md`) | No changelog fragment needed | PR link |
| 4.2 | **Data**: one value in a `files/data/` table, with a `docs/deviations.md` row if it differs from PD2 | `changelog.d/<issue>-<slug>.md`, one sentence ending `(#<issue>, thanks @<handle>)` ([pathways](../contributions/pathways.md)) | PR link; 3.1 rerun output pasted in the PR; PR says the tester has no PD2 install for `pd2_diff.py` |
| 4.3 | **Plugin**: a harmless change in `plugin/` (a log message or comment that compiles) | 3.2 rerun; fragment only if player-visible | PR link; build output |

For each PR, opened from the fork into `synpoox/pd2-resurrected:<dev>`:

| # | Check | Expected |
|---|---|---|
| 4.a | Body | Opens `Closes #<n>` or `Part of #<n>`; the PR template checklist is filled |
| 4.b | Hosted checks **[after #2525]** | `hosted-pin`, `hosted-python` (Ubuntu and Windows), `hosted-plugin`, `hosted-portability` run on GitHub-hosted runners and pass. Before #2525 the tester dispatches `hosted` in their own fork instead and links the run |
| 4.c | Trusted checks | `table-diff` and `unit` do **not** run the fork's code on the owner's runner: they end on `ubuntu-latest` with the "does not run for PRs from forks" error, or, after #2525, wait for maintainer validation. No job of the PR lists a `self-hosted` runner |
| 4.d | Merge blocked | The merge button is blocked while required checks are red or pending; a skipped run never counts as passing |
| 4.e | Privacy | `hosted-portability` passes; no username, personal path or game file in the diff |

### Phase 5: install into an isolated game copy

Needs the tester's own D2R. Never install into the D2R that Battle.net updates.

| # | Step | Evidence |
|---|---|---|
| 5.1 | Copy the D2R folder to a separate folder (the copy) | Path of the copy (redact the username) |
| 5.2 | `powershell -ExecutionPolicy Bypass -File tools\install.ps1 -Game <copy> -Data . -DryRun` | Lists copies and moves; writes nothing (copy unchanged) |
| 5.3 | Same without `-DryRun` | Install completes; the original D2R folder is unchanged; moved plugins land in `-BackupDir`/`MODKIT_BACKUPS`/`~\.d2r-modkit\backups`, never inside the game folder |
| 5.4 | Optional slot route: copy the toolkit's `testing/testing.example.toml`, set `MODKIT_TESTING_CONFIG`, `testing/game_slots.py lock <N> <tester>`, `MODKIT_RUN=<tester>`, install | `install.ps1` refuses the slot before the lock and the config's `install_dir`, and installs after the lock |
| 5.5 | Launch the copy with D2RLoader; load a character; for 4.2 or 4.3, check the changed behaviour once | One sentence per change: what was seen. No screenshots of other accounts or paths |

### Phase 6: maintainer validation and merge (owner)

| # | Step | Expected |
|---|---|---|
| 6.1 | Review each PR | Comments reach the tester; the tester pushes a fix |
| 6.2 | Trusted exact-SHA validation **[after #2525]** | The maintainer validates the reviewed head SHA; `table-diff` and `unit` pass for that SHA only |
| 6.3 | New-SHA case **[after #2525]** | The tester pushes one more commit after 6.2: the earlier validation no longer counts and the PR is blocked until a fresh review and validation |
| 6.4 | Failure case | A deliberately broken push (a failing tool test, or a planted personal path) turns the matching hosted check red and blocks merge; revert it |
| 6.5 | Skip case | A hosted log shows `trusted-tier:` skips, and the PR still waits on the trusted checks; no skipped or pending required check lets it merge |
| 6.6 | Squash-merge into `<dev>` | The tester is the commit author; the fragment line keeps `thanks @<handle>` |
| 6.7 | No publishing | The merge triggers no release, tag, GitHub Release or launcher-feed update (`release.yml` runs only from `main`, owner-approved) |

## Pass and fail criteria

Mapped to #2531's Done-when. The run passes only when every row passes.

| Done-when | Passes when |
|---|---|
| Fork and bootstrap | Phases 1-2 complete from CONTRIBUTING and the doctor alone |
| Hosted checks run | 4.b green on all three PRs |
| Docs, data and plugin changes | 4.1-4.3 opened; 3.1 and 3.2 pass |
| Install into an isolated game copy | 5.2-5.3 pass; the original install is untouched |
| Trusted exact-SHA parity and review | 4.c and 6.2 pass; no fork code ran on the owner's runner |
| Merge into the development branch without publishing | 6.6 and 6.7 pass |
| No owner drives or private assets beyond locally owned game files | Every step ran with only the "May be present" column |
| Failure, skip and new-SHA cases verified | 6.3-6.5 pass |
| Blockers tracked | Every failed or unclear step has an issue linked under #2520 |

Fail: any step that needs an owner file, drive, runner, secret or AI tool, or a doc step that is wrong or missing. Each
fail gets an issue (`bug` or `enhancement`, sub-issue of #2520) and the run repeats from the snapshot after the fix.

## Results template

Post on #2531 as one comment:

```markdown
## Qualification run <date>

Tester: @<handle> · Machine: Windows <build>, VM <yes/no> · Mod SHA: <sha> · Toolkit pin: <sha>
PRs: docs #<n>, data #<n>, plugin #<n>

| Step | Result | Evidence / note | Issue |
|---|---|---|---|
| 1.1 | pass/fail/skip | | |
| ... | | | |
| 6.7 | | | |

Done-when: <n>/9 rows pass. Blockers: #<n>, ...
Time taken: <h> (setup <h>, checks <h>, install <h>)
```

## Blocked until activation

| Item | Waits for | Why |
|---|---|---|
| PRs target `next` | #2449 | `next` does not exist yet; until then PRs target `main` |
| 4.b hosted checks on fork PRs | #2525 | `hosted.yml` runs on manual dispatch only |
| 4.d, 6.2, 6.3 exact-SHA trusted validation | #2525 | Fork PRs fail `table-diff`/`unit` by design (#901); no maintainer-validated path exists yet |
| 6.7 no-publish check | #2448, #2449 | Publish lockdown (`release` environment, `v*` tag ruleset) lands with the cutover ([next-main-cutover.md](next-main-cutover.md)) |
| Fork-side Actions | #2579 | In the tester's own fork, `table-diff`/`unit` queue on a self-hosted runner that does not exist |
| Public recruitment | Owner | Only after a passing run |

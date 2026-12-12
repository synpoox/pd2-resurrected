# CI tiers

`.github/workflows/hosted.yml` runs two checks on standard pull-request events, pushes to `next` or `main`, and manual
dispatch. Both jobs use GitHub-hosted runners, a read-only token, the committed checkout and the public
`synpoox/d2rAI-toolkit` checkout at `toolkit.version`. GitHub's fork workflow approval policy applies to external
contributors. Independent review still applies, including review of changes to workflows, tests and reference fixtures.

| Check | Runner | Coverage |
|---|---|---|
| `hosted-table-diff` | Ubuntu | Portability scan, fixture verification, 93-table PD2 alpha parity and an offline build with stock D2R validation |
| `hosted-unit` | Windows | Python discovery, Ruff, pinned PluginSDK and native builds of all four plugins with CTest |

| Event or change | `hosted-table-diff` | `hosted-unit` |
|---|---|---|
| Code, data, plugin, tools or deviations | Verify fixtures and run both validators | Full unit job |
| Verified docs-only PR | Scan portability, verify fixtures and report explicit success | Full unit job |
| Missing or invalid prerequisites | Fail on setup, fixture verification or validator error | Fail on setup, test or native error |
| External fork PR | Same PR merge-commit checks after GitHub workflow approval | Same unit job |
| Push, dispatch, empty or ambiguous PR diff | Run both validators | Full unit job |

A docs-only diff contains only Markdown, files under `docs/` or files under `changelog.d/`. Both
`docs/deviations.md` and the entire `docs/deviations/` directory are gate inputs. The shortcut verifies both parents
of the checked-out merge commit and examines both sides of any rename. The two jobs are unconditional and independent,
so a failed prerequisite cannot produce a skipped required job. The plugin build treats an empty CTest suite as an error.

## Cutover in #3248

The current required checks on both `next` (ruleset 27018002) and `main` (ruleset 28514209) are `table-diff` from
`gate.yml` and `unit` from `tests.yml`. `main` still has the previous hosted workflow. The existing
[fork validation procedure](fork-validation.md) applies while those checks are required. The new checks use distinct
names during the overlap. After cutover, require exactly **`hosted-table-diff`** and **`hosted-unit`**
from GitHub Actions (integration ID 15368). Keep `gate.yml`, `tests.yml` and `gate-control.yml` active during this stage.

Same-repository PR validation and a push to `next` have passed both hosted checks. #3248 prepares the
`release-auto.yml` update. The live external fork trial, the owner-coordinated ruleset changes and promotion to `main`,
and retirement of the legacy workflows are pending.

1. On `next`, confirm the hosted check names and Actions integration on same-repository and actual external fork PRs.
   Use a valid fork PR and exercise failing parity, stock validation, missing prerequisites and docs-only paths. Check
   that the successful jobs checked out the PR's current merge commit and that GitHub approval lets the fork jobs run.
   See the [external fork trial](fork-validation.md#external-fork-trial-for-3248) for the account requirement and procedure.
2. Confirm both hosted checks also succeed on a push to `next` at the exact commit used as a promotion PR head. This
   supplies the check runs on the second parent that `release-auto.yml` queries after a promotion merge.
3. With the owner, replace the legacy check contexts together in ruleset 27018002 (the default branch). Merge an
   independently reviewed external fork PR directly and record the result. Preserve the approval and runner guard
   policies throughout the transition.
4. Coordinate the `main` cutover with the owner. Update `release-auto.yml` and its tests to require the two hosted
   contexts on the second parent and retain the GitHub Actions app and success checks. Promote the hosted workflow and
   updated release consumer to `main` while the legacy producers are still available. Verify release detection on
   the promoted workflow and change ruleset 28514209 to the same two hosted contexts. Keep the main-only deployment
   policy and owner review on the release environment.
5. Once neither ruleset nor release detection requires the legacy contexts, retire `gate.yml`, `tests.yml`
   and `gate-control.yml` and update the maintainer and contributor procedures. Keep the self-hosted runner service
   available for release build and publish. If the cutover fails before retirement, restore the two legacy contexts
   and verify the active release consumer's check names before retrying.

## Local and privileged checks

- The current `gate.yml` and `tests.yml` route only trusted runs to the owner's runner, guarded independently by the
  runner's job-started hook. Ordinary fork PR events cannot start the release workflows. Release preparation is manual,
  automatic release detection starts on pushes to `main`, and publish requires the protected release environment.
- The hosted Python suite uses committed fixtures and inputs. Only the individual optional PD2-extract and local 2.5D
  cases listed by the hosted test runner may skip for their local-input reasons. Unexpected skips and a suite that runs
  no tests fail `hosted-unit`. Actual game checks remain a separate maintainer step.
- Locally, run targeted modules from `tools/tests`. The full discovery command is `py -3 -m unittest discover -s tools/tests`.
  See the [tool index](../../tools/README.md) for the offline reference and validator commands.

## Self-hosted runner consumers

| Workflow | Self-hosted jobs | Entry point |
|---|---|---|
| `gate.yml` | `table-diff` on `self-hosted, windows, pd2r` during overlap | Same-repository PRs, path-filtered pushes to `main` or `next`, and manual dispatch in the upstream repository, including reviewed fork commits on `trusted/pr-<n>`. The push filter excludes docs-only changes except deviation inputs. |
| `tests.yml` | `unit` on `self-hosted, windows, pd2r` during overlap | Same-repository PRs, pushes to `main` or `next`, and manual dispatch in the upstream repository, including reviewed fork commits on `trusted/pr-<n>`. |
| `release.yml` | `build` and `publish` on `self-hosted, windows, pd2r` | Manual `main` dispatch or reusable call from `release-auto.yml`. `build` validates and packages using installed game data and the pinned toolkit. `publish` uses the protected `release` environment and is skipped in a dry run. |
| `release-auto.yml` | Calls the same `build` and `publish` jobs in `release.yml` | Push to `main` with automatic publication enabled. The detection job is GitHub-hosted. |

`gate-control.yml` and `release-pr.yml` run on GitHub-hosted runners. The self-hosted runner service continues to serve
the legacy checks during overlap and the release jobs after cutover. The owner must approve any future service
retirement after all consumers have moved. Keep fork workflow approval, the runner's
job-started guard and the `main`-only release environment with owner review.

## Migration verification

The [#3243 audit](https://github.com/synpoox/pd2-resurrected/issues/3243#issuecomment-7637908673) measured
`d039fcff` on Windows with Python 3.13.6 and toolkit `1d5a6a6`. The after column uses that toolkit pin and the
hosted [#3253 run](https://github.com/synpoox/pd2-resurrected/actions/runs/48910064215). Counts are collected / executed /
passed / failed / skipped. Suite times are runner times. Job times exclude the queue and include setup and cleanup.

| Measurement | #3243 baseline | Hosted migration |
|---|---|---|
| Windows PR Python | Trusted 776 / 760 / 760 / 0 / 16 in 68.471 s. Hosted 776 / 748 / 748 / 0 / 28 in 80.239 s. | 796 / 780 / 780 / 0 / 16 in 126.966 s. The strict skip guard adds two cases in #3248. |
| Ubuntu PR Python | 776 / 711 / 711 / 0 / 65 in 34.649 s. The extra 37 skips required Windows. | Windows is the single full discovery target. Ubuntu still runs portability, fixture verification and the two data validators. |
| Native CTest | 49 / 49 / 49 / 0 / 0. Trusted PR 10.85 s, hosted PR 9.42 s. | 49 / 49 / 49 / 0 / 0 in 9.30 s on Hosted Windows. Local pinned build plus tests took 185.31 s, including 11.71 s in CTest, versus 154.79 s including 11.82 s in the audit's matching-toolkit run. |
| Parity job | Trusted PR example 47 s workflow elapsed. Median 47 s across 27 successful PR runs. | `hosted-table-diff` 130 s, including 87 s for portability and 10 s for parity plus stock validation. Both checkouts and fixture verification also ran. |
| Unit job and workflow critical path | Trusted PR example 241 s workflow elapsed, median 259 s across 21 runs. The separate old hosted workflow took 364 s on the audit PR. | `hosted-unit` 449 s. Both hosted jobs completed within 453 s of workflow creation. This sample is slower than the audit PR. After retirement, one Python discovery and one native build replace the duplicated PR jobs. |
| Runtime registry | 97 registrations and 2,228 lines, zero game runs in the audit. | 15 registrations and 260 lines including the 45-line shared helper, verified by discovery. Game execution stays separate. |
| Reference and dependencies | Parity needed a stamped PD2 archive extract. Trusted unit and modkit needed D2R stock inputs and local caches. | Four committed compressed fixtures totaling 4,396,970 bytes plus a 2,774-byte manifest. GitHub runners fetch the public toolkit and PluginSDK pins and the pinned Python packages. The hosted PR jobs run without installed games, a private checkout, secrets or a persistent runner. Both live rulesets still require the legacy jobs. |

The 16 hosted skips comprise five optional PD2-extract cases, six MXL lighting cases, three 2.5D stage cases, one S14
DS1 case and one Real-ESRGAN determinism case. Eleven of those also skip on the standard owner-machine run. The
previous 12 additional hosted skips now run against committed projections, including the HD chain and generator
comparisons, panel outputs, map tiles and art provenance. The [fixture coverage and refresh procedure](../process/upstream-reference-fixtures.md)
lists each case and explains how maintainers regenerate and reproduce the metadata from pinned local sources. Regular
PRs verify both checksums and inventories and compare the mod directly. Alpha still covers 93 tables with 0 open and
15,266 listed cells. The stock validation result remains 79 mod tables, 0 errors, 324 plugin findings and 204 warnings.

[The static consolidation](https://github.com/synpoox/pd2-resurrected/pull/3252) preserves missile key and trail checks,
teleport and rune contracts, map icons, stage and installer cases, and isolates the fake MXL import. Its expanded run
passed the previously failing LOD merge and sidecar assertions. [The runtime audit](https://github.com/synpoox/pd2-resurrected/pull/3249)
maps each retired registration to retained static or live evidence, or identifies the remaining observation gap. Eight
data contracts run in Python discovery. The remaining live checks use current probes and counters. For example, the
client missile count is observable while the server count remains outside that check. Native registration and plugin
reproducibility coverage remain in CTest.

For #3253, both jobs checked out merge commit `a7e8ef2` with PR head
`109e666b62e87ac16ef286804d119c64e5d2da62` and base `71b2de11061f1fe6ee52fdf7774fa3ed1c858dda`.
GitHub Actions app 15368 reported [hosted-table-diff](https://github.com/synpoox/pd2-resurrected/actions/runs/48910064215/job/150422838695)
and [hosted-unit](https://github.com/synpoox/pd2-resurrected/actions/runs/48910064215/job/150422839076) as successful.
Both hosted checks passed on the [push to `next` at `b6c511c7`](https://github.com/synpoox/pd2-resurrected/actions/runs/48911236143).
Verify both checks on the exact future promotion head before promoting it.

Negative checks exercise the real offline validators with a changed Fire Bolt mana cell, an unresolved base monster
string, missing stock tables or banks, and missing, corrupt or stale-checksum fixtures. The hosted workflow tests also
exercise either validator exiting nonzero and ambiguous changes taking the full path. The unit result tests reject
unexpected skips and empty or entirely skipped discovery. CTest is configured to fail when no tests are registered.

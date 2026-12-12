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

The current required checks are `table-diff` from `gate.yml` and `unit` from `tests.yml`. The existing
[fork validation procedure](fork-validation.md) applies while those checks are required. The new checks use distinct
names during the overlap. After cutover, require exactly **`hosted-table-diff`** and **`hosted-unit`**
from GitHub Actions (integration ID 15368).

1. On `next`, confirm the hosted check names and Actions integration on same-repository and actual external fork PRs.
   Use a valid fork PR and exercise failing parity, stock validation, missing prerequisites and docs-only paths. Check
   that the successful jobs belong to the PR's current merge commit and that GitHub approval lets the fork jobs run.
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
- The hosted Python suite uses committed fixtures and inputs. Local-only 2.5D source and build cases skip with explicit
  reasons. PD2-extract cases also skip when there is no extract. Actual game checks remain a separate maintainer step.
- Locally, run targeted modules from `tools/tests`. The full discovery command is `py -3 -m unittest discover -s tools/tests`.
  See the [tool index](../../tools/README.md) for the offline reference and validator commands.

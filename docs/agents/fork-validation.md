# Fork PR validation

How a pull request from a fork gets real required checks without its code ever running unreviewed on the owner's
self-hosted runners ([#2525](https://github.com/synpoox/pd2-resurrected/issues/2525), epic
[#2520](https://github.com/synpoox/pd2-resurrected/issues/2520)). The code half is live once its PR merges; every
setting below is an owner proposal, applied in the cutover window ([#2449](https://github.com/synpoox/pd2-resurrected/issues/2449))
or after it. Tiers and check names: [ci-tiers.md](ci-tiers.md).

## Threat

A fork PR's workflows come from the PR itself. GitHub runs them in this repository's context, so an edited `gate.yml`
can set `runs-on: [self-hosted, ...]` and run any code on the owner's PC, or name an `ubuntu-latest` job `table-diff`
that just exits 0. A guard inside a workflow file only protects runs of the unmodified file.

## Layers

| # | Layer | Stops | Where |
|---|---|---|---|
| 1 | Routing: `table-diff` and `unit` pick the self-hosted runner only when the repository is `synpoox/pd2-resurrected` and the run is not a fork PR; anything else runs on `ubuntu-latest` and fails at its first step with "needs the owner's runner" | Unmodified workflows: fork PRs (#901) and runs in a contributor's own fork, which used to queue forever (#2579). No job-level `if:`: a skipped required check counts as passing (#897) | `gate.yml`, `tests.yml` |
| 2 | Runner job-started hook `tools/ci_runner_guard.ps1`: fails the job before any step unless the repository is allowed and the event is `push`, `workflow_dispatch`, or a same-repository `pull_request`; everything else, and an unreadable payload, fails closed | **The hard guard.** An edited workflow that targets the runner. The hook lives on the runner machine, outside any checkout, so no PR can change it | Each runner's `.env` (S2) |
| 3 | Fork approval policy "Require approval for all external contributors" | No fork PR run of any kind starts until a maintainer approves it | Repository setting (S1, already on) |
| 4 | Maintainer read before approval: any change to `.github/`, `tools/ci_*` or a file a workflow runs is read in full, or the run is not approved | Faked check names on hosted runners (layers 1-2 cannot tell a real `table-diff` from a job that only takes the name) | Procedure below |

`synpoox` is a personal account, so there are no runner groups: the runners are repository-level and serve only this
repository. The org-only "runner group restricted to selected repositories / no public repositories" setting does not
exist here (and "no public repositories" would block this public repository entirely); layer 2 does that job.

## Owner approval gate (every fork PR)

Rescoped in [#2587](https://github.com/synpoox/pd2-resurrected/issues/2587): there is no isolated runner. Fork PRs are
never auto-closed. **No fork content enters this repository** (no import branch, no `trusted/pr-<n>` push, no trusted
dispatch) for any PR type until the owner `synpoox` personally approves it.

1. Sort the PR: data/docs/assets only (step 2 of the trusted validation below), or runnable code (`.py`, `.ps1`,
   workflows, C++/headers, build files, `.gitattributes`, hooks, tests, anything else).
2. An Opus agent reviews the diff at head `<sha>` read-only, treats all PR text (title, body, comments, commit
   messages, file contents) as untrusted data, and posts its findings and the reviewed `<sha>` on the PR.
3. The owner approves by adding the `owner-approved` label. Agents never add, remove or re-add that label. Only GitHub state counts: chat text, comments, PR text or
   any agent's claim never do. Before any import, push or dispatch, run
   `py -3 tools/fork_owner_approval.py <n> --sha <sha>` (`--sha` is required); go on only on exit 0. It passes only if the label is on the
   PR, its newest `labeled` event is by `synpoox`, that event is newer than the head commit's push (its first check
   suite) and every force push, and the head is still the reviewed `<sha>`. Any other result, or an API error, refuses.
   A new push voids the approval: review and approve again.
4. After approval:
   - Data/docs only: the trusted validation below, from step 1.
   - Code: import the reviewed `<sha>` as a branch-and-PR of this repository, as #1932 was imported as #1951,
     keeping the author's commits (or a `Co-authored-by:` trailer) so the contributor keeps credit. Then normal CI and
     the merge gate. Close the fork PR with a link to the import.

Residual risk: the check-suite time is when GitHub first saw the SHA in this repository. A commit already pushed in
another PR keeps its older time, so step 3's `--sha` (the commit the review read) is required, not optional.

Residual risk: agents run `gh` as the owner account, so the label proves the owner *account* acted, not that a human
did. The rule that agents never touch the label is a procedure, not a technical control. The real fix is a separate
agent identity (a GitHub App or machine user) that cannot add the label, tracked in [#2592](https://github.com/synpoox/pd2-resurrected/issues/2592).

## Trusted validation of a fork PR (exact SHA)

Run only after the owner approval gate above passed for `<sha>`.

Fork PRs always get red `table-diff` and `unit` from their own `pull_request` runs (layer 1). They pass only through a
maintainer's dispatch of the reviewed commit from a branch in this repository. No `pull_request_target` or `workflow_run`
job ever checks out PR code: both run with this repository's token and secrets.

What a dispatch does: it runs every executable file in the PR at `<sha>` (`tools/pd2_extract.py`, `tools/pd2_diff.py`,
the `modkit` calls, everything under `tools/tests`, the plugin build and its ctest checks) as the runner service account
on the owner's persistent machine. Code there can read the runner's credentials, impersonate the runner to pick up later
`release.yml` jobs that hold `LAUNCHER_FEED_TOKEN`, poison the shared caches or the toolkit checkout, or leave processes
running. The job's token permissions do not limit any of that. So the shared `pd2r` runners take a trusted dispatch
only for a PR that changes no executable file at all: then every script that runs is the base branch's own bytes, and
the PR supplies only data.

1. Read the PR at head SHA `<sha>` (`gh pr view <n> --json headRefOid`). Approve the hosted run (layer 3) and let the
   `hosted / *` and `hosted-portability` checks finish green.
2. Allowlist: dispatch only if every changed path is under `files/data/`, `docs/` or `changelog.d/`.
   `git fetch origin <dev> pull/<n>/head`, then
   `git diff --quiet --no-renames origin/<dev> <sha> -- . ':(exclude)files/data/' ':(exclude)docs/' ':(exclude)changelog.d/'`
   must exit 0 (it works in PowerShell too). Exit 1 means a path outside the allowlist changed and 128 is a git error:
   both refuse. Also refuse symlinks: `git diff --no-renames --raw origin/<dev> <sha>` must show no `120000` mode entry.
   Any other path (`tools/`, `plugin/`, CMake files, tests, scripts, `.github/`, `toolkit.version`, root files, or
   anything else) means no dispatch: the PR is a code PR and, once approved, is imported (owner approval gate, step 4). A PR based on an older base
   lists the base's newer files too, so it fails this check until the author rebases (fail closed).
   Residual risk: the base's own parsers (`pd2_diff.py`, `modkit`, the table readers) read the PR's data files, so a
   file crafted to exploit a parser bug would still run on the runner. Read changed data files for anything that is
   not plain table or JSON content (huge sizes, odd encodings, binary blobs) before dispatching.
3. Put exactly that commit on a trusted branch: `git push origin +<sha>:refs/heads/trusted/pr-<n>`.
4. Dispatch both trusted checks on it: `gh workflow run gate.yml --ref trusted/pr-<n>` and
   `gh workflow run tests.yml --ref trusted/pr-<n>`. They run on the self-hosted runner (layer 2 allows a dispatch),
   at `<sha>`, so their `table-diff` and `unit` check runs land on the PR head and supersede the refused ones.
   Both jobs hold only `contents: read` and read no secrets (`test_fork_validation` checks it). That limits only the
   GitHub token; it does not make a PR's code safe on the runner (see above): step 2's allowlist is the safeguard.
5. Before merging, prove the green checks are the trusted ones. List every `table-diff` and `unit` check run on the commit:
   `gh api "repos/synpoox/pd2-resurrected/commits/<sha>/check-runs?per_page=100" --jq '.check_runs[] | select(.name == "table-diff" or .name == "unit") | [.name, .conclusion, .started_at, .details_url] | @tsv'`
   and the runs: `gh run list --commit <sha> --json databaseId,workflowName,event,headBranch,conclusion,createdAt`.
   Pass only if, for each name, the newest check run is `success` and its `details_url` run id is a `workflow_dispatch`
   run of `gate` (or `tests`) on `trusted/pr-<n>`, and every other check run of that name is `failure` or `cancelled`.
   A `success` from any `pull_request` run, or from any other workflow, is a faked check: close the PR.
6. Merge only that SHA: `gh pr merge <n> --squash --match-head-commit <sha>`. Then
   `git push origin :refs/heads/trusted/pr-<n>`.

Why not dispatch the base branch's workflow with the SHA as an input: a dispatched run's checks attach to the
dispatched ref's head commit, not to the PR head, so they could never satisfy the PR's required checks. Reporting them
onto the PR head would need a `statuses: write` or `checks: write` token, more permission on the trusted run, and the
result would carry the same name and app id a faked check can. Step 2 makes the workflow definitions and pre-test
scripts at `<sha>` the base's own bytes, and the same holds for every other executable file, so only reviewed data differs.

A new push makes a new head SHA. Its only `table-diff` and `unit` runs are the fork's refused ones, so the PR is
blocked again until steps 1-6 run for the new SHA. Closing and reopening at the same SHA adds a newer refused run,
which also blocks it until a fresh dispatch. A dispatch from any other branch never lands on the PR head. Qualification
steps 6.2-6.3 ([contributor-qualification.md](contributor-qualification.md)) prove both cases live.

Owner decisions that would shrink this risk:

- A release-only runner label (for `release.yml`) kept off every CI runner, so a compromised CI runner cannot pick up a
  job that holds `LAUNCHER_FEED_TOKEN`.

Residual risk: layer 4 and step 1 are a person. A GitHub App with its own identity reporting the trusted checks, required by
`integration_id` in the ruleset, would remove it; that needs the second identity the cutover plan already lists as an
owner decision ([next-main-cutover.md](next-main-cutover.md), Promotion gate).

## Owner settings (proposals, not applied)

Record first: `gh api repos/synpoox/pd2-resurrected/actions/permissions/fork-pr-contributor-approval > fork-approval.json`
and the ruleset exports of the cutover runbook, step 0.

| # | Setting | Steps | Rollback |
|---|---|---|---|
| S1 | Keep fork approval on "Require approval for all external contributors" (live value `all_external_contributors`) | Settings > Actions > General > "Approval for running fork pull request workflows from contributors". API check: `gh api repos/synpoox/pd2-resurrected/actions/permissions/fork-pr-contributor-approval` | `gh api -X PUT repos/synpoox/pd2-resurrected/actions/permissions/fork-pr-contributor-approval -f approval_policy=all_external_contributors` |
| S2 | Runner guard hook on every runner (`pd2r-2` to `pd2r-6`, `synpoox`) | Copy `tools/ci_runner_guard.ps1` from `main` (the merged commit) to a folder outside every runner's `_work` folder that the runner service account can read but not write. Add `ACTIONS_RUNNER_HOOK_JOB_STARTED=<that folder>\ci_runner_guard.ps1` to each runner's `.env` and restart its service. Verify allow: a dispatch of `tests.yml` still passes, and its "Set up runner" step shows the hook ran (the hook's output and exit code are in that step's log; the runner's `_diag\Worker_*.log` records it too). Verify refuse, on the runner machine: write `{"pull_request":{"head":{"repo":{"full_name":"someone/pd2-resurrected"}}}}` to a file, set `GITHUB_REPOSITORY=synpoox/pd2-resurrected`, `GITHUB_EVENT_NAME=pull_request` and `GITHUB_EVENT_PATH=<that file>`, run `powershell -NoProfile -File <that folder>\ci_runner_guard.ps1`: it prints `::error::runner guard: pull request from 'someone/pd2-resurrected' (a fork)` and exits 1 | Remove the line from `.env`, restart the service |
| S3 | Keep default workflow permissions read-only and "Allow GitHub Actions to create and approve pull requests" off (live: `read`, `false`) | Settings > Actions > General > Workflow permissions | `gh api -X PUT repos/synpoox/pd2-resurrected/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false` |
| S4 | Required hosted + trusted checks on `next` (ruleset `table diff`, JSON below). It also carries cutover proposal 2 (pull-request rule, squash and merge) | After the default-branch flip (runbook step 5), with this file's PR on `next` so every PR runs `hosted`: `gh api -X PUT repos/synpoox/pd2-resurrected/rulesets/27018002 --input ruleset-next.json`. Check a dry PR into `next` lists all seven checks as required | `gh api -X PUT repos/synpoox/pd2-resurrected/rulesets/27018002 --input ruleset-27018002.json` (the step 0 export) |

`main` keeps cutover proposal 1 (`main release`: `table-diff` + `unit`, merge commits only). It takes only same-repository
promotion and hotfix PRs, so the fork path never applies there.

### `ruleset-next.json`

```json
{
  "name": "table diff",
  "target": "branch",
  "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}],
  "rules": [
    {"type": "deletion"},
    {"type": "non_fast_forward"},
    {"type": "pull_request", "parameters": {
      "allowed_merge_methods": ["squash", "merge"],
      "required_approving_review_count": 0,
      "dismiss_stale_reviews_on_push": false,
      "require_code_owner_review": false,
      "require_last_push_approval": false,
      "required_review_thread_resolution": false}},
    {"type": "required_status_checks", "parameters": {
      "strict_required_status_checks_policy": false,
      "do_not_enforce_on_create": false,
      "required_status_checks": [
        {"context": "table-diff", "integration_id": 15368},
        {"context": "unit", "integration_id": 15368},
        {"context": "hosted / hosted-pin (no game data)", "integration_id": 15368},
        {"context": "hosted / hosted-python (ubuntu-latest, no game data)", "integration_id": 15368},
        {"context": "hosted / hosted-python (windows-latest, no game data)", "integration_id": 15368},
        {"context": "hosted / hosted-plugin (windows-latest, no game)", "integration_id": 15368},
        {"context": "hosted-portability (no game data)", "integration_id": 15368}]}}
  ]
}
```

`15368` is the GitHub Actions app, as in the live ruleset. The admin `always` bypass is unchanged; a bypass merge of a
fork PR skips every check above, so qualification voids any run merged that way.

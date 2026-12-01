# Job-started hook for the owner's self-hosted runners (#2525, docs/agents/fork-validation.md). A fork PR's workflow comes
# from the PR, so it can rewrite runs-on to reach this runner; this hook lives on the runner machine, outside any checkout,
# and fails the job before a single step of it runs unless the run is trusted:
#   - the repository is in $Repos, and
#   - the event is push or workflow_dispatch (only users with write access can start them), or a pull_request whose head
#     branch is in the same repository. Every other event (pull_request_target, workflow_run, issue_comment, ...) and any
#     missing or unreadable event payload fails closed.
# Install: copy this file from main to a folder outside every runner work dir, then set
# ACTIONS_RUNNER_HOOK_JOB_STARTED=<that path> in each runner's .env and restart the runner (owner only).
param([string[]]$Repos = @('synpoox/pd2-resurrected'))
$ErrorActionPreference = 'Stop'

function Deny-Run([string]$why) {
    Write-Output "::error::runner guard: $why. This runner only builds trusted runs of $($Repos -join ', ') (docs/agents/fork-validation.md)."
    exit 1
}

$repo = $env:GITHUB_REPOSITORY
$eventName = $env:GITHUB_EVENT_NAME
if ($Repos -notcontains $repo) { Deny-Run "repository '$repo' is not allowed" }
if ($eventName -in 'push', 'workflow_dispatch') { exit 0 }
if ($eventName -ne 'pull_request') { Deny-Run "event '$eventName' is not allowed" }
try { $payload = Get-Content -Raw -Encoding UTF8 -LiteralPath $env:GITHUB_EVENT_PATH | ConvertFrom-Json } catch { Deny-Run 'no readable event payload' }
$head = $payload.pull_request.head.repo.full_name
if ($head -ne $repo) { Deny-Run "pull request from '$head' (a fork)" }
exit 0

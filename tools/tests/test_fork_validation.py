"""#2525/#2579: untrusted code never reaches the owner's runner, and table-diff/unit fail closed for it."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
GUARD = ROOT / "tools/ci_runner_guard.ps1"
UPSTREAM = "synpoox/pd2-resurrected"
TRUST = (f"github.repository == '{UPSTREAM}' && (github.event_name != 'pull_request' || "
         "github.event.pull_request.head.repo.full_name == github.repository)")
SELF_HOSTED = """fromJSON('["self-hosted","windows","pd2r"]')"""


def code(name):
    return re.sub(r"(^|\s)#.*", "", (WORKFLOWS / name).read_text("utf-8"))  # comments may name what code must not use


class PrivilegedJobs(unittest.TestCase):
    def check(self, name, job):
        text = code(name)
        self.assertIn("\n  workflow_dispatch:", text)  # the maintainer's trusted run of a reviewed SHA
        # the trusted run holds a read-only token and no secrets
        self.assertIn("contents: read", text)
        for banned in (": write", "secrets.", "pull_request_target"):
            self.assertNotIn(banned, text)
        body = text.split(f"\n  {job}:\n", 1)[1]
        # an allowlist: only this repository and not a fork PR reaches the runner; anything else lands on ubuntu (#2579)
        self.assertIn(f"runs-on: ${{{{ ({TRUST}) && {SELF_HOSTED} || fromJSON('[\"ubuntu-latest\"]') }}}}", body)
        self.assertIn(f"TRUSTED: ${{{{ {TRUST} }}}}", body)
        # no job-level if: a skipped required check counts as passing (#897, #901)
        self.assertNotRegex(body.split("steps:", 1)[0], r"(?m)^    if:")
        first = body.split("\n      - ", 2)[1]
        self.assertIn("if: ${{ env.TRUSTED != 'true' }}", first)
        self.assertIn("exit 1", first)
        self.assertIn("needs the owner's runner", first)

    def test_gate(self):
        self.check("gate.yml", "table-diff")

    def test_tests(self):
        self.check("tests.yml", "unit")

    def test_dispatches_get_their_own_gate_group(self):
        # a dispatch on trusted/pr-<n> must not cancel or wait on another branch's gate run
        self.assertIn("group: gate-${{ github.event_name == 'pull_request' && github.event.pull_request.number "
                      "|| github.ref_name }}", code("gate.yml"))

    def test_self_hosted_only_behind_the_trust_check(self):
        for path in WORKFLOWS.glob("*.yml"):
            text = code(path.name)
            self.assertNotIn("pull_request_target", text, path.name)  # never PR code with the base's secrets
            for line in re.findall(r"runs-on: *(.*)", text):
                if "self-hosted" in line and path.name in ("gate.yml", "tests.yml"):
                    self.assertIn(TRUST, line, path.name)
                elif "self-hosted" in line:
                    # release jobs: dispatch only, so a PR can never start them
                    self.assertNotRegex(text, r"(?m)^  (pull_request|push|workflow_run):", path.name)


@unittest.skipUnless(shutil.which("powershell") or shutil.which("pwsh"), "windows-only: needs PowerShell")
class RunnerGuard(unittest.TestCase):
    def run_guard(self, repo, event, head=None):
        with tempfile.TemporaryDirectory() as tmp:
            payload = Path(tmp, "event.json")
            if head is not None:
                payload.write_text(json.dumps({"pull_request": {"head": {"repo": {"full_name": head}}}}), "utf-8")
            env = dict(os.environ, GITHUB_REPOSITORY=repo, GITHUB_EVENT_NAME=event, GITHUB_EVENT_PATH=str(payload))
            shell = shutil.which("powershell") or shutil.which("pwsh")
            r = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(GUARD)],
                               env=env, capture_output=True, text=True, timeout=60)
            return r.returncode, r.stdout

    def test_allows_trusted_runs(self):
        for event in ("push", "workflow_dispatch"):
            self.assertEqual(self.run_guard(UPSTREAM, event)[0], 0, event)
        self.assertEqual(self.run_guard(UPSTREAM, "pull_request", UPSTREAM)[0], 0)

    def test_refuses_everything_else(self):
        for case in ((UPSTREAM, "pull_request", "someone/pd2-resurrected"),
                     (UPSTREAM, "pull_request", None),  # no payload: fail closed
                     (UPSTREAM, "pull_request_target", UPSTREAM),
                     (UPSTREAM, "workflow_run"),
                     ("someone/pd2-resurrected", "push")):
            code_, out = self.run_guard(*case)
            self.assertEqual(code_, 1, case)
            self.assertIn("::error::runner guard:", out)


if __name__ == "__main__":
    unittest.main()

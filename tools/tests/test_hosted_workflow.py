"""#2524/#2525: the hosted tier runs on pull requests (fork PRs too) and by dispatch, read-only and off the owner's runner."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILE = ROOT / ".github/workflows/hosted.yml"
sys.path.insert(0, str(ROOT / "tools"))
import pd2_table  # noqa: E402


class HostedWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = re.sub(r"(^|\s)#.*", "", FILE.read_text("utf-8"))  # comments may name what the code must not use

    def test_pull_request_and_dispatch_only(self):
        # pull_request, not pull_request_target: a fork PR's code runs with a read-only token and no secrets
        self.assertIn("\non:\n  pull_request:\n  workflow_dispatch:\n\n", self.text)

    def test_least_privilege_and_hosted_only(self):
        self.assertIn("\npermissions:\n  contents: read\n", self.text)
        for banned in ("self-hosted", "pull_request_target", "workflow_run", "secrets", ": write"):
            self.assertNotIn(banned, self.text)
        for runner in re.findall(r"runs-on: *(.*)", self.text):
            self.assertIn(runner.strip(), ("ubuntu-latest", "windows-latest"))   # GitHub-hosted labels only

    def test_portability_scan_runs_at_the_pin(self):
        # #2529: the scan hosted-mod.yml lacks, from the toolkit at toolkit.version, keeping no credentials
        job = self.text.split("\n  hosted-portability:\n", 1)[1]
        self.assertIn("check_public.py --root . --portability", job)
        self.assertIn("< toolkit.version", job)
        self.assertNotIn("persist-credentials: true", job)
        for action in re.findall(r"uses: (\S+)", job):
            self.assertRegex(action, r"@[0-9a-f]{40}$")

    def test_calls_the_toolkit_tier_at_a_full_sha(self):
        self.assertRegex(self.text, r"uses: synpoox/d2rAI-toolkit/\.github/workflows/hosted-mod\.yml@[0-9a-f]{40}\n")

    def test_no_job_takes_a_parity_check_name(self):
        # a hosted check named table-diff or unit could satisfy the trusted tier's required checks (#897)
        self.assertNotRegex(self.text, r"(?m)^  (table-diff|unit):|name: (table-diff|unit)\b")

    def test_toolkit_pin_is_an_ancestor_of_the_uses_sha(self):
        # the two pins are bumped together: the reusable workflow must be at least as new as the toolkit the jobs check out
        try:
            kit = pd2_table.toolkit(ROOT)
        except ValueError as e:
            self.skipTest(f"no toolkit: {e}")
        uses = re.search(r"hosted-mod\.yml@([0-9a-f]{40})", self.text)[1]
        pin = next(s for s in (line.strip() for line in (ROOT / "toolkit.version").read_text("utf-8").splitlines())
                   if s and not s.startswith("#"))
        for sha in (pin, uses):
            if subprocess.run(["git", "-C", str(kit), "cat-file", "-e", f"{sha}^{{commit}}"]).returncode:
                self.skipTest(f"no toolkit: {sha} is not in {kit} (fetch it)")
        self.assertEqual(subprocess.run(["git", "-C", str(kit), "merge-base", "--is-ancestor", pin, uses]).returncode, 0,
                         f"toolkit.version {pin} is not an ancestor of hosted.yml's uses: {uses}")


if __name__ == "__main__":
    unittest.main()

"""#2524: the hosted tier's caller workflow stays manual, read-only and off the owner's runner until #2449/#2525."""
import re
import unittest
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / ".github/workflows/hosted.yml"


class HostedWorkflow(unittest.TestCase):
    def setUp(self):
        self.text = re.sub(r"(^|\s)#.*", "", FILE.read_text("utf-8"))  # comments may name what the code must not use

    def test_manual_dispatch_only(self):
        self.assertIn("\non:\n  workflow_dispatch:\n\n", self.text)

    def test_least_privilege_and_hosted_only(self):
        self.assertIn("\npermissions:\n  contents: read\n", self.text)
        for banned in ("self-hosted", "pull_request", "workflow_run", "secrets", "write", "runs-on"):
            self.assertNotIn(banned, self.text)

    def test_calls_the_toolkit_tier_at_a_full_sha(self):
        self.assertRegex(self.text, r"uses: synpoox/d2rAI-toolkit/\.github/workflows/hosted-mod\.yml@[0-9a-f]{40}\n")

    def test_no_job_takes_a_parity_check_name(self):
        # a hosted check named table-diff or unit could satisfy the trusted tier's required checks (#897)
        self.assertNotRegex(self.text, r"(?m)^  (table-diff|unit):|name: (table-diff|unit)\b")


if __name__ == "__main__":
    unittest.main()

"""Hosted gate wiring and docs-only behavior on synthetic PR merge commits."""
import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import hosted_unit  # noqa: E402

FILE = ROOT / ".github/workflows/hosted.yml"
WORKFLOW = yaml.load(FILE.read_text("utf-8"), Loader=yaml.BaseLoader)
JOBS = WORKFLOW["jobs"]


class HostedWorkflow(unittest.TestCase):
    def test_checks_always_report_on_prs_including_forks(self):
        self.assertEqual(WORKFLOW["on"], {
            "pull_request": "", "push": {"branches": ["main", "next"]}, "workflow_dispatch": "",
        })
        self.assertEqual(set(JOBS), {"hosted-table-diff", "hosted-unit"})
        for name, job in JOBS.items():
            with self.subTest(job=name):
                self.assertTrue({"needs", "if", "strategy", "continue-on-error"}.isdisjoint(job))
                for step in job["steps"]:
                    self.assertTrue({"if", "continue-on-error"}.isdisjoint(step))

    def test_least_privilege_and_hosted_only(self):
        self.assertEqual(WORKFLOW["permissions"], {"contents": "read"})
        self.assertEqual([job["runs-on"] for job in JOBS.values()], ["ubuntu-latest", "windows-latest"])
        for forbidden in ("secrets", "permissions", "uses", "environment"):
            self.assertTrue(all(forbidden not in job for job in JOBS.values()))
        for job in JOBS.values():
            steps = job["steps"]
            actions = [step for step in steps if "uses" in step]
            self.assertEqual(len(actions), 3)
            for checkout in actions[:2]:
                self.assertRegex(checkout["uses"], r"^actions/checkout@[0-9a-f]{40}$")
                self.assertEqual(checkout["with"]["persist-credentials"], "false")
                self.assertNotIn("token", checkout["with"])
            self.assertNotIn("ref", actions[0]["with"])
            self.assertEqual(actions[1]["with"]["repository"], "synpoox/d2rAI-toolkit")
            self.assertEqual(actions[1]["with"]["ref"], "${{ steps.pin.outputs.ref }}")
            self.assertRegex(actions[2]["uses"], r"^actions/setup-python@[0-9a-f]{40}$")
            self.assertTrue(all("secrets." not in str(step) for step in steps))

    def test_fixture_verification_and_portability_precede_docs_shortcut(self):
        commands = [step.get("run") for step in JOBS["hosted-table-diff"]["steps"]]
        self.assertEqual(commands[-3:-1], [
            "python .d2r-toolkit/tools/check_public.py --root . --portability --no-history",
            "python tools/upstream_reference.py verify",
        ])

    def test_python_discovery_ruff_and_native_build_run_once(self):
        commands = [step.get("run") for job in JOBS.values() for step in job["steps"]]
        for command in ("python tools/hosted_unit.py", "python -m ruff check tools",
                        "./plugin/build.ps1 -Tests"):
            self.assertEqual(commands.count(command), 1)
            self.assertIn(command, [step.get("run") for step in JOBS["hosted-unit"]["steps"]])
        wrapper = (ROOT / "plugin/build.ps1").read_text("utf-8")
        self.assertIn("$env:CTEST_NO_TESTS_ACTION = 'error'", wrapper)


class HostedTableDiff(unittest.TestCase):
    def setUp(self):
        if os.name == "nt":
            git_exec = Path(subprocess.check_output(["git", "--exec-path"], text=True).strip())
            self.bash = git_exec.parents[2] / "bin/bash.exe"
        else:
            self.bash = shutil.which("bash")
        self.assertTrue(self.bash, "hosted workflow tests need Bash")
        tmp = self.enterContext(tempfile.TemporaryDirectory())
        self.repo = Path(tmp)
        self.git("init", "-b", "base")
        self.write("files/data/example.txt")
        self.git("add", ".")
        self.git("commit", "-m", "base")
        self.base = self.git("rev-parse", "HEAD")

    def git(self, *args):
        result = subprocess.run(["git", "-c", "user.name=CI test", "-c", "user.email=ci@example.invalid", *args],
                                cwd=self.repo, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout.strip()

    def write(self, path, data="change"):
        file = self.repo / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(data, "utf-8")

    def validate(self, *paths, event="pull_request", mismatch=False, rename=False, bad_validator=""):
        self.git("checkout", "-B", "topic", self.base)
        if rename:
            (self.repo / "docs").mkdir(exist_ok=True)
            self.git("mv", "files/data/example.txt", "docs/example.txt")
        for path in paths:
            self.write(path, "proposed change")
        self.git("add", ".")
        self.git("commit", "--allow-empty", "-m", "head")
        head = self.git("rev-parse", "HEAD")
        self.git("checkout", "--detach", self.base)
        self.git("merge", "--no-ff", "-m", "PR merge", head)
        env = dict(os.environ, EVENT=event, BASE_SHA=self.base, HEAD_SHA=self.base if mismatch else head,
                   BAD_VALIDATOR=bad_validator)
        script = next(step["run"] for step in JOBS["hosted-table-diff"]["steps"] if step.get("name") == "Validate tables")
        # Run the actual Actions shell block, recording the validator commands and simulating their exit codes.
        record = 'python() { printf "%s\\n" "$*"; [[ "$1" != "$BAD_VALIDATOR" ]]; }\n'
        return subprocess.run([self.bash, "--noprofile", "--norc", "-eo", "pipefail", "-c", record + script],
                              cwd=self.repo, env=env, capture_output=True, text=True, timeout=30)

    def test_verified_docs_only(self):
        run = self.validate("plugin/README.md", "docs/img/a.png", "changelog.d/1.md")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("Verified docs-only PR", run.stdout)
        self.assertNotIn("tools/pd2_", run.stdout)

    def test_gate_inputs_run_both_validators(self):
        for paths, options in (
            (("files/data/example.txt",), {}),
            (("plugin/x.cpp", "README.md"), {}),
            (("tools/x.py",), {}),
            (("docs/deviations.md",), {}),
            (("Docs/Deviations/README.MD",), {}),
            ((), {"rename": True}),
            ((), {}),
            (("README.md",), {"mismatch": True}),
            (("README.md",), {"event": "push"}),
        ):
            with self.subTest(paths=paths, options=options):
                run = self.validate(*paths, **options)
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout.splitlines(), ["tools/pd2_diff.py --scope alpha", "tools/pd2_validate.py"])

    def test_either_validator_failure_fails_the_gate(self):
        for validator in ("tools/pd2_diff.py", "tools/pd2_validate.py"):
            with self.subTest(validator=validator):
                run = self.validate("files/data/example.txt", bad_validator=validator)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn(validator, run.stdout)


class HostedUnitResult(unittest.TestCase):
    def test_only_known_local_input_skips_allow_success(self):
        optional = Mock()
        optional.id.return_value = "test_act5_monpreset.Act5MonPreset.test_reimport_reproduces_monpreset"
        reason = "trusted-tier: needs pd2-data and D2R's stock tables"
        result = unittest.TestResult()
        result.startTest(optional)
        result.addSkip(optional, reason)
        result.startTest(self)
        self.assertTrue(hosted_unit.required_tests_passed(result))

        for unexpected_reason in ("no built tables", "trusted-tier: missing committed fixture",
                                  "trusted-tier: no pd2-data: run tools/pd2_extract.py"):
            with self.subTest(reason=unexpected_reason), contextlib.redirect_stderr(io.StringIO()) as stderr:
                result.skipped[:] = [(optional, unexpected_reason)]
                self.assertFalse(hosted_unit.required_tests_passed(result))
                self.assertIn(unexpected_reason, stderr.getvalue())

        result.skipped[:] = [(self, reason)]
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            self.assertFalse(hosted_unit.required_tests_passed(result))
            self.assertIn(self.id(), stderr.getvalue())

    def test_empty_or_entirely_skipped_suite_fails(self):
        result = unittest.TestResult()
        self.assertFalse(hosted_unit.required_tests_passed(result))
        result.startTest(self)
        result.addSkip(self, "no toolkit")
        self.assertFalse(hosted_unit.required_tests_passed(result))


if __name__ == "__main__":
    unittest.main()

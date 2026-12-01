"""Static guards of the publishing workflows (#2448): only a validated promotion merge on main may publish."""
import re
import unittest
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[2] / ".github" / "workflows"


def job(text: str, name: str) -> str:
    """The lines of one job (2-space key under jobs:) up to the next job."""
    m = re.search(rf"^  {name}:\n(.*?)(?=^  [\w-]+:\n|\Z)", text.split("\njobs:\n", 1)[1], re.M | re.S)
    if not m:
        raise AssertionError(f"no job {name}")
    return m.group(1)


def triggers(text: str) -> str:
    return text.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]


class ReleaseWorkflowTests(unittest.TestCase):
    release = (WORKFLOWS / "release.yml").read_text(encoding="utf-8")
    auto = (WORKFLOWS / "release-auto.yml").read_text(encoding="utf-8")

    def test_release_runs_by_hand_or_call_only_from_main_by_name(self):
        self.assertEqual(re.findall(r"^  (\w+):", triggers(self.release), re.M), ["workflow_dispatch", "workflow_call"])
        build = job(self.release, "build")
        self.assertIn("if: github.ref == 'refs/heads/main' && (github.event_name == 'workflow_dispatch' || "
                      "github.event_name == 'push')", build)
        self.assertNotIn("default_branch", self.release)

    def test_dry_run_defaults_on_and_skips_the_whole_publish_job(self):
        for kind in ("workflow_dispatch", "workflow_call"):
            block = triggers(self.release).split(f"  {kind}:", 1)[1]
            self.assertRegex(block, r"dry_run:\n(?:\s+\w+: .*\n)*?\s+default: true")
        publish = job(self.release, "publish")
        self.assertIn("if: ${{ !inputs.dry_run && github.ref == 'refs/heads/main' }}", publish)
        self.assertIn("environment: release", publish)
        self.assertIn("LAUNCHER_FEED_TOKEN", publish)
        self.assertNotIn("LAUNCHER_FEED_TOKEN", job(self.release, "build"))
        self.assertIn("contents: read", job(self.release, "build"))

    def test_auto_publish_is_push_to_main_only_and_off_until_the_variable(self):
        self.assertEqual(triggers(self.auto).strip(), "push:\n    branches: [main]")
        detect = job(self.auto, "detect")
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main' && "
                      "(vars.PD2R_AUTO_PUBLISH == '1' || vars.PD2R_AUTO_PUBLISH == 'dry-run')", detect)
        call = job(self.auto, "release")
        self.assertIn("if: needs.detect.outputs.release == 'true'", call)
        self.assertIn("uses: ./.github/workflows/release.yml", call)
        # anything but exactly "1" is a dry run
        self.assertIn("dry_run: ${{ vars.PD2R_AUTO_PUBLISH != '1' }}", call)
        self.assertNotIn("workflow_dispatch", self.auto)   # the manual path stays in release.yml

    def test_detect_requires_a_validated_two_parent_promotion(self):
        detect = job(self.auto, "detect")
        for guard in ('[ "$(git rev-parse HEAD)" = "$GITHUB_SHA" ]',
                      '"$(git rev-list --parents -n 1 HEAD | wc -w)" -ne 3',
                      "python tools/prepare_release.py --detect HEAD^1) || fail",
                      "\"$(git rev-parse 'HEAD^{tree}')\" = \"$(git rev-parse 'HEAD^2^{tree}')\" ] || fail",
                      'ls-remote --exit-code --tags origin "refs/tags/v$v"',
                      "for check in table-diff unit; do",
                      "commits/$head2/check-runs?check_name=$check"):
            self.assertIn(guard, detect)
        # only a validated release sets release=true, at the very end
        self.assertEqual(detect.count("release=true"), 1)
        self.assertLess(detect.index("check_name=$check"), detect.index("release=true"))


if __name__ == "__main__":
    unittest.main()

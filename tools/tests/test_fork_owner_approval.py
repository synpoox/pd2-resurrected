"""#2587: fork content enters the repo only with the owner's own, current `owner-approved` label."""
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fork_owner_approval import check  # noqa: E402

HEAD = "a" * 40
PUSHED = "2026-12-01T10:00:00Z"


def labeled(actor, at, event="labeled"):
    return {"event": event, "created_at": at, "actor": {"login": actor}, "label": {"name": "owner-approved"}}


def fake(timeline, labels=("owner-approved",), suites=(PUSHED,)):
    """Recorded API answers in the shape `gh api --paginate` gives them."""
    def api(path):
        if path.endswith("/pulls/7"):
            return [{"head": {"sha": HEAD}, "labels": [{"name": n} for n in labels]}]
        if "/timeline" in path:
            return [{"event": "committed", "sha": HEAD}] + timeline
        if f"/commits/{HEAD}/check-suites" in path:
            return [{"total_count": len(suites), "check_suites": [{"created_at": t} for t in suites]}]
        raise AssertionError(path)
    return api


class OwnerApproval(unittest.TestCase):
    def test_approved(self):
        ok, why = check(7, HEAD, fake([labeled("synpoox", "2026-12-01T11:00:00Z")]))
        self.assertTrue(ok, why)

    def test_wrong_actor(self):
        self.assertFalse(check(7, None, fake([labeled("contributor", "2026-12-01T11:00:00Z")]))[0])

    def test_removed_and_readded_by_someone_else(self):
        timeline = [labeled("synpoox", "2026-12-01T11:00:00Z"),
                    labeled("contributor", "2026-12-01T11:05:00Z", "unlabeled"),
                    labeled("contributor", "2026-12-01T11:06:00Z")]
        self.assertFalse(check(7, None, fake(timeline))[0])

    def test_label_removed(self):
        self.assertFalse(check(7, None, fake([labeled("synpoox", "2026-12-01T11:00:00Z")], labels=()))[0])

    def test_push_after_approval(self):
        self.assertFalse(check(7, None, fake([labeled("synpoox", "2026-12-01T09:00:00Z")]))[0])

    def test_force_push_after_approval(self):
        timeline = [labeled("synpoox", "2026-12-01T11:00:00Z"),
                    {"event": "head_ref_force_pushed", "created_at": "2026-12-01T12:00:00Z", "actor": {"login": "x"}}]
        self.assertFalse(check(7, None, fake(timeline))[0])

    def test_head_moved_since_review(self):
        self.assertFalse(check(7, "b" * 40, fake([labeled("synpoox", "2026-12-01T11:00:00Z")]))[0])

    def test_no_check_suite_fails_closed(self):
        self.assertFalse(check(7, None, fake([labeled("synpoox", "2026-12-01T11:00:00Z")], suites=()))[0])

    def test_api_error_fails_closed(self):
        def api(path):
            raise subprocess.CalledProcessError(1, ["gh", "api", path])
        ok, why = check(7, None, api)
        self.assertFalse(ok)
        self.assertIn("failing closed", why)

    def test_malformed_answer_fails_closed(self):
        self.assertFalse(check(7, None, lambda path: [])[0])


if __name__ == "__main__":
    unittest.main()

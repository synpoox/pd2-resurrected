"""#2587: fork content enters the repo only with the owner's own, current `owner-approved` label."""
import subprocess
import sys
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fork_owner_approval import check, gh_api, main  # noqa: E402

HEAD = "a" * 40
PUSHED = "2026-12-01T10:00:00Z"


def labeled(actor, at, event="labeled"):
    return {"event": event, "created_at": at, "actor": {"login": actor}, "label": {"name": "owner-approved"}}


def fake(timeline, labels=("owner-approved",), suites=(PUSHED,)):
    """Recorded API answers in the shape `gh api --paginate` gives them."""
    def api(path, items=False):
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
        self.assertFalse(check(7, HEAD, fake([labeled("contributor", "2026-12-01T11:00:00Z")]))[0])

    def test_removed_and_readded_by_someone_else(self):
        timeline = [labeled("synpoox", "2026-12-01T11:00:00Z"),
                    labeled("contributor", "2026-12-01T11:05:00Z", "unlabeled"),
                    labeled("contributor", "2026-12-01T11:06:00Z")]
        self.assertFalse(check(7, HEAD, fake(timeline))[0])

    def test_label_removed(self):
        self.assertFalse(check(7, HEAD, fake([labeled("synpoox", "2026-12-01T11:00:00Z")], labels=()))[0])

    def test_push_after_approval(self):
        self.assertFalse(check(7, HEAD, fake([labeled("synpoox", "2026-12-01T09:00:00Z")]))[0])

    def test_force_push_after_approval(self):
        timeline = [labeled("synpoox", "2026-12-01T11:00:00Z"),
                    {"event": "head_ref_force_pushed", "created_at": "2026-12-01T12:00:00Z", "actor": {"login": "x"}}]
        self.assertFalse(check(7, HEAD, fake(timeline))[0])

    def test_head_moved_since_review(self):
        self.assertFalse(check(7, "b" * 40, fake([labeled("synpoox", "2026-12-01T11:00:00Z")]))[0])

    def test_no_check_suite_fails_closed(self):
        self.assertFalse(check(7, HEAD, fake([labeled("synpoox", "2026-12-01T11:00:00Z")], suites=()))[0])

    def test_api_error_fails_closed(self):
        def api(path, items=False):
            raise subprocess.CalledProcessError(1, ["gh", "api", path])
        ok, why = check(7, HEAD, api)
        self.assertFalse(ok)
        self.assertIn("failing closed", why)

    def test_malformed_answer_fails_closed(self):
        self.assertFalse(check(7, HEAD, lambda path, items=False: [])[0])

    def test_sha_is_required(self):
        self.assertFalse(check(7, None, fake([labeled("synpoox", "2026-12-01T11:00:00Z")]))[0])
        with self.assertRaises(SystemExit):
            main(["7"])

    def test_fast_forward_to_older_commit(self):
        # owner approved head A; the author fast-forwards to B whose first check suite predates the approval
        # (B was pushed earlier elsewhere) and no force-push event exists: only the --sha pin catches it
        ok, why = check(7, "b" * 40, fake([labeled("synpoox", "2026-12-01T11:00:00Z")]))
        self.assertFalse(ok)
        self.assertIn("not the reviewed", why)

    def test_non_object_event_fails_closed(self):
        api = fake(["oops", labeled("synpoox", "2026-12-01T11:00:00Z")])
        ok, why = check(7, HEAD, api)
        self.assertFalse(ok)
        self.assertIn("failing closed", why)


class GhApi(unittest.TestCase):
    def test_multi_page_timeline_flattens(self):
        # two pages of array items, as `gh api --paginate --jq .[]` prints them
        pages = "\n".join(['{"event":"committed"}', '{"event":"labeled","label":{"name":"x"}}', '{"event":"committed"}'])
        done = subprocess.CompletedProcess([], 0, stdout=pages)
        with mock.patch("fork_owner_approval.subprocess.run", return_value=done) as run:
            events = gh_api("repos/o/r/issues/7/timeline", items=True)
        self.assertEqual(3, len(events))
        self.assertEqual(".[]", run.call_args.args[0][4])
        self.assertIn("--paginate", run.call_args.args[0])


if __name__ == "__main__":
    unittest.main()

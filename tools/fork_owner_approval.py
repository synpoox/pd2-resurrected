"""#2587: exit 0 only if the owner approved importing fork PR <n> at its current head, else non-zero.

Approval is GitHub state only: the `owner-approved` label is on the PR, the newest `labeled owner-approved`
timeline event is by `synpoox`, and that event is newer than the head commit's arrival (its first check suite)
and every force push. A new push voids it. Any API error or missing data fails closed.

Usage: py -3 tools/fork_owner_approval.py <pr> --sha <reviewed head sha>
"""
import argparse
import json
import subprocess
import sys

REPO = "synpoox/pd2-resurrected"
OWNER = "synpoox"
LABEL = "owner-approved"


def gh_api(path, items=False):
    """JSON documents from `gh api --paginate`, one per page; items=True flattens array pages into their items."""
    out = subprocess.run(["gh", "api", "--paginate", "--jq", ".[]" if items else ".", path],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def check(pr, sha, api=gh_api):
    """Return (ok, reason)."""
    try:
        (pull,) = api(f"repos/{REPO}/pulls/{pr}")
        head = pull["head"]["sha"]
        if not sha or sha != head:
            return False, f"head is {head}, not the reviewed {sha}"
        if LABEL not in [lab["name"] for lab in pull["labels"]]:
            return False, f"no '{LABEL}' label"
        events = api(f"repos/{REPO}/issues/{pr}/timeline?per_page=100", items=True)
        labeled = [e for e in events if e.get("event") == "labeled" and e["label"]["name"] == LABEL]
        if not labeled:
            return False, "no labeled event"
        last = labeled[-1]
        actor = (last.get("actor") or {}).get("login")
        if actor != OWNER:
            return False, f"label last added by {actor!r}, not {OWNER}"
        pushes = [e["created_at"] for e in events if e.get("event") == "head_ref_force_pushed"]
        suites = []
        for page in api(f"repos/{REPO}/commits/{head}/check-suites?per_page=100"):
            suites += [s["created_at"] for s in page["check_suites"]]
        if not suites:
            return False, f"no check suite records when {head} was pushed"
        pushed = max([min(suites)] + pushes)  # ISO-8601 UTC strings compare in time order
        if not last["created_at"] > pushed:
            return False, f"approval at {last['created_at']} is not after the head push at {pushed}"
        return True, f"approved by {OWNER} at {last['created_at']} for head {head}"
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, TypeError, AttributeError) as e:
        return False, f"API error, failing closed: {e}"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("pr", type=int)
    p.add_argument("--sha", required=True, help="the head commit the review read; must still be the PR head")
    a = p.parse_args(argv)
    ok, reason = check(a.pr, a.sha)
    print(("APPROVED: " if ok else "NOT APPROVED: ") + reason)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

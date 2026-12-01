# Triage Labels

The skills speak in terms of five canonical triage roles. This file maps those roles to the actual label strings used in this repo's issue tracker.

| Label in mattpocock/skills | Label in our tracker | Meaning                                  |
| -------------------------- | -------------------- | ---------------------------------------- |
| `needs-triage`             | `needs-triage`       | Maintainer needs to evaluate this issue  |
| `needs-info`               | `needs-info`         | Waiting on reporter for more information |
| `ready-for-agent`          | `ready-for-agent`    | Fully specified, ready for an AFK agent  |
| `ready-for-human`          | `ready-for-human`    | Requires human implementation            |
| `wontfix`                  | `wontfix`            | Will not be actioned                     |

When a skill mentions a role (e.g. "apply the AFK-ready triage label"), use the corresponding label string from this table.

Edit the "Label in our tracker" column to match whatever vocabulary you actually use.

## Other labels

- `pd2-origin`: the bug exists in PD2 itself and we fixed it in the port. Use with `bug`; each one gets a row in [pd2-origin-bugs.md](../pd2/origin-bugs.md).

## Contributor labels and claiming

Triage-state labels above are never replaced by these; an issue can carry both.

- `good first issue`: small, bounded, no owner infrastructure needed. `help wanted`: bounded, open to outside contributors.
- Area labels (one per issue): `area:data`, `area:docs`, `area:art`, `area:qa`, `area:plugin`, `area:localization`.
- Claim: a human comments "I'll take this" and a maintainer assigns them. An assigned issue is theirs until they release it or go quiet for 14 days (a maintainer then unassigns after a ping).
- Agents and lanes skip any issue that is assigned to a human or labelled `good first issue`/`help wanted`, unless the owner hands it out.
- Triage: a maintainer applies `good first issue`/`help wanted` and the area label only after the issue is bounded and `needs-triage` is cleared; the same maintainer reviews and merges the PR.
- Curated lists: [good first issue](https://github.com/synpoox/pd2-resurrected/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), [help wanted](https://github.com/synpoox/pd2-resurrected/issues?q=is%3Aissue+is%3Aopen+label%3A%22help+wanted%22).

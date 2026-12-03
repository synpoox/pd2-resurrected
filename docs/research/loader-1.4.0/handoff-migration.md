> Superseded 2026-12-03: see README.md "Current scope". Kept as a record.

# Loader 1.4.0 migration: handoff

Supersedes [handoff-gate.md](handoff-gate.md) (and the Codex gate handoff, which is not in this repository).

## Directive (owner, 2026-12-02)

- Adoption of Loader 1.4.0-beta at ABI 5 is definitively approved. This supersedes decision 21 and the standalone cutover gate
  of migration-options section 6.3.
- Implementation first, not diagnostics first. Reuse existing research, diagnostic commits, branches, artifacts and validated evidence.
- Phase 1 proceeds directly: SDK migration, toolkit changes, native hooks, PD2R plugins, companion configuration, release
  compatibility. Incompatibilities are found, fixed and tested incrementally. No exhaustive diagnostic sweep first; checks are
  not repeated unless evidence is invalidated.
- Priorities: native hook correctness, save integrity, core gameplay, plugin stability. Integrity checks are never weakened.
  Existing slot and save-copy rules apply. Approved companion exclusions and feature deviations (decision 8; docs/deviations.md) apply.
- Opus: orchestration, research, complex RE, game validation, independent reviews. Sonnet: implementation. Reviewed dependency
  PRs (toolkit, harness) may merge under their existing safeguards.
- No merges into `main`, no releases, no upstream posts.

## Branch

`migration/loader-1.4.0`, created from `origin/next` at `05b9a622`. All PD2R migration PRs target it. It does not merge into
`next` before acceptance. The 1.3.1 release line on `next` stays operational until then.

## Lane map

Epic #2673. M-PD-06 (#2679) had toolkit PRs d2rAI-toolkit#393 (#389, M-TK-04) and #394 (#390, M-TK-05) as its only blockers; both merged (toolkit main ff7b249, runtime check passed on Slot3) and #389/#390 are closed. M-PD-06 is in progress on `migration/loader-1.4.0`. Then M-PD-07 and M-PD-08, with
M-PD-14, M-PD-15 and M-PD-17 beside them (#2680 and later depend on #2679). M-PD-16 takes the failed rows. M-PD-20 (#2677) is
the acceptance sweep, last.

## Reused

- Diagnostic a43006ae (branch `research/loader-1.4.0-gate-diagnostic`): independent admission review CLEARED WITH CONDITIONS.
  Finding: its hit relay is off, so crushing blow, open/deep wounds and the prime-evil slow exception are off on that build.
  This is a G-5 item for M-PD-07 and M-PD-16, not a blocker.
- ABI 5 probe df3efacb (branch `research/loader-1.4.0-gate-abi5-probe`): reviewed; its G-7 run is targeted validation for
  M-PD-14, M-PD-15 and M-PD-17.
- The audit and runtime records in this folder (lanes/r-runtime.md and the rest).

## Acceptance

G-1 to G-8 of migration-options section 6.3 as acceptance criteria: targeted validation while each part lands, then one
consolidated regression sweep (M-PD-20) before the integration merge into `next`. The owner approves that merge.

## Next steps (2026-12-03)

- Parts still off after #2703: the list and issues are in #2689.
- Exit crash: under investigation.
- Loader config keys: #2693 (`shared_stash_gold_per_tab`), #2704 (`entity_pool_mb`), #2686, #2687.

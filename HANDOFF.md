# PD2R OpenAI map remasters — 2026-12-05

## State

- Resume [#2842](https://github.com/synpoox/pd2-resurrected/issues/2842). The working base was `migration/loader-1.4.0` at `a5d9ecdfa5da95cb68bd56201242eaee5d2f2492`, with toolkit pin `62ef396`. [PR #2843](https://github.com/synpoox/pd2-resurrected/pull/2843) shipped stock 4× floor-edge padding for `frozenriver1` and `ruinedcistern`. The pilot repaints are still research artifacts.
- [#2841](https://github.com/synpoox/pd2-resurrected/issues/2841) tracks other stock seams, beginning with Torajan Jungle. [#2838](https://github.com/synpoox/pd2-resurrected/issues/2838) tracks verified missing north-corner cliff faces, and [#2844](https://github.com/synpoox/pd2-resurrected/issues/2844) tracks the pillar report and broader geometry audit.
- OpenAI produced a complete Ancestral Trial room (69 directly repainted regions and one preserved flat fill), then the full `frozenriver1` layout. The two-atlas BC1 overlay passed a Slot 3 Hell game check with Loader 1.4.0-beta. `frozenriver2` and `frozenriver3` were inventoried but remain unpainted. The built-in generator did not expose a model ID. The Ruined Cistern OpenAI work covered six sample pieces. The later full-room Cistern preview used local FLUX.2 Klein 4B and was offline.

## Artifacts on the owner machine

Look under `%USERPROFILE%/.codex/visualizations/2026/12/05/01a244c2-874b-7d20-85a6-541b61ecf9d8/`. The complete research tree is `mxl-repaint-research/`. The curated local archive is `pd2-openai-remaster-pilots.zip` (170,283,816 bytes, SHA-256 `da43bde61eec5853eabddef445c8cc9edec1bbd1baa02fdaa02fdaed7975e90b7`). The archive contains source guides, raw outputs, registration reports, previews, and game-format pilot overlays. It uses paths relative to the research root.

| Start here | Evidence and reuse |
| --- | --- |
| `report.md`, `public-provenance.md` | MXL 0.1.30 vs 0.1.31. Public evidence shows the registered-atlas import workflow and the older Real-ESRGAN recipe. The repaint generator is unidentified. |
| `ancestral-trial/openai-full/` | Approved room guide edits, prompts, coverage and luma reports, registration preview, and side-by-side renders. |
| `ancestral-trial/map-pilot/` | Whole-variant guides and raw sheets, per-variant inventory, `pack.py`, source/output hashes in `build-report.json`, overlay ZIP, and `TESTING.md`. |
| `ancestral-trial/seam-fix/` and `cistern-pilot/README.md` | Separate repaint continuity experiment, before/after views, and the Cistern iteration history. |

## Resume

1. Start from the latest migration head with the pinned toolkit, HDKit, the authorized D2R extract, and the current stock 4× cache. The research render scripts reference machine-local inputs and MXL v0.1.31 HDKit. Review paths and source atlas hashes before running them. The pilot ZIP predates the merged padding change, so rebuild against current inputs when hashes differ.
2. Reuse annotated, masked six-piece guides. Register edits to the original UV rectangles, preserve silhouettes and partial cutouts, limit palette/luma drift, and test repeated floor joins at multiple mip levels. Keep painted detail continuous across joins. Stock alpha coverage and generated texture continuity are separate checks. Cache guides, masks, prompts, raw outputs, transforms, versions and hashes. Builds should consume approved output bytes.
3. Hand-review matching HDKit room views and individual materials, then test in an authorized slot with the full shared texture set. Missing `flat_nrm.texture` and `flat_orm.texture` in a temporary Slot 5 overlay made even stock floors black. Slot 5 was restored and released. Slot 3 was left to the owner's existing pilot, and Slot 2 is excluded.

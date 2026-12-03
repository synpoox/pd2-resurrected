# Handoff: PD2R on D2RLoader 1.4.0-beta (2026-12-02)

This branch (`handoff/loader-1.4.0`) is an orphan: this one file, one commit, no shared history. It is never merged and has no PR.
The state it describes is `origin/migration/loader-1.4.0` at `9f6dabd3`.

## State

PD2R's parts run on loader 1.4.x (plugin ABI 5) on the integration branch `migration/loader-1.4.0`.
The branch is **not** merged into `next`. That merge is the owner's call, made after acceptance.

Acceptance run (#2677, closed): **PASS** on Slot5 at `a0bdee65`, with a release-like install. All 4 plugins were accepted. core-rules installed 194 of 197 parts; the 3 off are the known ones. core-events installed 28 of 28. Join, `goto 2`, `goto 1` and Save and Exit ran with no fault. Exit code 0xC0000409 at close is #2701. 15 companions loaded. All 6 loader keys are present, with no unknown-key warning. #2718 was then checked on Slot3 (load and hook pass). Details: https://github.com/synpoox/pd2-resurrected/issues/2677#issuecomment-7366082113

**Final check (2026-12-03, Slot3, head `5fff4add`): PASS.** A release-like install joined Hell and did Save and Exit, with exit code 0 and no crash report. All 4 plugins run 0.3.2 with the gate matched. Every part is on except charm rows and stash stacks (#2694). Slot3 and Slot5 (the owner's) both have 1.4.0 builds. https://github.com/synpoox/pd2-resurrected/issues/2673#issuecomment-7366583500

Merged into `migration/loader-1.4.0`:

| PR | What |
|---|---|
| #2697 | Toolkit pin at SDK ABI 5 with the image guard |
| #2698 | Image gate and 1.4.0 cache (L1) |
| #2703 | Fixed RVAs kept; `imageBase = exeBase` on the accepted image (fixed the 0x34b440 fault) |
| #2705 | Stash gold cap and entity pool parts dropped; the loader keys replace them |
| #2707 | Gem list free off on 1.4 (it caused the Save and Exit AV at D2R.exe+0x122FE25) |
| #2708 | Inventory lock via client wrappers; item pictures retired; Rathma poison via CombatService; invaders gear |
| #2709 | Crushing blow via CombatService; boss auras via Encounter `decideAura`; Rathma damage step |
| #2712 | Loader config keys in companions/manifest.json; Merc Drop On Hire and Item Roll Ranges dropped |
| #2718 | Core-rules gold pickup retired; the loader's own pickup owns it (#2717) |
| #2721 | Bind and Summon is no longer bundled: it crashed the game at close |
| #2722 | Gem list free dropped: loader 1.4 frees the lists itself; ours freed them twice (the Save and Exit crash) |
| #2723 | Sockets: the needless channel retry after a game ends is gone (#2719) |
| #2725 | Pyre Loot Filter, Pyre Stash Search and Controller QOL Updates on their 1.4.0 builds (closes #2713) |
| #2727 | Controller QOL aim reticle off: its 1.4.0 build drew with no ImGui window and faulted every frame (#2726), which preceded the owner's Slot5 crash |

Docs merged into `next`: #2700, #2706. Toolkit #398 merged.

## How it works

- The game image stamp is the same on 1.3.1 and 1.4.0 (0x69a774a9). All 346 cached RVAs match the toolkit. Don't re-verify this.
- `plugin/common/image_gate.h` accepts D2RCore 1.4.x by version text and sets `d2r::imageBase`. On refusal, every part stays off.
- The loader owns the `.maho` thunk slots, and the launcher blocks edits to D2RCore.dll. `LoaderOwnsThunkSlots()` (`plugin/common/loader_slots.h`) guards the old slot writes.
- Loader keys sit on the Pyre Loot Filter entry's `loader_settings` in companions/manifest.json. The toolkit's `release/companions.py` merges them and keeps keys already set. The keys:
  - `shared_stash_gold_per_tab = 25000000`
  - `entity_pool_mb = 2040`
  - `add_shared_tabs`
  - `set_materials_limit = 255`
  - `use_shared_gold_for_payments = false`
  - `d2rcore.items.item_stat_ranges`
  - `d2rcore.player.drop_mercenary_equipment_on_hire`
  - `d2rcore.gold.enabled` (the loader's auto gold pickup, which stays on)

## Off on 1.4

- Charm rows and stash stacks: they need a loader thunk slot (#2694).
- Personal stash gold above 2,500,000 is lost on load. This is accepted for the alpha and is in `changelog.d/2693-stash-gold-loader.md`.

## Open issues

- Release and acceptance (#2677 is done):
  - #2673 (cutover)
  - #2675 (gate)
  - #2678 (release notes)
  - #2687 (companion manifest; the companion issues are its children)
  - #2688 (release metadata)
- Follow-ups:
  - #2694 (charm rows and stash stacks)
  - #2710 (inventory lock with more than one client)
  - #2711 (crushing blow double roll; herald and boss spawn)
- Companions: #2540 (Cast Triggers), #2714 (Left Click Auras), #2716 (Controller QOL: one patch refusal left). Only Pyre has 1.4.0 builds so far (checked 2026-12-03); the others are still 1.3.1 builds.
- #2701: Bind And Summon is not shipped (#2721). The owner handles a fork.
- After the release: #2676, #2690. #1080 is out of scope for this migration.

## Next steps

1. Release notes (#2678): add release-note lines from `changelog.d/` on the migration branch. Put no issue numbers in player notes.
2. Release metadata (#2688): prepare only. No release, tag or upstream post without the owner.
3. The owner merges `migration/loader-1.4.0` into `next`. Agents never merge it, and never touch `main`.
4. Then the follow-ups above, oldest first.

## Rules this migration runs under

These are memory rules: `loader14-minimal-port`, `continue-past-blockers` and `debug-mode-console-command`.

- Keep the fixed RVAs. Don't port the 2,024 undeclared addresses.
- Game checks read the console and plugin logs only: did each part load and hook? Go further only if the code proves something is broken.
- 1.4.0 console:
  - `cheat god 1`;
  - plain `goto <level>`;
  - `nogethit` and `speedup` don't exist.
- A blocker gets the safe fallback: the part stays off with a logged reason, or an issue is filed. It never stops the work.
- PD2R is an alpha: data loss goes in the changelog and is not engineered around.
- Bisect a crash at exit by DLL first.
- Slots: Slot5 and Slot3 are 1.4.0, Slot4 is the 1.3.1 control.
  - Env: `MODKIT_PROJECT=pd2-resurrected`, `MODKIT_TESTING_CONFIG=C:\D2RTestSlots\modkit-testing-pd2.toml`.
  - Start a game only with `game_ctl.py start`.
  - Back up the slot and check its hashes before a run; restore and verify them after.
- Remove a worktree only with the toolkit's `tools/worktree_remove.ps1`.

## Loose ends

- Local, unpushed branches `ticket/2680-l2-items`, `-l3-skills`, `-l4-events` and `-l5-ui` hold stopped work from the old plan (signature conversion). It isn't needed. Delete them when the owner agrees.
- The Buff HUD companion warns that widget updates failed on 1.4 (seen in the acceptance run). No issue is filed for it yet.
- The pinned toolkit worktree `d2rAI-toolkit-c03d0509e146` (beside the toolkit checkout) (pin c03d0509) is used for plugin builds; `plugin/build.ps1` asks for it.

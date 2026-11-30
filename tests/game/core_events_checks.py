"""core-events game checks for d2rAI-toolkit's testing/ framework (game_checks.py).

uber-scaling (#347, docs/pd2/uber-bosses-dll.md section 4) reads <slot>/mods/<mod>/d2rloader/logs/core-maps.log.
Environment for every command here (docs/agents/game-slots.md): MODKIT_PROJECT=pd2-resurrected, MODKIT_TESTING_CONFIG=C:/D2RTestSlots/modkit-testing-pd2.toml, MODKIT_RUN=<lock owner>; the toolkit refuses to run without a config.

Setup: tools/install.ps1 on the merged data, a level 90+ character in Hell. In game: `debug_mode`, then `cheat goto 109,5074,5114` (the Blood
Fountain), `cheat spawn dcma,inv 0` and right-click the key there: it opens Diablo Clone's arena (level 170, PD2's
Pandemonium Fortress, #2328; Cartographer's 145 is retired, #2367). Tier 0 is that first open, so the counters read 0; for tiers 1-2 cube the key alone
once per tier before each right-click),
then `cheat mspawn uberdiablonew`, `cheat mspawn dcloneskele,3` and a monster outside the fight set, `cheat mspawn
zombie1`. Then:
  py testing/game_checks.py --path <repo>/tests/game --module core_events_checks run core-events-ub2 --slot N
Passed on Slot5 (#347, level 95 Amazon, Hell): 14 monsters x1.5 at full life, Dclone 1053000 -> 1579500, the zombie
not scaled.

"""
import re

from check_helpers import plugin_log
from game_checks import check

PLUGIN = "core-events"  # log line prefix
LOG = "core-maps"  # log file: core-events keeps plugin id core-maps (#1044)
BOSSES = {806, 950, 951, 952, 953, 1129}
FIGHT = BOSSES | set(range(807, 812)) | set(range(903, 909)) | set(range(954, 957)) | {983, 985, 986, 1123, 1124,
                                                                                      1130, 1131, 1132, 1157, 1158}
# uber_entry.cpp: "uber: level %d (%s, source %d) open at tier %d, ..."
UBER_OPEN = r"uber: level \d+ .*?open at tier"
SCALED = re.compile(r"uber scaling: monster (\d+) \(unit (\d+)\) in level (\d+), tier (\d+), entries (\d+)(?: \(boss\))?: "
                    r"maxhp (\d+) -> (\d+), life (\d+) -> (\d+), skills \+(\d+), absorbs (-?\d+)/(-?\d+), dr (-?\d+), "
                    r"plr (-?\d+)")


def _log(ctx) -> str:
    return plugin_log(ctx, LOG, scope="mod", skip_if_missing=True, prefix=PLUGIN)


def expected_maxhp(maxhp: int, tier: int, boss: bool) -> int:
    """PD2's 0x10381160 in whole life points (the log's): the dropped fraction of a point grows by up to the factor (5.6), so within 6."""
    p = maxhp * 3 // 2 if tier < 1 else maxhp * (4 if boss else 3)
    return p + tier * (p * 20 // 100)


@check("uber-scaling", tags=["core-events-ub2"])
def uber_scaling(ctx):
    """Each scaled fight monster has PD2's maxhp and +skills for its tier, a boss its absorbs, none scaled twice."""
    # unit ids repeat across games, and a tier-0 re-entry remakes the minions with their rooms: one scaling per entry
    games = re.split(UBER_OPEN, _log(ctx))
    rows = [(g,) + tuple(int(v) for v in m.groups()) for g, text in enumerate(games) for m in SCALED.finditer(text)]
    if not rows:
        ctx.skip("no 'uber scaling:' line yet (open an uber area and spawn a fight monster)")
    units = [(r[0], r[5], r[2]) for r in rows]
    assert len(units) == len(set(units)), f"a unit was scaled twice in one entry: {sorted(units)}"
    rows = [r[1:] for r in rows]
    for cls, unit, level, tier, entries, old, new, _, _, skills, absorb, magic, dr, plr in rows:
        boss = cls in BOSSES
        assert cls in FIGHT, f"monster {cls} is not an uber fight monster but was scaled"
        assert abs(new - expected_maxhp(old, tier, boss)) <= 6, f"monster {cls}: maxhp {old} -> {new} at tier {tier}"
        assert skills >= 4 * tier, f"monster {cls}: skills +{skills} at tier {tier}"
        e = max(entries - 1, 0)
        if boss:
            assert absorb >= 7 * tier + 2 * e and magic >= 3 * tier + 2 * e, f"boss {cls}: absorbs {absorb}/{magic}"
    return f"{len(rows)} monsters scaled: " + ", ".join(f"{r[0]} t{r[3]} {r[5]}->{r[6]}" for r in rows[:6])

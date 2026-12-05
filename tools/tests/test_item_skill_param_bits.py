"""Every skill id an item property stores in its stat's param fits that param's Save/Send Param Bits (#2852).

item_nonclassskill, item_singleskill and item_aura save the skill id in 9 bits: a merged skill id >= 512 loads back as
another skill. hit-skill and charged stats pack the level in the param's low 6 bits, so the skill gets the rest."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import data_tables  # noqa: E402

SKILL_FUNCS = {"11", "12", "19", "22"}  # properties.txt func1: ctc, random skill (min..max), charges, skill/oskill/aura
LEVEL_BITS = {"2": 6, "3": 6}  # itemstatcost Encode: skill << 6 | level
ITEM_TABLES = ["uniqueitems", "setitems", "sets", "runes", "magicprefix", "magicsuffix", "automagic", "gems",
               "cubemain", "qualityitems"]


def prop_columns(head):
    """(code, param, min, max) column names of each property slot in a table header."""
    for c in head:
        for a, b in (("Code", "Param"), ("code", "param"), ("prop", "par")):
            if a in c and c.replace(a, b) in head:
                yield c, c.replace(a, b), c.replace(a, "Min" if a == "Code" else "min"), c.replace(a, "Max" if a == "Code" else "max")
        if c.startswith("mod ") and c[4:].isdigit():  # cubemain
            yield c, c + " param", c + " min", c + " max"


class ItemSkillParamBits(unittest.TestCase):
    def test_skill_ids_fit_param_bits(self):
        data_tables.need(self)
        skills = {r["skill"].lower(): int(r["*Id"]) for r in data_tables.rows("skills") if r["skill"]}
        stats = {r["Stat"]: r for r in data_tables.rows("itemstatcost")}
        limit = {}
        for p in data_tables.rows("properties"):
            if p["func1"] in SKILL_FUNCS and p["stat1"] in stats:
                s = stats[p["stat1"]]
                bits = min(int(b) for b in (s["Save Param Bits"], s["Send Param Bits"]) if b.strip())
                limit[p["code"].lower()] = (p["func1"], 1 << (bits - LEVEL_BITS.get(s["Encode"], 0)))
        self.assertIn("oskill", limit)
        bad, seen = [], 0
        for tab in ITEM_TABLES:
            rows = data_tables.rows(tab)
            cols = list(prop_columns(list(rows[0])))
            for r in rows:
                for code, par, lo, hi in cols:
                    if r.get(code, "").lower() not in limit:
                        continue
                    func, cap = limit[r[code].lower()]
                    for v in ((r.get(lo, ""), r.get(hi, "")) if func == "12" else (r.get(par, ""),)):
                        if not v.strip():
                            continue
                        sid = int(v) if v.strip().isdigit() else skills.get(v.strip().lower())
                        seen += 1
                        if sid is None or sid >= cap:
                            name = next(iter(r.values()))
                            bad.append(f"{tab} {name!r} {code}={r[code]} {v!r}: skill id {sid}, param holds < {cap}")
        self.assertGreater(seen, 100)
        self.assertEqual(bad, [], "skill ids past the stat's param bits load back as another skill")


if __name__ == "__main__":
    unittest.main()

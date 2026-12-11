"""Every skills.txt `skilldesc` names an exact-case skilldesc.txt row; D2R asserts on an index it cannot resolve (#1908)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tests import data_tables as dt  # noqa: E402


class SkillDescRefs(unittest.TestCase):
    def test_skills_name_existing_skilldesc_rows(self):
        dt.need(self)
        rows = {r["skilldesc"] for r in dt.rows("skilldesc")}
        bad = [(r["skill"], r["skilldesc"]) for r in dt.rows("skills") if r["skilldesc"] and r["skilldesc"] not in rows]
        self.assertEqual(bad, [])

    def test_legacy_assassin_staffmod_has_hidden_description(self):
        dt.need(self)
        imp_fireball = next(row for row in dt.rows("skills") if row["*Id"] == "283")
        self.assertEqual(imp_fireball["skill"], "Imp Fireball")
        self.assertEqual(imp_fireball["charclass"], "")
        descriptions = {row["skilldesc"]: row for row in dt.rows("skilldesc")}
        self.assertTrue(imp_fireball["skilldesc"] in descriptions, "skill 283 needs an off-tree description")
        description = descriptions[imp_fireball["skilldesc"]]
        self.assertEqual((description["SkillPage"], description["ListRow"]), ("0", "-1"))
        strings = json.loads((dt.DATA / "local/lng/strings/skills.json").read_bytes())
        names = {entry["Key"]: entry.get("enUS") for entry in strings}
        self.assertEqual(names[description["str name"]], "Imp Fireball")


if __name__ == "__main__":
    unittest.main()

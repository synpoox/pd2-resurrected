"""The Iron Golem's pet type is row 3 (#3050): D2R's save writer (0x534f60) saves only the pet of type 3, and only
when it is an irongolem. PD2's table has irongolem there too; a merge by name puts PD2's `golem` on D2R's row 3."""
import unittest

import data_tables


class IronGolemPetType(unittest.TestCase):
    def test_irongolem_is_row_3(self):
        data_tables.need(self)
        names = [r["pet type"] for r in data_tables.rows("pettype")]
        self.assertEqual(names[3], "irongolem")
        self.assertIn("golem", names)
        skills = {r["skill"]: r["pettype"] for r in data_tables.rows("skills")}
        self.assertEqual(skills["IronGolem"], "irongolem")
        self.assertEqual({skills[s] for s in ("Clay Golem", "BloodGolem", "FireGolem")}, {"golem"})


if __name__ == "__main__":
    unittest.main()

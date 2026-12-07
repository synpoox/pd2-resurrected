"""monpet.txt (#3013): Bind Demon / Consume target rows. D2R-only table, keyed by the exact monstats Id (case-sensitive)."""
import unittest
from collections import Counter

import data_tables as dt


class Monpet(unittest.TestCase):
    def setUp(self):
        dt.need(self)

    def test_keys_exist_and_are_unique(self):
        keys = [r["monster"] for r in dt.rows("monpet")]
        ids = {r["Id"] for r in dt.rows("monstats")}
        # D2R's 22 superunique rows are keyed by the superunique name, not a monstats Id.
        supers = {r["Superunique"] for r in dt.rows("superuniques")}
        self.assertEqual([k for k, n in Counter(keys).items() if n > 1], [])
        self.assertEqual([k for k in keys if k not in ids and k not in supers], [])

    def test_ships_pd2_demons(self):
        self.assertIn("goatmanmap", {r["monster"] for r in dt.rows("monpet")})


if __name__ == "__main__":
    unittest.main()

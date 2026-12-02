"""core_rules_checks imports on the PD2R_SLOT / PD2R_RULE registry and core-rules-loads checks its summary (#2635)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools"))


class Ctx:
    def ensure_running(self):
        pass

    def skip(self, msg):
        raise unittest.SkipTest(msg)


class CoreRulesChecksDiscovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            sys.path.insert(0, str(__import__("pd2_table").toolkit(ROOT) / "testing"))
        except (ValueError, ImportError, OSError) as e:  # no toolkit: no check framework to import
            raise unittest.SkipTest(f"no toolkit: {e}")
        sys.path.insert(0, str(ROOT / "tests" / "game"))
        import game_checks
        import core_rules_checks  # the old Functions[] parser raised ValueError here
        cls.c, cls.registry = core_rules_checks, game_checks.REGISTRY

    def test_named_checks_are_discovered(self):
        for name in ("core-rules-loads", "split-throw-cast"):
            self.assertEqual(self.registry[name].fn.__module__, "core_rules_checks")
        self.assertIn("core-rules", self.registry["core-rules-loads"].tags)

    def test_loads_checks_the_registry_summary(self):
        slots, rules, n = self.c.SKILL_REGISTRY
        self.assertGreater(n, slots + rules - 1)  # every rule adds 1, a PD2R_RULE_N its `tried`
        good = f"core-rules: skills {n}/{n} installed ({slots} slots, {rules} rules); 0 partial, 0 failed\n"
        old = self.c._log
        try:
            self.c._log = lambda ctx: good
            self.assertIn(f"{n}/{n} installed", self.c.core_rules_loads(Ctx()))
            self.c._log = lambda ctx: good.replace(f"{n}/{n}", f"{n - 1}/{n}").replace("0 failed", "1 failed")
            with self.assertRaises(AssertionError):
                self.c.core_rules_loads(Ctx())
        finally:
            self.c._log = old


if __name__ == "__main__":
    unittest.main()

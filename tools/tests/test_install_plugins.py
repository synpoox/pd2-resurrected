"""install.ps1 installs our plugins mod-scoped and moves our old game-wide copies out (#1017, #1180)."""
import re
import unittest
from pathlib import Path

SCRIPT = (Path(__file__).resolve().parents[1] / "install.ps1").read_text(encoding="utf-8")


class KnownPlugins(unittest.TestCase):
    def test_plugins_install_in_the_mod_folder(self):  # #1180: file-name order puts core-rules before Cast Triggers
        self.assertIn(r'$plugins = Join-Path $Game "mods\$repoMod\d2rloader\plugins"', SCRIPT)

    def test_old_game_wide_copies_always_move(self):  # a second copy would load
        ours = re.search(r"^\$isOurs = \{(.*)\}", SCRIPT, re.M).group(1)
        for name in ('"core-*.dll"', '"cartographer.dll"', '"d2rl-charm-inv.*"'):
            self.assertIn(name, ours)
        self.assertIn("(& $isOurs $_.Name) -or -not $keepOthers", SCRIPT)
        self.assertIn("$keepOthers = $KeepExtras -or -not $slot", SCRIPT)  # #2523: a manual install keeps unrelated plugins

    def test_companions_reach_a_test_slot(self):  # through overlay()
        self.assertIn(r"generated\data would override", SCRIPT)
        self.assertIn("release.companions import overlay", SCRIPT)

    def test_cartographer_is_retired(self):  # #2367: no override, an old copy in the mod folder always moves out
        self.assertNotIn("[string]$Cartographer", SCRIPT)
        self.assertIn('$_.Name -eq "cartographer.dll"', SCRIPT)
        self.assertNotIn("if ($NoCartographer)", SCRIPT)


if __name__ == "__main__":
    unittest.main()

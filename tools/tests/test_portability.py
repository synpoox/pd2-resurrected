"""#2529: the hosted portability scan (toolkit check_public --portability) with this repo's check_public.allow
rejects private machine assumptions in code and config, and the allow file stays exact-file narrow."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import pd2_table  # noqa: E402

ALLOW = ROOT / "check_public.allow"
# "@" stands for the drive colon, so this file does not trip the scan it tests
REJECTED = {   # path -> line: each one fails the scan
    "tools/l_user.py": 'CACHE = r"C@\\Users\\alice\\pd2r"\n',
    "tools/l_drive.ps1": '$out = "F@\\pd2r\\out"\n',
    "tools/l_game.py": 'GAME = r"C@\\Program Files (x86)\\Diablo II Resurrected"\n',
    "tools/l_slot.json": '{"slot": "D@/Games/D2R-slot2"}\n',
    "tools/tests/test_other.py": 'INSTALL = "Q@/PD2"\n',   # test_pipeline.py's fake drive, outside its one allowed file
}
ACCEPTED = {   # config, env and placeholders, documented examples, and the allow file's own exact entries
    "tools/l_env.py": 'GAME = os.environ.get("PD2R_PD2_INSTALL") or args.install\n',
    "tools/l_placeholder.ps1": '$slot = "<drive>:\\Games\\D2R"\n',
    "tools/l_url.py": 'URL = "https://example.com/C:/x"\n',
    "docs/l_example.md": "Set `PD2R_PD2_INSTALL=F@\\Games\\PD2\\ProjectD2` (any drive).\n",
    "tools/tests/test_pipeline.py": 'a = ["--install", "Q@/PD2"]\n',
}


class PortabilityScan(unittest.TestCase):
    def scan(self, files: dict[str, str]) -> str:
        try:
            script = pd2_table.toolkit(ROOT) / "tools" / "check_public.py"
        except ValueError as e:
            self.skipTest(f"no toolkit: {e}")
        if not script.is_file() or "--portability" not in script.read_text("utf-8"):
            self.skipTest("the pinned toolkit has no portability scan")
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        shutil.copy(ALLOW, tmp / ALLOW.name)
        for rel, text in files.items():
            (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            (tmp / rel).write_text(text.replace("@", ":"), "utf-8")
        subprocess.run(["git", "init", "-q", str(tmp)], check=True)
        subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(tmp), "add", "-A"], check=True)
        env = {**os.environ, "D2RAI_PRIVATE_TERMS": str(tmp / "no-terms.txt")}   # generic checks only, as hosted
        r = subprocess.run([sys.executable, str(script), "--root", str(tmp), "--portability", "--no-history"],
                           capture_output=True, text=True, env=env)
        return r.stdout + r.stderr

    def test_each_regression_is_rejected(self):
        out = self.scan(REJECTED)
        for rel in REJECTED:
            self.assertRegex(out, rf"(?m)^{re.escape(rel)}:1: \[(machine|user)-path\]", out)

    def test_config_env_placeholders_and_docs_pass(self):
        out = self.scan(ACCEPTED)
        self.assertIn("check_public: OK", out)

    def test_allow_entries_name_one_file_and_one_pattern(self):
        # binary art entries may glob; anything that runs or configures something is one exact file
        for line in ALLOW.read_text("utf-8").splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            glob, sep, rx = line.partition("::")
            self.assertTrue(sep and rx.strip(), f"no pattern: {line}")
            if not glob.strip().lower().endswith((".dt1", ".dcc", ".png", ".sprite", ".flac")):
                self.assertNotRegex(glob, r"[*?\[]", f"code allow entries name one file: {line}")


if __name__ == "__main__":
    unittest.main()

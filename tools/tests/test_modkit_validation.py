"""#171: modkit validation is mandatory. Invalid data fails the build, valid data passes, a validator crash fails too,
and install, the PR gate and the release never skip or soften it."""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
import pd2_table  # noqa: E402,F401  (puts the toolkit on sys.path)
from modkit.__main__ import _validate  # noqa: E402  (what `modkit build` and `modkit validate` exit with)

# A minimal data guide and base install: monstats NameStr must name a string key.
GUIDE = {"monstats": [{"name": "Id", "type": {"type": "text"}}, {"name": "NameStr", "type": {"type": "string"}}]}
STRINGS = [{"id": 1, "Key": "Zombie"}]


class ValidatorExitCode(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)
        data = self.tmp / "base" / "data"
        guide = data / "global/dataguide/data/files"
        guide.mkdir(parents=True)
        for table, fields in {**GUIDE, "enums": []}.items():
            (guide / f"{table}.js").write_text("var x = " + json.dumps({"fields": fields}) + ";", "utf-8")
        (data / "global/excel/base").mkdir(parents=True)
        (data / "global/excel/base/skillcalc.txt").write_text("code\n", "latin-1")
        (data / "global/excel/monstats.txt").write_text("Id\tNameStr\nzombie\tZombie\n", "latin-1")
        (data / "local/lng/strings").mkdir(parents=True)
        (data / "local/lng/strings/ui.json").write_text(json.dumps(STRINGS), "utf-8")
        self.base = SimpleNamespace(root=self.tmp / "base", fetch=lambda prefixes: self.fail(f"fetched {prefixes}"))
        self.project = self.tmp / "mod"
        self.project.mkdir()
        shutil.copy(ROOT / "mod.json", self.project / "mod.json")  # this mod's own flags and pluginValues

    def build(self, monstats):
        excel = self.project / "out/data/global/excel"
        excel.mkdir(parents=True, exist_ok=True)
        (excel / "monstats.txt").write_text("Id\tNameStr\n" + monstats, "latin-1")

    def test_valid_data_passes(self):
        self.build("zombie\tZombie\n")
        self.assertEqual(_validate(self.base, self.project), 0)

    def test_invalid_data_is_rejected(self):
        self.build("zombie\tZombie\nnobody\tNoSuchKey\n")
        self.assertEqual(_validate(self.base, self.project), 1)
        self.assertIn("NoSuchKey", (self.project / "out/validation.md").read_text("utf-8"))

    def test_validator_crash_is_not_a_pass(self):  # no built tables: it raises, so the CLI exits non-zero
        with self.assertRaises(FileNotFoundError):
            _validate(self.base, self.project)


def step(text, name):
    m = re.search(rf"^      - name: {re.escape(name)}\r?\n(.*?)(?=^      - |\Z)", text, re.M | re.S)
    if not m:
        raise AssertionError(f"no step {name}")
    return m.group(1)


class ValidationIsMandatory(unittest.TestCase):
    workflows = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / ".github/workflows").glob("*.yml")}

    def test_nothing_skips_validation(self):
        for path in [*(ROOT / ".github/workflows").glob("*.yml"), *TOOLS.glob("*.ps1"), *TOOLS.glob("*.py")]:
            self.assertNotIn("--no-validate", path.read_text(encoding="utf-8"), path.name)

    def test_pr_gate_fails_on_validation(self):
        gate = step(self.workflows["gate.yml"], "Modkit validation")
        self.assertIn('py -3 -m modkit build .; if ($LASTEXITCODE) { throw', gate)
        self.assertIn("if: ${{ steps.docs.outputs.docs_only != 'true' }}", gate)
        self.assertNotIn("continue-on-error", gate)

    def test_release_build_fails_on_validation(self):
        release = self.workflows["release.yml"]
        build = step(release, "Companions and build")
        self.assertIn('py -3 -m modkit build .; if ($LASTEXITCODE) { throw', build)
        self.assertNotIn("continue-on-error", build)
        self.assertNotIn("modkit validate", release)  # no separate step that could be softened again


if __name__ == "__main__":
    unittest.main()

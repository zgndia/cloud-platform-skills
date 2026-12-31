"""Unit tests for skill_structure_validator, skill_review_checklist_runner, and stdlib detection."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skills" / "productivity" / "write-a-skill"
VALIDATOR = SKILL_DIR / "scripts" / "skill_structure_validator.py"
CHECKLIST = SKILL_DIR / "scripts" / "skill_review_checklist_runner.py"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import skill_structure_validator  # noqa: E402


def _write_minimal_skill(base: Path, name: str, script_body: str) -> Path:
    folder = base / name
    (folder / "scripts").mkdir(parents=True)
    (folder / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: Test skill.\n---\n\n"
        f"# {name}\n\n"
        "## When to Use This Skill\n\n"
        "**Triggers:** test\n\n"
        "**Route elsewhere:** never\n\n"
        "`scripts/tool.py`\n",
        encoding="utf-8",
    )
    (folder / "scripts" / "tool.py").write_text(script_body, encoding="utf-8")
    return folder


class SkillValidatorTests(unittest.TestCase):
    def test_validator_and_checklist_pass_from_skill_folder(self) -> None:
        r_struct = subprocess.run(
            [sys.executable, str(VALIDATOR), "."],
            cwd=SKILL_DIR,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(r_struct.returncode, 0, r_struct.stdout + r_struct.stderr)

        for target in (".", "SKILL.md"):
            with self.subTest(target=target):
                r_chk = subprocess.run(
                    [sys.executable, str(CHECKLIST), target],
                    cwd=SKILL_DIR,
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(r_chk.returncode, 0, r_chk.stdout + r_chk.stderr)

    def test_stdlib_module_names_accepted_and_third_party_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ok_skill = _write_minimal_skill(
                Path(tmp),
                "ok-stdlib",
                "import argparse\nimport gzip\nimport signal\n",
            )
            self.assertEqual(skill_structure_validator.validate_structure(ok_skill), [])

            bad_skill = _write_minimal_skill(
                Path(tmp),
                "bad-thirdparty",
                "import argparse\nimport requests\n",
            )
            issues = skill_structure_validator.validate_structure(bad_skill)
            self.assertTrue(any("non-stdlib import(s): requests" in i for i in issues), issues)


if __name__ == "__main__":
    unittest.main()

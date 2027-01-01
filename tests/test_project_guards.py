"""Guardas do projeto: a regra "nunca fora do plano", o nome novo e o kit público sem dado pessoal."""
import os
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from omarchy_brain_voice import claude_engine  # noqa: E402


def tracked_files() -> list[Path]:
    if not shutil.which("git") or not (ROOT / ".git").exists():
        raise unittest.SkipTest("sem git ou sem repositório")
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [ROOT / p for p in out.decode().split("\0") if p and (ROOT / p).is_file()]


def text_of(path: Path) -> str | None:
    try:
        return path.read_text()
    except (UnicodeDecodeError, OSError):
        return None


class PlanOnlyTests(unittest.TestCase):
    """Regra inegociável: o claude do motor nunca cobra por token."""

    def test_api_key_and_token_never_reach_claude(self):
        fake = {"ANTHROPIC_API_KEY": "x", "ANTHROPIC_AUTH_TOKEN": "y", "HOME": "/h", "KEEP_ME": "1"}
        with mock.patch.dict(os.environ, fake, clear=True):
            env = claude_engine._clean_env()
        self.assertNotIn("ANTHROPIC_API_KEY", env)
        self.assertNotIn("ANTHROPIC_AUTH_TOKEN", env)
        self.assertEqual(env["KEEP_ME"], "1")

    def test_advisor_stays_off(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(claude_engine._clean_env()["CLAUDE_CODE_DISABLE_ADVISOR_TOOL"], "1")

    def test_example_claude_md_carries_the_plan_rule(self):
        text = (ROOT / "second-brain-kit" / "CLAUDE.example.md").read_text()
        self.assertIn("REGRA INEGOCIÁVEL", text)
        self.assertIn("fora do plano", text)


class RenameTests(unittest.TestCase):
    OLD = re.compile(r"omarchy[-_]voice|OMARCHY_VOICE|Omarchy Voice|omarchy voice")
    # Crédito ao projeto original (licença MIT) e a própria regra de busca.
    ALLOWED_LINE = re.compile(r"wombatoperator/omarchy-voice")

    def test_no_old_name_left(self):
        found = []
        for path in tracked_files():
            rel = path.relative_to(ROOT).as_posix()
            if rel in ("LICENSE", "tests/test_project_guards.py"):
                continue
            text = text_of(path)
            if text is None:
                continue
            for number, line in enumerate(text.splitlines(), 1):
                if self.OLD.search(line) and not self.ALLOWED_LINE.search(line):
                    found.append(f"{rel}:{number}")
        self.assertEqual(found, [], "nome antigo ainda aparece")

    def test_license_keeps_original_credit(self):
        self.assertIn("omarchy-voice contributors", (ROOT / "LICENSE").read_text())

    def test_package_and_command_use_the_new_name(self):
        text = (ROOT / "pyproject.toml").read_text()
        self.assertIn('name = "omarchy-brain-voice"', text)
        self.assertIn('omarchy-brain-voice = "omarchy_brain_voice.cli:main"', text)
        self.assertTrue((ROOT / "src" / "omarchy_brain_voice").is_dir())
        self.assertFalse((ROOT / "src" / "omarchy_voice").exists())

    def test_vision_was_removed(self):
        names = [p.relative_to(ROOT).as_posix() for p in tracked_files()]
        self.assertEqual([n for n in names if "vision" in n.lower()], [])
        self.assertNotIn("omarchy-vision", (ROOT / "pyproject.toml").read_text())


class PublicKitTests(unittest.TestCase):
    """O kit vai para o GitHub: nada de dado pessoal."""

    PERSONAL = re.compile(r"/home/(?!you\b|user\b)[\w-]+/|@(?:gmail|hotmail|outlook|icloud)\.com|sk-ant-\w{10,}")

    def kit_files(self):
        return [p for p in tracked_files() if p.relative_to(ROOT).parts[0] == "second-brain-kit"]

    def test_kit_has_no_personal_data(self):
        found = []
        for path in self.kit_files():
            text = text_of(path)
            if text and self.PERSONAL.search(text):
                found.append(path.relative_to(ROOT).as_posix())
        self.assertEqual(found, [])

    def test_example_uses_a_placeholder_for_the_name(self):
        text = (ROOT / "second-brain-kit" / "CLAUDE.example.md").read_text()
        self.assertIn("<SEU_NOME>", text)

    def test_kit_ships_skills_and_templates(self):
        kit = ROOT / "second-brain-kit"
        skills = {p.parent.name for p in (kit / "skills").glob("*/SKILL.md")}
        self.assertGreaterEqual(
            skills, {"study-brain", "idea-brain", "project-brain", "article-brain", "form-brain"})
        self.assertGreaterEqual(
            skills, {"cli-for-agents", "verify-with-evidence", "rigorous-review",
                     "agent-compatibility", "state-machine"})
        self.assertTrue((kit / "vault-templates" / "study.md").is_file())
        self.assertTrue((kit / "vault-templates" / "application-profile.md").is_file())

    def test_default_voice_skills_exist_in_kit(self):
        from omarchy_brain_voice.config import Config

        kit_skills = {p.parent.name for p in (ROOT / "second-brain-kit" / "skills").glob("*/SKILL.md")}
        missing = [name for name in Config().claude_skills if name not in kit_skills]
        self.assertEqual(missing, [])


if __name__ == "__main__":
    unittest.main()

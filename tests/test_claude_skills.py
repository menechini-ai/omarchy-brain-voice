import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import claude_engine  # noqa: E402


class VaultSkillsTests(unittest.TestCase):
    def test_lists_only_skills_with_a_skill_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "skills" / "ok").mkdir(parents=True)
            (base / "skills" / "ok" / "SKILL.md").write_text("x")
            (base / "skills" / "broken").mkdir()
            with mock.patch.object(claude_engine, "SKILLS_PLUGIN", base):
                self.assertEqual(claude_engine._vault_skills(), ["ok"])

    def test_missing_plugin_means_no_skills(self):
        with mock.patch.object(claude_engine, "SKILLS_PLUGIN", Path("/nonexistent/plugin")):
            self.assertEqual(claude_engine._vault_skills(), [])


if __name__ == "__main__":
    unittest.main()

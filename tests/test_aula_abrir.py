import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import aula  # noqa: E402


class AbrirTests(unittest.TestCase):
    def test_obsidian_is_started_by_the_user_manager_not_as_a_child(self):
        with mock.patch.object(aula.subprocess, "Popen") as popen:
            aula.abrir("/tmp/vault/aulas/2026-12-10-tema.md")
        cmd = popen.call_args.args[0]
        self.assertEqual(cmd[:3], ["systemd-run", "--user", "--collect"])
        self.assertEqual(cmd[-2], "obsidian")
        self.assertTrue(cmd[-1].startswith("obsidian://open?path=%2Ftmp%2Fvault%2Faulas%2F"))
        popen.assert_called_once()

    def test_falls_back_to_obsidian_then_xdg_open(self):
        calls = []

        def popen(cmd, **kw):
            calls.append(cmd[0])
            if cmd[0] != "xdg-open":
                raise FileNotFoundError(cmd[0])

        with mock.patch.object(aula.subprocess, "Popen", side_effect=popen):
            aula.abrir("/tmp/vault/aulas/a.md")
        self.assertEqual(calls, ["systemd-run", "obsidian", "xdg-open"])

    def test_all_launchers_missing_does_not_raise(self):
        with mock.patch.object(aula.subprocess, "Popen", side_effect=FileNotFoundError):
            aula.abrir("/tmp/vault/aulas/a.md")


class SlugTests(unittest.TestCase):
    def test_accents_are_folded_not_dropped(self):
        self.assertEqual(aula._slug("Como as peças se encaixam"), "como-as-pecas-se-encaixam")

    def test_empty_falls_back(self):
        self.assertEqual(aula._slug("???"), "aula")


class TemplateGuardTests(unittest.TestCase):
    def _lesson(self):
        return aula._render({"tema": "Tema", "inicio": 0, "base": True, "bases": ["study/x"], "duvidas": ["d"]})

    def test_rendered_header_matches_declared_keys(self):
        self.assertEqual(aula.header_keys(self._lesson()), list(aula.HEADER_KEYS))

    def test_template_in_vault_is_checked(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp)
            self.assertIn("not found", aula.template_problem(vault))
            (vault / "_templates").mkdir()
            (vault / "_templates" / "lesson.md").write_text(self._lesson())
            self.assertIsNone(aula.template_problem(vault))
            (vault / "_templates" / "lesson.md").write_text("---\nkind: note\n---\n")
            self.assertIn("differs", aula.template_problem(vault))

    def test_no_vault_is_not_a_problem(self):
        self.assertIsNone(aula.template_problem(None))


if __name__ == "__main__":
    unittest.main()


class LessonFileTests(unittest.TestCase):
    def setUp(self):
        import tempfile

        self.tmp = Path(tempfile.mkdtemp())
        self.vault = self.tmp / "vault"
        (self.vault / "lessons").mkdir(parents=True)
        patcher = mock.patch.object(aula, "ESTADO", self.tmp / "a.json")
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("abrir", "_idioma_atual", "_idioma_definir"):
            patcher = mock.patch.object(aula, name, return_value="pt")
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_second_lesson_same_day_and_topic_keeps_the_first_note(self):
        aula.iniciar("Redes", self.vault)
        first = Path(aula.ler()["arquivo"])
        first.write_text("minhas anotações")
        aula.iniciar("Redes", self.vault)
        second = Path(aula.ler()["arquivo"])
        self.assertNotEqual(first, second)
        self.assertTrue(second.name.endswith("-redes-2.md"))
        self.assertEqual(first.read_text(), "minhas anotações")

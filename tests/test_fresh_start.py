"""Ligar a escuta recomeça do zero: sem o contexto do Claude nem o painel da conversa anterior."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import claude_engine as ce, feedback as fb  # noqa: E402
from omarchy_brain_voice.config import Config  # noqa: E402


def engine(**cfg):
    e = object.__new__(ce.ClaudeSession)
    e.config = Config(**cfg)
    e.active = False
    e._cc_session, e._cc_started, e._messages = "abc", True, [{"role": "user", "content": "oi"}]
    e.feedback = mock.Mock()
    return e


class FreshStartTests(unittest.TestCase):
    def test_turning_listening_on_drops_the_previous_conversation(self):
        e = engine()
        with mock.patch.object(ce.aula, "ativa", return_value=False), mock.patch.object(ce.sessao, "ativa", return_value=False):
            e._recomecar()
        self.assertEqual((e._cc_session, e._cc_started, e._messages), ("", False, []))
        e.feedback.clear_conversation.assert_called_once()

    def test_the_option_can_keep_the_conversation(self):
        e = engine(claude_fresh_start=False)
        e._recomecar()
        self.assertEqual((e._cc_session, e._cc_started), ("abc", True))
        e.feedback.clear_conversation.assert_not_called()

    def test_an_open_session_or_lesson_keeps_its_context(self):
        for target in ("aula", "sessao"):
            e = engine()
            with mock.patch.object(ce.aula, "ativa", return_value=target == "aula"), \
                 mock.patch.object(ce.sessao, "ativa", return_value=target == "sessao"):
                e._recomecar()
            self.assertEqual(e._cc_session, "abc", target)
            e.feedback.clear_conversation.assert_not_called()

    def test_set_active_restarts_only_on_off_to_on(self):
        e = engine()
        e._recomecar = mock.Mock()
        e._auto_sessao = mock.Mock()
        e._loop_thread = mock.Mock(is_alive=lambda: True)
        with mock.patch.object(ce.threading, "Thread"):
            e._set_active(True)
            e._set_active(True)  # já ligada: não recomeça de novo
        e._recomecar.assert_called_once()


class ClearConversationTests(unittest.TestCase):
    def test_the_panel_file_ends_up_with_no_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "conversation.json"
            with mock.patch.object(fb, "CONVERSATION_FILE", target):
                f = fb.Feedback.__new__(fb.Feedback)
                f.conversation("user", "olá")
                f.clear_conversation()
                self.assertEqual(__import__("json").loads(target.read_text())["turns"], [])
                f.conversation("user", "novo")
                self.assertEqual([t["text"] for t in __import__("json").loads(target.read_text())["turns"]], ["novo"])


if __name__ == "__main__":
    unittest.main()


class ClearControlTests(unittest.TestCase):
    def test_clear_forces_a_restart_even_when_fresh_start_is_off(self):
        e = engine(claude_fresh_start=False)
        with mock.patch.object(ce.aula, "ativa", return_value=False), mock.patch.object(ce.sessao, "ativa", return_value=False):
            self.assertEqual(e._control("clear"), "ok")
        self.assertEqual((e._cc_session, e._cc_started, e._messages), ("", False, []))
        e.feedback.clear_conversation.assert_called_once()

    def test_clear_is_refused_while_a_session_is_open(self):
        e = engine()
        with mock.patch.object(ce.aula, "ativa", return_value=False), mock.patch.object(ce.sessao, "ativa", return_value=True):
            self.assertTrue(e._control("clear").startswith("busy"))
        self.assertEqual(e._cc_session, "abc")
        e.feedback.clear_conversation.assert_not_called()

    def test_the_cli_accepts_listen_clear(self):
        from omarchy_brain_voice import cli
        self.assertIn("clear", cli.LISTEN_ACTIONS)

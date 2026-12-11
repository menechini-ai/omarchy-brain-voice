"""Answer streaming: the panel shows the answer as it is written and the first sentence is spoken early."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import claude_engine as ce, feedback as fb  # noqa: E402
from omarchy_brain_voice.config import Config  # noqa: E402


def delta(text):
    return {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}}}


START = {"type": "stream_event", "event": {"type": "message_start"}}


class StreamRunnerTests(unittest.TestCase):
    """`_run_stream` against a small script that prints stream-json lines, like `claude -p` does."""

    def run_events(self, lines, timeout=30.0, raw_prefix=""):
        engine = object.__new__(ce.ClaudeSession)
        engine.config = Config(claude_timeout_seconds=timeout)
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "fake.py"
            script.write_text("import sys, time\n" + raw_prefix + "".join(
                f"print({json.dumps(json.dumps(line)) if isinstance(line, dict) else repr(line)}, flush=True)\n" for line in lines))
            seen = []
            with mock.patch.object(ce, "_clean_env", return_value={}):
                out = engine._run_stream([sys.executable, str(script)], Path(tmp), seen.append)
        return out, seen

    def test_text_grows_and_the_result_event_is_returned(self):
        events = [{"type": "system"}, START, delta("Olá, "), delta("mundo."), {"type": "result", "result": "Olá, mundo.", "is_error": False}]
        (data, detail), seen = self.run_events(events)
        self.assertEqual(seen, ["Olá, ", "Olá, mundo."])
        self.assertEqual((data["result"], detail), ("Olá, mundo.", ""))

    def test_a_new_message_after_a_tool_call_restarts_the_text(self):
        events = [START, delta("Vou abrir."), START, delta("Pronto."), {"type": "result", "result": "Pronto."}]
        (data, _), seen = self.run_events(events)
        self.assertEqual(seen, ["Vou abrir.", "Pronto."])
        self.assertEqual(data["result"], "Pronto.")

    def test_garbage_lines_are_ignored(self):
        (data, _), seen = self.run_events(["not json", START, delta("ok."), {"type": "result", "result": "ok."}])
        self.assertEqual((data["result"], seen), ("ok.", ["ok."]))

    def test_no_result_event_reports_what_went_wrong(self):
        (data, detail), _ = self.run_events(["Error: Invalid session ID"])
        self.assertIsNone(data)
        self.assertIn("Invalid session ID", detail)

    def test_a_stalled_process_is_killed_at_the_timeout(self):
        with self.assertRaises(ce.ClaudeUnavailable):
            self.run_events([START], timeout=1.0, raw_prefix="time.sleep(30)\n")


class PanelStreamTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patcher = mock.patch.object(fb, "CONVERSATION_FILE", Path(self.tmp.name) / "conversation.json")
        patcher.start()
        self.addCleanup(patcher.stop)
        fb._CONVERSATION.clear()
        fb._STREAMING = None
        self.feedback = fb.Feedback(Config())

    def turns(self):
        return [(t["role"], t["text"]) for t in fb._CONVERSATION]

    def test_the_answer_grows_in_one_turn_and_the_final_text_replaces_it(self):
        self.feedback.conversation("user", "pergunta")
        self.feedback.conversation_stream("Eu")
        self.feedback.conversation_stream("Eu monitoraria")
        self.assertEqual(self.turns(), [("user", "pergunta"), ("assistant", "Eu monitoraria")])
        self.feedback.conversation("assistant", "Eu monitoraria com Prometheus.")
        self.assertEqual(self.turns(), [("user", "pergunta"), ("assistant", "Eu monitoraria com Prometheus.")])
        self.feedback.conversation("assistant", "Outra resposta.")
        self.assertEqual(len(self.turns()), 3)

    def test_stream_end_drops_a_turn_that_was_never_finalized(self):
        self.feedback.conversation_stream("silêncio")
        self.feedback.stream_end()
        self.assertEqual(self.turns(), [])
        self.feedback.stream_end()  # idempotent

    def test_secrets_are_masked_in_the_partial_text(self):
        self.feedback.conversation_stream("a chave é sk-ant-api03-" + "A" * 40)
        self.assertNotIn("AAAA", self.turns()[0][1])


class EarlySpeechTests(unittest.TestCase):
    def engine(self):
        engine = object.__new__(ce.ClaudeSession)
        engine.config = Config()
        engine.feedback = mock.Mock()
        engine.executor = mock.Mock(pending=None)
        engine.mouth = mock.Mock()
        engine.active = True
        engine._early = None
        engine._stream_shown = 0.0
        engine._silent_turn = False
        return engine

    def test_the_first_whole_sentence_is_spoken_once(self):
        engine = self.engine()
        engine._on_partial("O liveness reinicia o contêiner", True)
        self.assertIsNone(engine._early)  # the sentence is not complete yet
        engine._on_partial("O liveness reinicia o contêiner quando ele trava. O readiness", True)
        engine._early["thread"].join(timeout=5)
        engine.mouth.say.assert_called_once_with("O liveness reinicia o contêiner quando ele trava.")
        engine._on_partial("O liveness reinicia o contêiner quando ele trava. O readiness tira o pod.", True)
        engine.mouth.say.assert_called_once()

    def test_no_early_speech_when_disabled_or_with_english_markers_or_short_text(self):
        for text, flag in (("Frase longa o bastante para falar. Mais", False), ("Say «hello world today». Mais", True),
                           ("Ok. Mais um pouco", True)):
            engine = self.engine()
            engine._on_partial(text, flag)
            self.assertIsNone(engine._early, text)

    def test_the_final_speech_skips_what_was_already_spoken(self):
        engine = self.engine()
        engine._on_partial("O liveness reinicia o contêiner quando ele trava. O readiness", True)
        engine._early["thread"].join(timeout=5)
        engine.mouth.say.reset_mock()
        with mock.patch.object(ce.sessao, "silenciosa", return_value=False):
            engine._speak("O liveness reinicia o contêiner quando ele trava. O readiness tira o pod.")
        engine.mouth.say.assert_called_once_with("O readiness tira o pod.")

    def test_a_different_final_text_is_spoken_in_full(self):
        engine = self.engine()
        engine._on_partial("Vou abrir o terminal para você agora. Um instante", True)
        engine._early["thread"].join(timeout=5)
        engine.mouth.say.reset_mock()
        with mock.patch.object(ce.sessao, "silenciosa", return_value=False):
            engine._speak("Pronto, terminal aberto.")
        engine.mouth.say.assert_called_once_with("Pronto, terminal aberto.")

    def test_silence_markers_are_not_shown(self):
        engine = self.engine()
        engine._on_partial("silêncio", True)
        engine.feedback.conversation_stream.assert_not_called()
        engine._on_partial("silen", True)
        engine.feedback.conversation_stream.assert_not_called()
        engine._on_partial("Uma resposta de verdade.", False)
        engine.feedback.conversation_stream.assert_called_once()


if __name__ == "__main__":
    unittest.main()

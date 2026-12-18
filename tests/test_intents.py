"""Local voice shortcuts: exact phrases that run a desktop tool without a model call."""
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import claude_engine, intents
from omarchy_brain_voice.config import Config
from omarchy_brain_voice.tools import Executor, Result, PendingCall


def run(phrase, config=None):
    available, _ = intents.load(config or Config())
    return intents.match(phrase, available)


class NormalizeTests(unittest.TestCase):
    def test_accents_punctuation_wake_word_and_politeness_are_dropped(self):
        self.assertEqual(intents.normalize("Oma, abre o terminal, por favor!"), "abre o terminal")
        self.assertEqual(intents.normalize("  Pode ABRIR o Navegador. "), "abrir o navegador")
        self.assertEqual(intents.normalize("Vai pra área de trabalho três"), "vai pra area de trabalho tres")

    def test_empty_input(self):
        self.assertEqual(intents.normalize(""), "")
        self.assertEqual(intents.normalize(None), "")


class BuiltinMatchTests(unittest.TestCase):
    def check(self, phrase, tool, **args):
        hit = run(phrase)
        self.assertIsNotNone(hit, phrase)
        intent, call = hit
        self.assertEqual((intent.tool, call), (tool, args), phrase)

    def test_apps(self):
        self.check("abre o terminal", "omarchy_cli", command="launch terminal")
        self.check("Abrir um terminal novo.", "omarchy_cli", command="launch terminal")
        self.check("abre o navegador", "omarchy_cli", command="launch browser")
        self.check("abre o gerenciador de arquivos", "omarchy_cli", command="launch files")

    def test_window_and_workspace(self):
        self.check("fecha a janela", "hypr_dispatch", lua="hl.dsp.window.close()")
        self.check("vai para a área de trabalho 3", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "3" })')
        self.check("vai pra workspace quatro", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "4" })')
        self.check("próxima área de trabalho", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "m+1" })')
        self.check("vai para a próxima área de trabalho", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "m+1" })')
        self.check("área de trabalho anterior", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "m-1" })')
        self.check("volta para a área de trabalho anterior", "hypr_dispatch", lua='hl.dsp.focus({ workspace = "m-1" })')
        self.check("próxima janela", "hypr_dispatch", lua="hl.dsp.window.cycle_next()")
        self.check("janela anterior", "hypr_dispatch", lua="hl.dsp.window.cycle_next({ next = false })")
        self.check("coloca a janela em tela cheia", "hypr_dispatch",
                   lua='hl.dsp.window.fullscreen({ mode = "fullscreen" })')
        self.check("tela cheia", "hypr_dispatch", lua='hl.dsp.window.fullscreen({ mode = "fullscreen" })')
        self.check("maximiza a janela", "hypr_dispatch", lua='hl.dsp.window.fullscreen({ mode = "maximized" })')
        self.check("deixa a janela flutuante", "hypr_dispatch", lua='hl.dsp.window.float({ action = "toggle" })')
        self.check("abre o scratchpad", "hypr_dispatch", lua='hl.dsp.workspace.toggle_special("scratchpad")')

    def test_lock_and_screenshot(self):
        self.check("tranca a tela", "omarchy_cli", command="system lock")
        self.check("bloqueia o computador", "omarchy_cli", command="system lock")
        self.check("tira um print", "omarchy_cli", command="capture screenshot fullscreen save")
        self.check("tira uma captura de tela", "omarchy_cli", command="capture screenshot fullscreen save")
        self.check("captura a tela inteira", "omarchy_cli", command="capture screenshot fullscreen save")

    def test_volume_and_brightness(self):
        self.check("aumenta o volume", "omarchy_cli", command="audio output volume raise")
        self.check("abaixa o som", "omarchy_cli", command="audio output volume lower")
        self.check("silencia o áudio", "omarchy_cli", command="audio output volume mute-toggle")
        self.check("aumenta o brilho", "omarchy_cli", command="brightness display +10%")
        self.check("diminui o brilho", "omarchy_cli", command="brightness display 10%-")


class NearMissTests(unittest.TestCase):
    """A phrase that only contains a shortcut, or asks about it, must go to the model."""

    def test_longer_or_different_sentences_do_not_match(self):
        for phrase in ("abre o terminal e apaga tudo", "como eu abro o terminal", "não fecha a janela",
                       "fecha a janela do navegador", "abre o terminal do servidor de produção",
                       "o que acontece se eu fechar a janela", "sobe o volume e abre o navegador",
                       "abre o terminal para rodar o deploy", "tranca a tela e apaga tudo",
                       "próxima janela do navegador", "maximiza o volume",
                       "próxima área de trabalho nove", "captura a tela e manda por email"):
            self.assertIsNone(run(phrase), phrase)

    def test_bad_workspace_numbers_do_not_match(self):
        for phrase in ("vai para a área de trabalho zero", "vai para a área de trabalho 10",
                       "vai para a área de trabalho banana", "vai para a área de trabalho"):
            self.assertIsNone(run(phrase), phrase)

    def test_microphone_mute_is_not_a_shortcut(self):
        """The daemon listens through the microphone: a mute by voice could not be undone by voice."""
        for phrase in ("muta o microfone", "silencia o microfone", "mute o mic"):
            self.assertIsNone(run(phrase), phrase)

    def test_long_text_is_ignored_without_scanning(self):
        self.assertIsNone(run("abre o terminal " + "x" * 200))
        self.assertIsNone(run(""))


class CustomIntentTests(unittest.TestCase):
    def config(self, *entries):
        return Config(intents_custom=list(entries))

    def test_a_custom_phrase_runs_its_tool_and_wins_over_the_builtin(self):
        entry = {"say": ["abre o terminal", "terminal"], "tool": "omarchy_cli",
                 "args": {"command": "launch terminal tmux"}, "reply": "Terminal com tmux."}
        intent, call = run("terminal", self.config(entry))
        self.assertEqual(call, {"command": "launch terminal tmux"})
        self.assertEqual(intent.reply, "Terminal com tmux.")
        self.assertEqual(run("abre o terminal", self.config(entry))[1], {"command": "launch terminal tmux"})

    def test_only_safe_tools_are_allowed(self):
        for tool in ("run_shell", "type_text", "clipboard", "task_submit", "run_in_terminal", None):
            _, problems = intents.load(self.config({"say": "faz algo", "tool": tool, "args": {"command": "x"}}))
            self.assertTrue(problems, tool)
            self.assertIsNone(run("faz algo", self.config({"say": "faz algo", "tool": tool, "args": {"command": "x"}})))

    def test_malformed_entries_are_reported_and_ignored(self):
        bad = [{"tool": "omarchy_cli", "args": {"command": "x"}},                       # no phrase
               {"say": "oi", "tool": "omarchy_cli", "args": "launch terminal"},          # args not a table
               {"say": "oi", "tool": "omarchy_cli", "args": {"command": 3}},             # non-text value
               {"say": "oi", "tool": "omarchy_cli", "args": {"command": "x"}, "reply": 5},
               {"say": [], "tool": "omarchy_cli", "args": {"command": "x"}},
               "not a table"]
        available, problems = intents.load(self.config(*bad))
        self.assertEqual(len(problems), len(bad))
        self.assertEqual(len(available), len(intents.BUILTIN))

    def test_duplicate_custom_phrases_are_reported_and_the_first_wins(self):
        first = {"say": "abre o spotify", "tool": "omarchy_cli",
                 "args": {"command": "launch spotify"}, "reply": "Spotify."}
        second = {"say": ["Abre o Spotify", "toca música"], "tool": "omarchy_cli",
                  "args": {"command": "launch music"}, "reply": "Música."}
        _, problems = intents.load(self.config(first, second))
        self.assertEqual(len(problems), 1)
        self.assertIn("already used", problems[0])
        self.assertEqual(run("abre o spotify", self.config(first, second))[1], {"command": "launch spotify"})
        self.assertIsNone(run("toca música", self.config(first, second)))

    def test_the_default_config_has_no_custom_entries(self):
        available, problems = intents.load(Config())
        self.assertEqual((len(available), problems), (len(intents.BUILTIN), []))


class ExecutorIntegrationTests(unittest.TestCase):
    """Every built-in must pass the real argument validation and policy gate (dry run)."""

    def test_builtins_are_valid_tool_calls(self):
        executor = Executor(Config(dry_run=True))
        samples = {"terminal": "abre o terminal", "browser": "abre o navegador", "files": "abre os arquivos",
                   "close-window": "fecha a janela", "workspace": "vai para a área de trabalho 2",
                   "next-workspace": "próxima área de trabalho",
                   "prev-workspace": "área de trabalho anterior",
                   "next-window": "próxima janela", "prev-window": "janela anterior",
                   "fullscreen": "coloca a janela em tela cheia", "maximize": "maximiza a janela",
                   "float-window": "deixa a janela flutuante", "scratchpad": "abre o scratchpad",
                   "lock": "tranca a tela", "screenshot": "tira um print",
                   "volume-up": "aumenta o volume", "volume-down": "abaixa o volume",
                   "volume-mute": "muta o volume", "brightness-up": "aumenta o brilho",
                   "brightness-down": "diminui o brilho"}
        self.assertEqual(set(samples), {i.name for i in intents.BUILTIN})
        for name, phrase in samples.items():
            intent, args = run(phrase)
            self.assertEqual(intent.name, name)
            result = executor.call(intent.tool, args)
            self.assertTrue(result.ok, (name, result.output))
            self.assertIn("[dry-run]", result.output)

    def test_the_policy_gate_still_applies_to_a_custom_shortcut(self):
        entry = {"say": "apaga tudo", "tool": "omarchy_cli", "args": {"command": "launch terminal rm -rf /tmp/x"}}
        intent, args = run("apaga tudo", Config(intents_custom=[entry]))
        result = Executor(Config(dry_run=True)).call(intent.tool, args)
        self.assertFalse(result.ok)


class EngineHookTests(unittest.TestCase):
    """`_try_intent` decides whether a heard phrase skips the model."""

    def engine(self, **config):
        engine = object.__new__(claude_engine.ClaudeSession)
        engine.config = Config(intents_enabled=True, **config)
        engine.feedback = mock.Mock()
        engine.executor = mock.Mock()
        engine.executor.pending = None
        engine.executor.call.return_value = Result(True, "done")
        engine.mouth = mock.Mock()
        engine.active = True
        engine._intents = None
        engine._speak = mock.Mock()
        return engine

    def try_intent(self, engine, text, *, session=False, lesson=False, web=None):
        with mock.patch.object(claude_engine.sessao, "ativa", return_value=session), \
                mock.patch.object(claude_engine.aula, "ativa", return_value=lesson), \
                mock.patch.object(claude_engine.aula, "web_pendente", return_value=web):
            return engine._try_intent(text)

    def test_a_matching_phrase_runs_the_tool_and_speaks_the_reply(self):
        engine = self.engine()
        self.assertTrue(self.try_intent(engine, "abre o terminal"))
        engine.executor.call.assert_called_once_with("omarchy_cli", {"command": "launch terminal"})
        engine._speak.assert_called_once_with("Abrindo o terminal.")

    def test_off_by_default(self):
        engine = self.engine()
        engine.config.intents_enabled = False
        self.assertFalse(self.try_intent(engine, "abre o terminal"))
        engine.executor.call.assert_not_called()
        self.assertFalse(Config().intents_enabled)

    def test_never_during_a_session_a_lesson_or_a_pending_question(self):
        for kwargs in ({"session": True}, {"lesson": True}, {"web": "kubernetes"}):
            engine = self.engine()
            self.assertFalse(self.try_intent(engine, "fecha a janela", **kwargs), kwargs)
            engine.executor.call.assert_not_called()
        engine = self.engine()
        engine.executor.pending = PendingCall("omarchy_cli", {}, "x")
        self.assertFalse(self.try_intent(engine, "fecha a janela"))
        engine.executor.call.assert_not_called()

    def test_other_phrases_go_to_the_model(self):
        engine = self.engine()
        self.assertFalse(self.try_intent(engine, "explica o que é um pod"))
        engine.executor.call.assert_not_called()

    def test_a_failure_is_reported_and_a_gated_action_asks_for_confirmation(self):
        engine = self.engine()
        engine.executor.call.return_value = Result(False, "janela não encontrada")
        self.assertTrue(self.try_intent(engine, "fecha a janela"))
        self.assertIn("Não consegui", engine._speak.call_args[0][0])

        engine = self.engine()

        def gated(*_):  # the gate holds the action while the call runs
            engine.executor.pending = PendingCall("hypr_dispatch", {}, "hl.dsp.window.close()")
            return Result(False, "needs confirmation")
        engine.executor.call.side_effect = gated
        self.assertTrue(self.try_intent(engine, "fecha a janela"))
        self.assertIn("confirma", engine._speak.call_args[0][0])
        engine.feedback.state.assert_any_call("confirm", "hl.dsp.window.close()")

    def test_silent_mode_notifies_without_speaking(self):
        engine = self.engine(intents_speak=False)
        self.assertTrue(self.try_intent(engine, "aumenta o volume"))
        engine._speak.assert_not_called()
        engine.feedback.notify.assert_called_once()

    def test_the_run_is_logged(self):
        engine = self.engine()
        self.try_intent(engine, "abre o navegador")
        logged = " ".join(str(c.args[0]) for c in engine.feedback.log.call_args_list)
        self.assertIn("intent  browser", logged)


if __name__ == "__main__":
    unittest.main()

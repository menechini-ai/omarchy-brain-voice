import importlib.machinery
import importlib.util
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))


def load():
    loader = importlib.machinery.SourceFileLoader("speak", str(ROOT / "bin" / "omarchy-brain-voice-speak"))
    spec = importlib.util.spec_from_loader("speak", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


speak = load()


class EdgeHelpersTests(unittest.TestCase):
    def test_rate_maps_speed_to_percent(self):
        self.assertEqual(speak.edge_rate(1.0), "+0%")
        self.assertEqual(speak.edge_rate(1.1), "+10%")
        self.assertEqual(speak.edge_rate(0.8), "-20%")
        self.assertEqual(speak.edge_rate(9), "+100%")
        self.assertEqual(speak.edge_rate(0.1), "-50%")

    def test_limit_cuts_at_sentence_end_and_zero_means_no_limit(self):
        texto = "Frase um completa e longa o bastante. " * 30
        cortado = speak.limit(texto.strip(), 700)
        self.assertLessEqual(len(cortado), 700)
        self.assertTrue(cortado.endswith("."))
        self.assertEqual(speak.limit(texto, 0), texto)
        self.assertEqual(speak.limit(texto.strip(), 3000), texto.strip())

    def test_engine_passes_speak_limit_from_config(self):
        from omarchy_brain_voice.claude_engine import Mouth
        from omarchy_brain_voice.config import Config
        mouth = Mouth(Config(claude_speak_max_chars=1234), mock.Mock())
        self.assertEqual(mouth._env["OMARCHY_TTS_SPEAK_MAX_CHARS"], "1234")
        self.assertEqual(Config().claude_speak_max_chars, 3000)

    def test_first_sentence_is_alone_and_markers_removed(self):
        partes = speak.edge_partes("Olá, tudo bem. Segunda frase. Terceira com «hello» dentro.")
        self.assertEqual(partes[0], "Olá, tudo bem. Segunda frase. Terceira com hello dentro.")
        self.assertNotIn("«", " ".join(partes))
        self.assertEqual(len(partes), 1)

    def test_very_short_first_sentence_is_merged_with_the_next(self):
        partes = speak.edge_partes("Certo. Próximo pedaço: quando usar a Gateway API e quando não usar. " + "Outra frase longa para o resto. " * 20)
        self.assertTrue(partes[0].startswith("Certo. Próximo"))
        self.assertGreaterEqual(len(partes[0]), 80)

    def test_waiting_for_the_next_block_is_not_a_stalled_player(self):
        self.assertFalse(speak.tocador_travado(ultimo=100.0, esperando_sintese=True, agora=130.0))
        self.assertTrue(speak.tocador_travado(ultimo=100.0, esperando_sintese=False, agora=107.0))
        self.assertFalse(speak.tocador_travado(ultimo=100.0, esperando_sintese=False, agora=103.0))

    def test_long_text_is_split_into_bounded_blocks(self):
        texto = " ".join(["Esta é uma frase de tamanho razoável para o teste."] * 40)
        partes = speak.edge_partes(texto)
        self.assertGreater(len(partes), 2)
        self.assertTrue(all(len(p) <= speak.EDGE_BLOCO + 120 for p in partes[1:]))

    def setUp(self):
        speak._edge_pausado_ate = 0.0

    def tearDown(self):
        speak._edge_pausado_ate = 0.0

    @staticmethod
    def fake_sintetizar(falhar_no_bloco=None, log=None):
        """Edge (gerar dado): bloco i devolve ('edge', i), ou levanta OSError no bloco indicado.
        Kokoro (sem gerar): devolve ('kokoro', texto)."""
        def fake(kokoro, partes, speed, minha, gerar=None):
            for i, parte in enumerate(partes):
                if gerar is None:
                    texto = parte[0]  # Kokoro recebe (pedaço, voz, idioma, fator)
                    if log is not None:
                        log.append(texto)
                    yield ("kokoro", texto)
                    continue
                if i == falhar_no_bloco:
                    raise OSError("rede caiu")
                yield ("edge", i)
        return fake

    TEXTO = "Primeira frase. " + " ".join(["Outra frase razoavelmente longa para encher o bloco."] * 20)

    def test_failure_before_first_sound_speaks_everything_in_kokoro(self):
        log = []
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(0, log)):
            out = list(speak.fonte_de_audio(None, self.TEXTO, "pf_dora", 1.0, 1, "edge", "x"))
        self.assertTrue(all(kind == "kokoro" for kind, _ in out))
        self.assertIn("Primeira frase.", " ".join(log))
        self.assertFalse(speak.edge_disponivel())

    def test_failure_midway_kokoro_speaks_only_the_rest(self):
        log = []
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(1, log)):
            out = list(speak.fonte_de_audio(None, self.TEXTO, "pf_dora", 1.0, 1, "edge", "x"))
        self.assertEqual(out[0], ("edge", 0))
        resto = " ".join(log)
        self.assertNotIn("Primeira frase.", resto)
        self.assertIn("Outra frase", resto)
        self.assertFalse(speak.edge_disponivel())

    def test_edge_is_skipped_while_paused_and_returns_after(self):
        log = []
        speak._edge_pausado_ate = speak.time.monotonic() + 60
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(None, log)):
            out = list(speak.fonte_de_audio(None, "Olá. Tudo bem.", "pf_dora", 1.0, 1, "edge", "x"))
        self.assertTrue(out and all(kind == "kokoro" for kind, _ in out))
        speak._edge_pausado_ate = speak.time.monotonic() - 1
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(None)):
            out = list(speak.fonte_de_audio(None, "Olá. Tudo bem.", "pf_dora", 1.0, 1, "edge", "x"))
        self.assertTrue(out and all(kind == "edge" for kind, _ in out))

    def test_missing_edge_binary_pauses_and_falls_back(self):
        # real sintetizar with a stub kokoro: edge_gerar raises OSError, Kokoro answers
        class FakeKokoro:
            def create(self, pedaco, voice, speed, lang):
                return ("kokoro", pedaco)
        with mock.patch.object(speak, "EDGE_BIN", "/nonexistent/edge-tts"):
            out = list(speak.fonte_de_audio(FakeKokoro(), "Olá. Tudo bem.", "pf_dora", 1.0, speak._gen, "edge", "x"))
        self.assertTrue(out and all(item[0] == "kokoro" for item in out))
        self.assertFalse(speak.edge_disponivel())

    def test_info_reports_which_voice_spoke(self):
        info = {}
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(None)):
            list(speak.fonte_de_audio(None, "Olá.", "pf_dora", 1.0, 1, "edge", "x", info))
        self.assertEqual(info["voz"], "edge")
        info = {}
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(0)):
            list(speak.fonte_de_audio(None, "Olá.", "pf_dora", 1.0, 1, "edge", "x", info))
        self.assertEqual(info["voz"], "kokoro")
        self.assertIn("edge falhou", info["motivo"])
        info = {}
        with mock.patch.object(speak, "sintetizar", self.fake_sintetizar(None)):  # em pausa
            list(speak.fonte_de_audio(None, "Olá.", "pf_dora", 1.0, 1, "edge", "x", info))
        self.assertEqual(info, {"voz": "kokoro", "motivo": "edge em pausa"})

    def test_kokoro_engine_never_touches_edge(self):
        with mock.patch.object(speak, "edge_gerar", side_effect=AssertionError("edge called")), \
             mock.patch.object(speak, "sintetizar", lambda *a, **k: iter([("a", 1)])):
            out = list(speak.fonte_de_audio(None, "Olá.", "pf_dora", 1.0, 1, "kokoro", "x"))
        self.assertEqual(out, [("a", 1)])


if __name__ == "__main__":
    unittest.main()


class VoiceWarningTests(unittest.TestCase):
    def cfg(self, **kw):
        from omarchy_brain_voice.config import Config
        return Config(**kw)

    def test_default_setup_has_no_warning(self):
        from omarchy_brain_voice import claude_engine
        with mock.patch.object(claude_engine.Path, "home", return_value=Path(__import__("tempfile").mkdtemp())):
            out = claude_engine.voice_warnings(self.cfg(claude_tts="kokoro"))
        self.assertEqual(out, [])

    def test_portugal_voice_is_flagged(self):
        from omarchy_brain_voice import claude_engine
        out = claude_engine.voice_warnings(self.cfg(claude_tts="edge", claude_edge_voice="pt-PT-RaquelNeural"))
        self.assertTrue(any("must be pt-BR" in p and "pt-PT-RaquelNeural" in p for p in out))

    def test_brazilian_edge_voice_is_accepted(self):
        from omarchy_brain_voice import claude_engine
        out = claude_engine.voice_warnings(self.cfg(claude_tts="edge"))
        self.assertFalse(any("must be pt-BR for edge_voice" in p for p in out))

    def test_unknown_engine_and_non_brazilian_kokoro_voice(self):
        from omarchy_brain_voice import claude_engine
        out = claude_engine.voice_warnings(self.cfg(claude_tts="outro", claude_voice="af_heart"))
        self.assertTrue(any("unknown" in p for p in out))
        self.assertTrue(any("Kokoro fallback" in p for p in out))


class DoctorVoiceSummaryTests(unittest.TestCase):
    def test_summary_names_the_active_voice_and_what_leaves_the_machine(self):
        from omarchy_brain_voice.cli import voice_summary
        from omarchy_brain_voice.config import Config
        edge = voice_summary(Config(claude_tts="edge", claude_speed=1.1))
        self.assertIn("Edge pt-BR-FranciscaNeural", edge)
        self.assertIn("speed 1.1", edge)
        self.assertIn("TEXT goes to Microsoft", edge)
        self.assertIn("fallback", edge)
        kokoro = voice_summary(Config(claude_tts="kokoro"))
        self.assertIn("Kokoro pf_dora", kokoro)
        self.assertIn("stay on this machine", kokoro)
        self.assertNotIn("Microsoft", kokoro)

"""The level file the dock reads, and the doctor's echo-risk warning."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import audio, feedback
from omarchy_brain_voice.config import Config


class LevelFileTests(unittest.TestCase):
    """The orb reads this file 16 times a second; its format is an interface."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "level"
        for name, value in (("LEVEL_FILE", self.path),
                            ("STATE_FILE", Path(self.tmp.name) / "state.json"),
                            ("STATE_DIR", Path(self.tmp.name)),
                            ("RUNTIME_DIR", Path(self.tmp.name))):
            patcher = mock.patch.object(feedback, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.feedback = feedback.Feedback(Config(notify=False))

    def publish(self, mic, voice=0.0):
        self.feedback._level_at = 0.0          # defeat the 20 Hz cap
        self.feedback.level(mic, voice)
        return self.path.read_text()

    def test_both_voices_are_published(self):
        self.assertEqual(self.publish(0.5, 0.25), "0.500 0.250")

    def test_the_microphone_stays_the_first_field(self):
        """parseFloat stops at the space, so a reader written against the old
        single-float format still gets the microphone level and simply never
        learns there is a second channel."""
        self.assertEqual(float(self.publish(0.75, 0.5).split()[0]), 0.75)

    def test_levels_are_clamped_to_the_range_the_orb_expects(self):
        self.assertEqual(self.publish(9.0, -3.0), "1.000 0.000")


class EchoRiskTests(unittest.TestCase):
    """doctor should say this out loud, because working it out from a session
    log took an evening."""

    SCARLETT_MIC = ("alsa_input.usb-Focusrite_Scarlett_Solo_USB_Y73FW"
                    "440536E29-00.HiFi__Mic1__source")
    SCARLETT_OUT = ("alsa_output.usb-Focusrite_Scarlett_Solo_USB_Y73FW"
                    "440536E29-00.HiFi__Line__sink")

    def risk(self, config, sink):
        with mock.patch.object(audio, "default_sink", return_value=sink):
            return audio.echo_risk(config)

    def test_half_duplex_needs_no_warning(self):
        """Nothing to warn about: the microphone is shut while she speaks."""
        self.assertEqual(
            self.risk(Config(device=self.SCARLETT_MIC), self.SCARLETT_OUT), "")

    def test_one_device_for_both_is_called_out(self):
        risk = self.risk(Config(barge_in=True, device=self.SCARLETT_MIC),
                         self.SCARLETT_OUT)
        self.assertIn("same device", risk)
        self.assertIn("barge_in = false", risk)

    def test_a_headset_is_fine(self):
        risk = self.risk(
            Config(barge_in=True, device="alsa_input.usb-Some_Headset-00.mono-chat"),
            "alsa_output.usb-Some_Headset-00.analog-chat")
        self.assertEqual(risk, "")

    def test_an_echo_cancelled_source_is_fine(self):
        risk = self.risk(Config(barge_in=True, device="echo-cancel-source"),
                         self.SCARLETT_OUT)
        self.assertEqual(risk, "")

    def test_separate_devices_still_get_a_gentle_note(self):
        risk = self.risk(Config(barge_in=True, device=self.SCARLETT_MIC),
                         "alsa_output.pci-0000_01_00.1.hdmi-stereo")
        self.assertIn("answering herself", risk)

    def test_nothing_is_claimed_when_the_devices_cannot_be_read(self):
        self.assertEqual(self.risk(Config(barge_in=True, device=""), ""), "")


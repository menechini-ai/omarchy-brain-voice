"""The settings card lists what the panel edits; the mode belongs to the dock only."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import settings


class DockOnlyTests(unittest.TestCase):
    def test_the_mode_is_not_listed_in_the_panel(self):
        keys = [item["key"] for item in settings.describe()["items"]]
        self.assertNotIn("session_mode", keys)
        self.assertIn("tts", keys)

    def test_the_dock_can_still_set_the_mode(self):
        self.assertIn("session_mode", settings.SETTINGS)
        for mode in ("off", "interview", "meet", "training"):
            self.assertEqual(settings._validate("session_mode", mode), mode)
        with self.assertRaises(ValueError):
            settings._validate("session_mode", "banana")


if __name__ == "__main__":
    unittest.main()

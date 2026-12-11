"""Per-turn accounting: the only meter a subscription plan offers.

The `claude` CLI reports `usage`, `num_turns` and `total_cost_usd` on every
`--output-format json` turn. Recording them is what turns "the voice felt
expensive" into a number, and it must never be the reason an answer is lost.

Run with: python3 -m unittest discover -s tests
"""

import json
import os
import stat
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import usage

REPORT = {
    "type": "result",
    "is_error": False,
    "num_turns": 3,
    "duration_ms": 8100,
    "result": "Feito.",
    "usage": {"input_tokens": 1200, "output_tokens": 90,
              "cache_read_input_tokens": 4000, "cache_creation_input_tokens": 0},
    "total_cost_usd": 0.0042,
}


class UsageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        patch = mock.patch.object(usage, "USAGE_FILE", Path(self.tmp.name) / "usage.json")
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_turn_is_counted(self):
        data = usage.record(REPORT, model="claude-haiku-5-5")
        self.assertEqual(data["today"]["turns"], 1)
        self.assertEqual(data["today"]["input"], 1200)
        self.assertEqual(data["today"]["output"], 90)
        self.assertEqual(data["today"]["cache_read"], 4000)
        self.assertAlmostEqual(data["today"]["usd"], 0.0042)
        self.assertEqual(data["last"]["model"], "claude-haiku-5-5")
        self.assertEqual(data["last"]["model_turns"], 3)

    def test_turns_accumulate_across_the_day(self):
        usage.record(REPORT)
        data = usage.record(REPORT)
        self.assertEqual(data["today"]["turns"], 2)
        self.assertEqual(data["today"]["input"], 2400)
        self.assertAlmostEqual(data["today"]["usd"], 0.0084)

    def test_a_new_day_starts_from_zero(self):
        usage.record(REPORT, now=time.mktime((2026, 12, 9, 23, 0, 0, 0, 0, -1)))
        data = usage.record(REPORT, now=time.mktime((2026, 12, 10, 0, 5, 0, 0, 0, -1)))
        self.assertEqual(data["day"], "2026-12-10")
        self.assertEqual(data["today"]["turns"], 1)

    def test_a_corrupt_file_is_not_an_error(self):
        usage.USAGE_FILE.write_text("{not json", encoding="utf-8")
        data = usage.record(REPORT)
        self.assertEqual(data["today"]["turns"], 1)

    def test_a_hand_edited_total_does_not_crash_the_engine(self):
        today = time.strftime("%Y-%m-%d")
        usage.USAGE_FILE.write_text(json.dumps({
            "day": today,
            "today": {"turns": "many", "input": None, "usd": 0.5},
        }), encoding="utf-8")
        data = usage.record(REPORT)
        self.assertEqual(data["today"]["turns"], 1)
        self.assertEqual(data["today"]["input"], 1200)
        self.assertAlmostEqual(data["today"]["usd"], 0.5042)

    def test_a_report_without_usage_is_zero_not_a_crash(self):
        data = usage.record({"is_error": True, "result": "boom"})
        self.assertEqual(data["today"]["turns"], 1)
        self.assertEqual(data["today"]["input"], 0)
        self.assertAlmostEqual(data["today"]["usd"], 0)

    def test_the_file_is_owner_only(self):
        usage.record(REPORT)
        mode = stat.S_IMODE(os.stat(usage.USAGE_FILE).st_mode)
        self.assertEqual(mode, 0o600)

    def test_a_read_only_state_dir_does_not_lose_the_answer(self):
        with mock.patch.object(usage, "_write", side_effect=OSError("read-only")):
            data = usage.record(REPORT)
        self.assertEqual(data["today"]["turns"], 1)

    def test_summary_without_a_file_is_empty(self):
        data = usage.summary()
        self.assertIsNone(data["last"])
        self.assertEqual(data["today"]["turns"], 0)


if __name__ == "__main__":
    unittest.main()

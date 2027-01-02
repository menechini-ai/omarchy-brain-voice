"""Regressões do runner de evals: log completo, restart sem start-limit e chamadas recusadas."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals import run_evals  # noqa: E402


class LiveLogTests(unittest.TestCase):
    def test_answered_reads_the_full_daemon_log(self):
        log = ["antiga"] * 80 + [
            "2027-01-01 20:44:05  heard   'Que horas são?'",
            "2027-01-01 20:44:22  reply   'São 20h44.' (8.8s)",
        ]
        with mock.patch.object(run_evals, "sh", return_value="\n".join(log)) as sh:
            self.assertTrue(run_evals.answered("Que horas são?", 80))
        sh.assert_called_with("omarchy-brain-voice", "log", "-n", "1000000")

    def test_answered_needs_a_reply_after_our_phrase(self):
        log = ["2027-01-01 20:44:05  heard   'Outra fala.'",
               "2027-01-01 20:44:22  reply   'Resposta antiga.' (8.8s)",
               "2027-01-01 20:44:25  heard   'Que horas são?'"]
        with mock.patch.object(run_evals, "sh", return_value="\n".join(log)):
            self.assertFalse(run_evals.answered("Que horas são?", 0))

    def test_tool_calls_ignore_rejected_attempt_and_dedupe_stream(self):
        use_denied = {"type": "tool_use", "id": "u1", "name": "mcp__omarchy__omarchy_cli", "input": {}}
        use_ok = {"type": "tool_use", "id": "u2", "name": "mcp__omarchy__launch_app", "input": {}}
        result_denied = {"type": "tool_result", "tool_use_id": "u1", "is_error": True, "content": "denied"}
        result_ok = {"type": "tool_result", "tool_use_id": "u2", "content": "ok"}
        lines = [
            json.dumps({"message": {"content": [use_denied, use_ok]}}),
            json.dumps({"message": {"content": [result_denied, result_ok]}}),
            json.dumps({"message": {"content": [use_denied, use_ok]}}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "session.jsonl"
            path.write_text("\n".join(lines))
            calls = run_evals.tool_calls(path)
        self.assertEqual([c["name"] for c in calls], ["launch_app"])

    def test_restart_resets_failed_before_restart(self):
        with mock.patch.object(run_evals, "sh") as sh:
            run_evals.restart_service()
        self.assertEqual(sh.call_args_list, [
            mock.call("systemctl", "--user", "reset-failed", "omarchy-brain-voice"),
            mock.call("systemctl", "--user", "restart", "omarchy-brain-voice"),
        ])


if __name__ == "__main__":
    unittest.main()

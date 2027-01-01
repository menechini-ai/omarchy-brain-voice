"""run_plan: a whole form section in one call, verified step by step.

Run with: python3 -m unittest discover -s tests
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from omarchy_brain_voice import page_text
from omarchy_brain_voice.config import Config
from omarchy_brain_voice.tools import (
    PLAN_FIELD_TIMEOUT, PLAN_INPUT_SETTLE, PLAN_MAX_STEPS, Executor, Result,
)

WINDOW = {
    "address": "0x123", "class": "google-chrome", "title": "Form",
    "at": [10, 20], "size": [800, 600], "focusHistoryID": 0,
    "workspace": {"name": "2"},
}
OTHER = dict(WINDOW, address="0x999", title="Terminal")


class PlanTestCase(unittest.TestCase):
    def setUp(self):
        self.ex = Executor(Config())
        self.focused = "0x123"
        self.focus_calls = []
        self.ex._visible_workspaces = lambda: {"2"}
        self.ex._window_geometry = self.geometry
        self.ex._dispatch_lua = self.dispatch
        self.ex._tool_send_shortcut = mock.Mock(return_value=Result(True, "ok"))
        self.ex._tool_type_text = mock.Mock(return_value=Result(True, "typed"))
        self.ex._tool_scroll = mock.Mock(return_value=Result(True, "scrolled"))
        self.ex._tool_click_text = mock.Mock(return_value=Result(True, "clicked"))
        self.ex._read_focused_field = mock.Mock(return_value=Result(True, "value"))
        self.ex._plan_snapshot = mock.Mock(return_value=(b"picture", ""))
        self.ex._ocr_words = mock.Mock(return_value=([], ""))
        self.ex._exact_page_text = mock.Mock(return_value=Result(True, "page text"))
        sleep = mock.patch("omarchy_brain_voice.tools.time.sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def geometry(self, target):
        if target in ("activewindow", "active", "focused", ""):
            chosen = WINDOW if self.focused == "0x123" else OTHER
            return dict(chosen, focusHistoryID=0), ""
        if target == "address:0x123":
            return dict(WINDOW, focusHistoryID=0 if self.focused == "0x123" else 1), ""
        if target == "address:0x999":
            return dict(OTHER, focusHistoryID=0 if self.focused == "0x999" else 1), ""
        return None, f"no window with address {target!r}"

    def dispatch(self, lua):
        self.focus_calls.append(lua)
        if '"address:0x123"' in lua:
            self.focused = "0x123"
        if '"address:0x999"' in lua:
            self.focused = "0x999"
        return Result(True, "ok")

    def plan(self, steps, window="address:0x123"):
        return self.ex.call("run_plan", {"window": window, "steps": steps})


class PlanValidationTests(PlanTestCase):
    def test_bad_plans_are_refused_before_touching_the_desktop(self):
        cases = [
            ("window", {"window": "activewindow", "steps": [{"do": "key", "key": "Tab"}]}),
            ("steps must be", {"window": "address:0x123", "steps": []}),
            ("at most", {"window": "address:0x123",
                         "steps": [{"do": "key", "key": "Tab"}] * (PLAN_MAX_STEPS + 1)}),
            ("do must be", {"window": "address:0x123", "steps": [{"do": "jump"}]}),
            ("unknown field", {"window": "address:0x123",
                               "steps": [{"do": "key", "key": "Tab", "nope": 1}]}),
            ("step 1: key step needs key", {"window": "address:0x123", "steps": [{"do": "key"}]}),
            ("not a key", {"window": "address:0x123",
                           "steps": [{"do": "key", "key": "definitely-not-a-key"}]}),
            ("type step needs text", {"window": "address:0x123", "steps": [{"do": "type"}]}),
            ("type step needs text", {"window": "address:0x123",
                                      "steps": [{"do": "type", "text": ""}]}),
            ("clear must be", {"window": "address:0x123",
                               "steps": [{"do": "type", "text": "x", "clear": "yes"}]}),
            ("wait needs seconds", {"window": "address:0x123",
                                    "steps": [{"do": "wait", "seconds": 100}]}),
            ("wait_text step needs text", {"window": "address:0x123",
                                           "steps": [{"do": "wait_text"}]}),
            ("positive number", {"window": "address:0x123",
                                 "steps": [{"do": "wait_text", "text": "x", "timeout": 0}]}),
            ("direction must be", {"window": "address:0x123",
                                   "steps": [{"do": "scroll", "direction": "sideways"}]}),
            ("amount must be", {"window": "address:0x123",
                                "steps": [{"do": "scroll", "direction": "down", "amount": 0}]}),
            ("click step needs text", {"window": "address:0x123",
                                       "steps": [{"do": "click", "text": ""}]}),
            ("button must be", {"window": "address:0x123",
                                "steps": [{"do": "click", "text": "Enviar", "button": "fourth"}]}),
            ("equals must be", {"window": "address:0x123",
                                "steps": [{"do": "field", "equals": 42}]}),
            ("expect_change must be", {"window": "address:0x123",
                                       "steps": [{"do": "key", "key": "Tab", "expect_change": "yes"}]}),
        ]
        for expected, args in cases:
            with self.subTest(expected=expected, args=args):
                result = self.ex.call("run_plan", args)
                self.assertFalse(result.ok)
                self.assertIn(expected, result.output)
        self.assertEqual(self.focus_calls, [])
        self.ex._tool_send_shortcut.assert_not_called()

    def test_dry_run_validates_without_focusing_or_acting(self):
        self.ex.config.dry_run = True
        result = self.plan([{"do": "key", "key": "Tab"}])
        self.assertTrue(result.ok)
        self.assertIn("[dry-run]", result.output)
        self.assertEqual(self.focus_calls, [])
        self.ex._tool_send_shortcut.assert_not_called()

    def test_dry_run_still_reports_bad_steps(self):
        self.ex.config.dry_run = True
        result = self.plan([{"do": "nope"}])
        self.assertFalse(result.ok)
        self.assertIn("do must be", result.output)


class PlanFocusTests(PlanTestCase):
    def test_the_plan_focuses_the_window_and_confirms_it_before_acting(self):
        self.focused = "0x999"
        self.assertTrue(self.plan([{"do": "key", "key": "Tab"}]).ok)
        self.assertEqual(self.focus_calls,
                         ['hl.dsp.focus({ window = "address:0x123" })'])
        self.ex._tool_send_shortcut.assert_any_call("", "Tab", "address:0x123")

    def test_focus_that_cannot_be_confirmed_stops_the_plan(self):
        self.focused = "0x999"
        self.ex._dispatch_lua = mock.Mock(return_value=Result(True, "ok"))
        result = self.plan([{"do": "key", "key": "Tab"}])
        self.assertFalse(result.ok)
        self.assertIn("plan not started: could not confirm the plan window is active",
                      result.output)
        self.ex._tool_send_shortcut.assert_not_called()

    def test_focus_is_restored_before_every_step(self):
        self.focused = "0x999"
        def shortcut(*args, **kwargs):
            self.focused = "0x999"  # focus slips away (to the terminal, say)
            return Result(True, "ok")
        self.ex._tool_send_shortcut.side_effect = shortcut
        result = self.plan([{"do": "key", "key": "Tab"},
                            {"do": "key", "key": "Return"}])
        self.assertTrue(result.ok)
        # Focus before the first step, and again after it slipped before the second.
        self.assertEqual(len(self.focus_calls), 2)
        self.assertIn("Plan complete", result.output)

    def test_a_window_off_screen_is_refused_before_acting(self):
        self.ex._visible_workspaces = lambda: {"7"}
        result = self.plan([{"do": "key", "key": "Tab"}])
        self.assertFalse(result.ok)
        self.assertIn("not on screen", result.output)
        self.assertEqual(self.focus_calls, [])


class PlanTypingTests(PlanTestCase):
    def run_type(self, text="Pessoa Teste", **extra):
        return self.plan([{"do": "type", "text": text, **extra}])

    def test_browser_type_pastes_exact_text_and_reads_the_field_back(self):
        self.ex._read_focused_field.return_value = Result(True, "Pessoa Teste")
        pasted = []
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: (
                                   pasted.append((text, focused())), paste())):
            result = self.run_type()
        self.assertTrue(result.ok)
        self.assertIn("field verified", result.output)
        self.assertEqual(pasted, [("Pessoa Teste", True)])
        self.ex._tool_send_shortcut.assert_any_call("CTRL", "v", "address:0x123")
        self.ex._read_focused_field.assert_called_once()
        self.assertEqual(self.ex._read_focused_field.call_args.args[0]["address"], "0x123")

    def test_clear_presses_select_all_before_the_paste(self):
        self.ex._read_focused_field.return_value = Result(True, "Pessoa Teste")
        order = []
        self.ex._tool_send_shortcut.side_effect = lambda mods, key, window: (
            order.append((mods, key)), Result(True, "ok"))[1]
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: paste()):
            result = self.run_type(clear=True)
        self.assertTrue(result.ok)
        self.assertEqual(order[:2], [("CTRL", "a"), ("CTRL", "v")])
        self.sleep.assert_any_call(PLAN_INPUT_SETTLE)

    def test_trailing_newline_in_a_textarea_still_verifies(self):
        for expected, actual in (("Fim\n", "Fim\r\n"), ("Fim\n", "Fim\n\n"),
                                 ("Fim", "Fim\r\n")):
            with self.subTest(expected=expected, actual=actual):
                self.ex._read_focused_field.return_value = Result(True, actual)
                with mock.patch.object(page_text, "paste_text",
                                       side_effect=lambda text, paste, focused: paste()):
                    result = self.run_type(expected)
                self.assertTrue(result.ok, result.output)

    def test_field_value_without_the_expected_newline_is_still_a_mismatch(self):
        self.ex._read_focused_field.return_value = Result(True, "Fim")
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: paste()):
            result = self.run_type("Fim\n")
        self.assertFalse(result.ok)
        self.assertIn("field reads 'Fim' instead of 'Fim\\n'", result.output)

    def test_huge_misread_page_text_is_previewed_not_dumped(self):
        self.ex._read_focused_field.return_value = Result(True, "linha\n" * 2000)
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: paste()):
            result = self.run_type("SenhaTeste")
        self.assertFalse(result.ok)
        self.assertLess(len(result.output), 1000)
        self.assertIn("chars)", result.output)

    def test_field_mismatch_stops_the_plan_and_preserves_partial_state(self):
        self.ex._read_focused_field.return_value = Result(True, "Pessoa Test")
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: paste()):
            result = self.plan([
                {"do": "type", "text": "Pessoa Teste"},
                {"do": "key", "key": "Tab"},
            ])
        self.assertFalse(result.ok)
        self.assertIn("Step 1/2 (type 'Pessoa Teste') failed", result.output)
        self.assertIn("instead of 'Pessoa Teste'", result.output)
        self.assertIn("Remaining steps (1) were not run", result.output)
        # The failed step's Ctrl+V ran; the Tab from step 2 did not.
        self.assertNotIn(("", "Tab"), [c.args[:2] for c in self.ex._tool_send_shortcut.call_args_list])

    def test_unreadable_field_is_reported_not_assumed(self):
        self.ex._read_focused_field.return_value = Result(False, "nothing new on clipboard")
        with mock.patch.object(page_text, "paste_text",
                               side_effect=lambda text, paste, focused: paste()):
            result = self.run_type()
        self.assertFalse(result.ok)
        self.assertIn("could not verify the focused field", result.output)
        self.assertIn("nothing new on clipboard", result.output)

    def test_paste_failure_stops_without_retrying_as_keystrokes(self):
        with mock.patch.object(page_text, "paste_text",
                               side_effect=page_text.SelectionError("browser lost focus before paste")):
            result = self.run_type()
        self.assertFalse(result.ok)
        self.assertIn("browser lost focus before paste", result.output)
        self.ex._read_focused_field.assert_not_called()
        self.ex._tool_type_text.assert_not_called()

    def test_non_browser_typing_says_it_was_not_verified(self):
        self.ex._window_geometry = lambda target: (
            (dict(WINDOW, **{"class": "foot"}), "") if target.startswith("address:")
            else (dict(WINDOW, **{"class": "foot"}), ""))
        self.ex._dispatch_lua = lambda lua: Result(True, "ok")
        self.ex._tool_type_text.return_value = Result(True, "typed")
        result = self.run_type("hello")
        self.assertTrue(result.ok)
        self.assertIn("not verified", result.output)
        self.ex._tool_type_text.assert_called_once_with("hello")

    def test_field_step_reads_and_checks_the_exact_value(self):
        self.ex._read_focused_field.return_value = Result(True, "15000")
        ok = self.plan([{"do": "field", "equals": "15000"}])
        self.assertTrue(ok.ok)
        self.assertIn("field holds '15000'", ok.output)
        bad = self.plan([{"do": "field", "equals": "16000"}])
        self.assertFalse(bad.ok)
        self.assertIn("expected '16000'", bad.output)

    def test_read_focused_field_uses_select_copy_and_collapses_the_selection(self):
        self.ex._tool_send_shortcut.side_effect = None
        self.ex._tool_send_shortcut.return_value = Result(True, "ok")
        seen = {}

        def fake_read(select, focused, timeout, primary):
            seen["timeout"] = timeout
            seen["primary"] = primary
            select()
            return "15000"

        with mock.patch.object(page_text, "read_selection", side_effect=fake_read):
            result = Executor._read_focused_field(self.ex, dict(WINDOW, focusHistoryID=0))
        self.assertTrue(result.ok)
        self.assertEqual(result.output, "15000")
        self.assertEqual(seen, {"timeout": PLAN_FIELD_TIMEOUT, "primary": False})
        self.assertEqual([c.args for c in self.ex._tool_send_shortcut.call_args_list],
                         [("CTRL", "a", "address:0x123"),
                          ("CTRL", "c", "address:0x123"),
                          ("", "Right", "address:0x123")])


class PlanCheckTests(PlanTestCase):
    def test_key_step_reports_and_stops_on_failure_after_completed_steps(self):
        self.ex._tool_send_shortcut.side_effect = [Result(True, "ok"),
                                                   Result(False, "unknown key")]
        result = self.plan([{"do": "key", "key": "Tab"},
                            {"do": "key", "key": "Return"}])
        self.assertFalse(result.ok)
        self.assertIn("Step 2/2 (press Return) failed: unknown key", result.output)
        self.assertIn("1. press Tab — ok", result.output)
        self.assertIn("do not repeat the step blindly", result.output)

    def test_expect_change_passes_only_when_the_window_changed(self):
        self.ex._plan_snapshot.side_effect = [(b"before", ""), (b"after", "")]
        result = self.plan([{"do": "key", "key": "space", "expect_change": True}])
        self.assertTrue(result.ok)
        self.assertIn("window changed", result.output)
        self.assertEqual(self.ex._plan_snapshot.call_count, 2)

    def test_expect_change_fails_when_pixels_are_identical(self):
        self.ex._plan_snapshot.side_effect = [(b"same", ""), (b"same", "")]
        result = self.plan([{"do": "key", "key": "space", "expect_change": True}])
        self.assertFalse(result.ok)
        self.assertIn("showed no change", result.output)

    def test_failed_snapshot_before_the_step_does_not_run_the_step(self):
        self.ex._plan_snapshot.return_value = (None, "screen capture produced nothing")
        result = self.plan([{"do": "key", "key": "space", "expect_change": True}])
        self.assertFalse(result.ok)
        self.assertIn("could not capture the window before the step", result.output)
        self.ex._tool_send_shortcut.assert_not_called()

    def test_wait_text_finds_the_phrase_in_the_target_window(self):
        self.ex._ocr_words.return_value = ([
            {"text": "Proxima", "x": 0, "y": 0, "w": 10, "h": 10, "conf": 90},
            {"text": "pagina", "x": 12, "y": 0, "w": 10, "h": 10, "conf": 90},
        ], "")
        result = self.plan([{"do": "wait_text", "text": "Proxima pagina"}])
        self.assertTrue(result.ok)
        self.assertIn("found 'Proxima pagina' on screen", result.output)
        self.ex._ocr_words.assert_called_with("10,20 800x600")

    def test_wait_text_timeout_fails_the_plan(self):
        with mock.patch("omarchy_brain_voice.tools.time.monotonic",
                        side_effect=[0.0, 0.0, 2.0]):
            result = self.ex._plan_wait_text(WINDOW, "Ausente", 1.0)
        self.assertFalse(result.ok)
        self.assertIn("waited 1.0s and 'Ausente' did not appear", result.output)

    def test_page_text_step_returns_the_exact_page_text(self):
        self.ex._exact_page_text.return_value = Result(True, "Pagina 2\nPergunta")
        result = self.plan([{"do": "page_text"}])
        self.assertTrue(result.ok)
        self.assertIn("Pagina 2\nPergunta", result.output)
        self.ex._exact_page_text.assert_called_once_with("address:0x123")

    def test_wait_step_sleeps_and_scroll_and_click_delegate(self):
        self.ex._tool_click_text.reset_mock()
        self.ex._tool_scroll.reset_mock()
        result = self.plan([
            {"do": "wait", "seconds": 0.25},
            {"do": "scroll", "direction": "down", "amount": 2},
            {"do": "click", "text": "Continuar"},
        ])
        self.assertTrue(result.ok)
        self.sleep.assert_any_call(0.25)
        self.ex._tool_scroll.assert_called_once_with("down", 2, "address:0x123")
        self.ex._tool_click_text.assert_called_once_with("Continuar", "left", False)

    def test_report_has_step_numbers_and_completion_line(self):
        result = self.plan([{"do": "key", "key": "Tab"},
                            {"do": "wait", "seconds": 0}])
        self.assertTrue(result.ok)
        self.assertIn("Plan complete in address:0x123 (2 step(s)", result.output)
        self.assertIn("1. press Tab", result.output)
        self.assertIn("2. wait 0s", result.output)

    def test_timeout_default_is_used_in_description(self):
        description = Executor.describe("run_plan", {
            "window": "address:0x123",
            "steps": [{"do": "wait_text", "text": "Olá"}],
        })
        self.assertIn("up to 4.0 seconds", description)


if __name__ == "__main__":
    unittest.main()

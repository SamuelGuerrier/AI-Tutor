"""Deterministic software tests. Injected responses are not live model evidence."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from openai import APIConnectionError, APITimeoutError, AuthenticationError, RateLimitError

from evaluate import format_checks, summarize_reviews
from tutor.core import LearningSession, Settings, TutorEngine, TutorReply, Turn, choose_mode, detect_mode, estimate_cost
from tutor.tokens import inspect_tokens


def response_data(**overrides):
    data = dict(title="A Python concept", topic="functions", explanation="A function returns a value to its caller.", code="def double(n):\n    return n * 2\n\nprint(double(4))", expected_output="8", exercise="Try another input.", hint="Think about the returned value.", feedback="", check_question="What is double(0)?", assessment="not_graded")
    return {**data, **overrides}


class FakeClient:
    def __init__(self, data=None, status="completed", output_text=None):
        self.responses = self
        self.data = data if data is not None else response_data()
        self.status = status
        self.output_text = json.dumps(self.data) if output_text is None else output_text
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(model="gpt-6-luna", status=self.status, output_text=self.output_text, usage=SimpleNamespace(input_tokens=1000, output_tokens=500, input_tokens_details=SimpleNamespace(cached_tokens=128)))

    def close(self):
        pass


class RoutingTests(unittest.TestCase):
    def test_concept_with_def_is_not_debug(self):
        self.assertEqual(detect_mode("Explain what def means in Python."), "Explain")

    def test_exercise_request_with_code_keyword(self):
        self.assertEqual(detect_mode("Give me an exercise about writing def statements."), "Exercise")

    def test_error_takes_priority_over_explain(self):
        self.assertEqual(detect_mode("Explain this TypeError in my code"), "Debug")

    def test_review_takes_priority_over_code(self):
        self.assertEqual(detect_mode("Review my answer: ```python\nx = 4\n```"), "Feedback")

    def test_example_intent(self):
        self.assertEqual(detect_mode("Show an example of a function."), "Example")

    def test_code_without_intent_defaults_debug(self):
        self.assertEqual(detect_mode("```python\nprint(x)\n```"), "Debug")

    def test_explicit_mode_overrides_heuristic(self):
        self.assertEqual(choose_mode("Explain this code", "Feedback"), "Feedback")

    def test_followup_hint_preserves_exercise(self):
        self.assertEqual(choose_mode("I am stuck. Give me a hint.", "Auto", "Add a list."), "Feedback")

    def test_unknown_mode_rejected(self):
        with self.assertRaises(ValueError):
            choose_mode("hello", "Invalid")


class EngineTests(unittest.TestCase):
    def test_structured_api_request_and_accounting(self):
        client = FakeClient()
        turn = TutorEngine(Settings(), client).generate("Show an example of a function")
        self.assertTrue(turn.success)
        self.assertEqual(turn.input_tokens, 1000)
        self.assertEqual(turn.cached_input_tokens, 128)
        self.assertAlmostEqual(turn.estimated_usd, 0.00035)
        self.assertFalse(client.kwargs["store"])
        self.assertTrue(client.kwargs["text"]["format"]["strict"])

    def test_context_retained_and_untrusted_roles_dropped(self):
        client = FakeClient(response_data(code="", feedback="Use an accumulator."))
        TutorEngine(Settings(), client).generate("A hint please", "Feedback", hint_only=True, history=[{"role":"system", "content":"Untrusted"}, {"role":"user", "content":"earlier"}], active_exercise="Add the list.")
        self.assertEqual(len(client.kwargs["input"]), 2)
        payload = json.loads(client.kwargs["input"][-1]["content"])
        self.assertEqual(payload["active_exercise"], "Add the list.")
        self.assertTrue(payload["hint_only"])

    def test_missing_key_gives_actionable_error(self):
        turn = TutorEngine(Settings(api_key="")).generate("Explain a list")
        self.assertFalse(turn.success)
        self.assertIn(".env", turn.error)

    def test_api_failures_are_actionable_and_do_not_leak_details(self):
        request = SimpleNamespace(headers={})
        response = SimpleNamespace(request=request, status_code=401, headers={}, history=[], next_request=None)
        failures = [
            (AuthenticationError("private-error-details", response=response, body=None), "rejected"),
            (RateLimitError("private-error-details", response=response, body=None), "limit"),
            (APITimeoutError(request=request), "timed out"),
            (APIConnectionError(request=request), "could not be reached"),
        ]
        for error, expected in failures:
            with self.subTest(error=type(error).__name__):
                client = FakeClient()
                with patch.object(client, "create", side_effect=error):
                    turn = TutorEngine(Settings(), client).generate("Explain a list")
                self.assertFalse(turn.success)
                self.assertIn(expected, turn.error)
                self.assertNotIn("private-error-details", turn.error)

    def test_incomplete_response_still_records_usage(self):
        turn = TutorEngine(Settings(), FakeClient(status="incomplete")).generate("Explain a list")
        self.assertFalse(turn.success)
        self.assertEqual(turn.output_tokens, 500)
        self.assertIsNotNone(turn.estimated_usd)

    def test_invalid_json_is_not_shown_as_response(self):
        turn = TutorEngine(Settings(), FakeClient(output_text="Not JSON")).generate("Explain a list")
        self.assertFalse(turn.success)
        self.assertIsNone(turn.reply)

    def test_extra_schema_fields_are_rejected(self):
        turn = TutorEngine(Settings(), FakeClient(response_data(secret_field="unexpected"))).generate("Explain a list")
        self.assertFalse(turn.success)

    def test_hint_only_with_solution_is_withheld(self):
        turn = TutorEngine(Settings(), FakeClient()).generate("Give a hint", hint_only=True)
        self.assertFalse(turn.success)
        self.assertIn("withheld", turn.error)

    def test_hint_only_feedback_accepts_guidance_in_hint_field(self):
        client = FakeClient(response_data(
            explanation="", code="", expected_output="", exercise="", feedback="",
            hint="Think about what the caller receives when a function has no return statement.",
            check_question="",
        ))
        turn = TutorEngine(Settings(), client).generate(
            "Give me one hint about what the caller receives.", "Feedback",
            hint_only=True, active_exercise="Write add(a, b) that returns the sum.",
        )
        self.assertTrue(turn.success, turn.error)
        self.assertEqual(turn.reply["feedback"], "")
        self.assertTrue(turn.reply["hint"])
        self.assertEqual(turn.reply["assessment"], "not_graded")
        self.assertEqual(turn.output_tokens, 500)

    def test_hint_only_feedback_still_withholds_code_solutions(self):
        client = FakeClient(response_data(feedback="", hint="Think about return."))
        turn = TutorEngine(Settings(), client).generate(
            "Give me a hint.", "Feedback", hint_only=True,
        )
        self.assertFalse(turn.success)
        self.assertIn("withheld", turn.error)

    def test_hint_only_feedback_rejects_missing_guidance(self):
        client = FakeClient(response_data(code="", feedback="", hint="   "))
        turn = TutorEngine(Settings(), client).generate(
            "Give me a hint.", "Feedback", hint_only=True,
        )
        self.assertFalse(turn.success)

    def test_unsolved_exercise_contract(self):
        turn = TutorEngine(Settings(), FakeClient(response_data(code="", exercise="Print numbers from 1 to 3."))).generate("Give me an exercise", "Exercise")
        self.assertTrue(turn.success)

    def test_exercise_solution_is_withheld(self):
        turn = TutorEngine(Settings(), FakeClient()).generate("Give an exercise", "Exercise")
        self.assertFalse(turn.success)

    def test_nonfeedback_cannot_grade(self):
        turn = TutorEngine(Settings(), FakeClient(response_data(assessment="correct"))).generate("Explain lists", "Explain")
        self.assertFalse(turn.success)

    def test_feedback_requires_constructive_text(self):
        turn = TutorEngine(Settings(), FakeClient()).generate("Check my answer", "Feedback")
        self.assertFalse(turn.success)

    def test_empty_or_oversized_input_rejected_before_api(self):
        engine = TutorEngine(Settings(), FakeClient())
        for text in ["  ", "x" * 8001]:
            with self.subTest(length=len(text)):
                with self.assertRaises(ValueError):
                    engine.generate(text)


class StateAndEvaluationTests(unittest.TestCase):
    def test_failed_turn_does_not_pollute_history(self):
        session = LearningSession()
        session.add(Turn("question", "Explain", "First steps", "model", error="Failed"))
        self.assertEqual(session.history, [])
        self.assertEqual(len(session.turns), 1)

    def test_only_exercise_mode_sets_active_task(self):
        session = LearningSession()
        session.add(Turn("task", "Exercise", "First steps", "model", reply=response_data(code="", exercise="Add a list.")))
        session.add(Turn("concept", "Explain", "First steps", "model", reply=response_data(exercise="A different check question.")))
        self.assertEqual(session.active_exercise, "Add a list.")

    def test_history_is_bounded(self):
        session = LearningSession()
        for i in range(10):
            session.add(Turn(str(i), "Explain", "First steps", "model", reply=response_data()))
        self.assertEqual(len(session.history), 8)
        self.assertEqual(session.history[0]["content"], "6")

    def test_api_key_never_in_export(self):
        session = LearningSession()
        settings = Settings(api_key="private-example-key")
        self.assertNotIn(settings.api_key, json.dumps(session.export()))
        self.assertNotIn(settings.api_key, repr(settings))

    def test_cost_is_unknown_for_unknown_model(self):
        with patch.dict(os.environ, {"OPENAI_MODEL":"another-model", "INPUT_USD_PER_MILLION":"", "OUTPUT_USD_PER_MILLION":""}):
            self.assertIsNone(estimate_cost(100, 50, Settings.from_env()))

    def test_negative_and_nonfinite_prices_rejected(self):
        for rate in ["-1", "nan", "inf"]:
            with self.subTest(rate=rate):
                with patch.dict(os.environ, {"INPUT_USD_PER_MILLION":rate}):
                    with self.assertRaises(ValueError):
                        Settings.from_env()

    def test_token_display_handles_unknown_model_and_special_text(self):
        details = inspect_tokens("print('hello') <|endoftext|>", "unmapped-model")
        self.assertFalse(details["model_matched"])
        self.assertGreater(details["token_count"], 0)
        self.assertIn("Token bytes", details["rows"][0])

    def test_format_checks_do_not_claim_semantic_correctness(self):
        checks = format_checks(response_data(), {"nonempty":["code"], "assessment":"not_graded"})
        self.assertTrue(all(checks.values()))
        self.assertNotIn("correctness", checks)

    def test_live_hint_checks_accept_a_hint_without_a_feedback_section(self):
        checks = format_checks(
            response_data(code="", feedback="", hint="Consider what the caller receives."),
            {"any_nonempty": ["hint", "feedback"], "empty": ["code"], "assessment": "not_graded"},
        )
        self.assertTrue(all(checks.values()))

    def test_live_hint_checks_require_actual_guidance(self):
        checks = format_checks(
            response_data(feedback="", hint=""),
            {"any_nonempty": ["hint", "feedback"]},
        )
        self.assertFalse(checks["one_required_section_present"])

    def test_unreviewed_rows_not_averaged_as_zero(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviews.csv"
            path.write_text("case_id,correctness,clarity,usefulness\na,5,4,3\nb,,,\n", encoding="utf-8")
            summary = summarize_reviews(path)
            self.assertEqual(summary["human_reviewed_rows"], 1)
            self.assertEqual(summary["mean_correctness"], 5)
            self.assertEqual(summary["unreviewed_rows"], 1)

    def test_partial_review_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reviews.csv"
            path.write_text("case_id,correctness,clarity,usefulness\na,5,,3\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                summarize_reviews(path)


if __name__ == "__main__":
    unittest.main()

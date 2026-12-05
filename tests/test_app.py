"""Exercise actual Streamlit UI state with deterministic injected responses."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from tutor.core import LearningSession, Settings, Turn
from test_core import FakeClient, response_data

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def response_turn(prompt="Explain a function", mode="Explain", **overrides):
    return Turn(prompt, mode, "First steps", "test-model", reply=response_data(**overrides), input_tokens=100, output_tokens=50, estimated_usd=0.000035)


def button(app, label):
    return next(item for item in app.button if item.label == label)


class InterfaceTests(unittest.TestCase):
    def test_missing_key_renders_without_crashing_and_disables_chat(self):
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="")):
            app = AppTest.from_file(APP, default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(app.chat_input[0].disabled)
        self.assertTrue(any("API setup needed" in item.value for item in app.warning))

    def test_chat_adds_a_response_and_updates_metrics(self):
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="test-key")):
            with patch("tutor.core.TutorEngine.generate", return_value=response_turn()):
                app = AppTest.from_file(APP, default_timeout=30).run()
                app.chat_input[0].set_value("Explain a function").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.metric[0].value, "1")
        self.assertEqual(len(app.session_state.learning_session.history), 2)
        self.assertEqual(len(app.chat_message), 2)

    def test_exercise_and_feedback_share_the_task(self):
        task = "Write add(a, b) that returns the sum."

        def generate(prompt, mode, level, hint_only, history, active_exercise):
            if mode == "Exercise":
                return response_turn(prompt, mode, code="", exercise=task)
            self.assertEqual(active_exercise, task)
            return response_turn(prompt, mode, exercise="", feedback="Correct: return sends the sum to the caller.", assessment="correct")

        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="test-key")):
            with patch("tutor.core.TutorEngine.generate", side_effect=generate):
                app = AppTest.from_file(APP, default_timeout=30).run()
                next(item for item in app.selectbox if item.label == "Tutoring mode").select("Exercise").run()
                app.chat_input[0].set_value("Create an addition exercise").run()
                next(item for item in app.selectbox if item.label == "Tutoring mode").select("Feedback").run()
                app.chat_input[0].set_value("def add(a, b): return a+b").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state.learning_session.active_exercise, task)
        self.assertEqual(app.metric[1].value, "1 / 1")

    def test_error_is_visible_without_successful_progress(self):
        failure = Turn("Explain a list", "Explain", "First steps", "test-model", error="The API reported a rate or quota limit.")
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="test-key")):
            with patch("tutor.core.TutorEngine.generate", return_value=failure):
                app = AppTest.from_file(APP, default_timeout=30).run()
                app.chat_input[0].set_value("Explain a list").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.metric[0].value, "0")
        self.assertEqual(app.session_state.learning_session.history, [])
        self.assertTrue(any("quota" in item.value for item in app.error))

    def test_hint_only_feedback_displays_hint_and_keeps_active_task(self):
        task = "Write add(a, b) that returns the sum."
        guidance = "Think about what the caller receives when a function has no return statement."
        session = LearningSession(active_exercise=task)
        client = FakeClient(response_data(
            explanation="", code="", expected_output="", exercise="", feedback="",
            hint=guidance, check_question="",
        ))
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="test-key")):
            with patch("tutor.core.OpenAI", return_value=client):
                app = AppTest.from_file(APP, default_timeout=30)
                app.session_state["learning_session"] = session
                app.run()
                next(item for item in app.selectbox if item.label == "Tutoring mode").select("Feedback").run()
                app.toggle[0].set_value(True).run()
                app.chat_input[0].set_value("Give me one hint about what the caller receives.").run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 0)
        self.assertTrue(any(guidance in item.value for item in app.markdown))
        self.assertEqual(app.session_state.learning_session.active_exercise, task)
        self.assertEqual(app.metric[1].value, "0 / 0")
        self.assertTrue(app.session_state.learning_session.turns[-1].hint_only)

    def test_human_review_is_saved_only_after_submit(self):
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="test-key")):
            with patch("tutor.core.TutorEngine.generate", return_value=response_turn()):
                app = AppTest.from_file(APP, default_timeout=30).run()
                app.chat_input[0].set_value("Explain a function").run()
                self.assertEqual(app.session_state.ratings, {})
                app.select_slider[0].set_value(5)
                app.select_slider[1].set_value(4)
                app.select_slider[2].set_value(4)
                button(app, "Save review").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state.ratings[0]["correctness"], 5)
        self.assertEqual(app.session_state.ratings[0]["clarity"], 4)

    def test_new_session_clears_history_exercise_and_reviews(self):
        session = LearningSession()
        session.add(response_turn(mode="Exercise", code="", exercise="Return a sum."))
        with patch("tutor.core.Settings.from_env", return_value=Settings(api_key="")):
            app = AppTest.from_file(APP, default_timeout=30)
            app.session_state["learning_session"] = session
            app.session_state["ratings"] = {0:{"correctness":4,"clarity":4,"usefulness":4,"notes":"Reviewed"}}
            app.run()
            button(app, "Start a new session").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state.learning_session.turns, [])
        self.assertEqual(app.session_state.learning_session.active_exercise, "")
        self.assertEqual(app.session_state.ratings, {})


if __name__ == "__main__":
    unittest.main()

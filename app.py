"""Run with: python -m streamlit run app.py"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from dotenv import load_dotenv
import streamlit as st

from tutor.core import LEVELS, MODES, LearningSession, Settings, TutorEngine, TutorReply
from tutor.tokens import inspect_tokens

load_dotenv(Path(__file__).with_name(".env"), override=False)
st.set_page_config(page_title="PyGuide | Python AI Tutor", page_icon="🐍", layout="wide")

st.markdown("""<style>
.block-container {max-width: 1180px; padding-top: 2.2rem;}
h1 {letter-spacing: -0.045em;}
[data-testid="stSidebar"] {border-right: 1px solid #dce6e2;}
[data-testid="stMetric"] {border: 1px solid #dce6e2; border-radius: 12px; padding: 12px 16px;}
[data-testid="stChatMessage"] {border: 1px solid #e1e9e5; border-radius: 12px;}
.eyebrow {color:#087c66;font-size:0.8rem;font-weight:700;letter-spacing:.13em;}
</style>""", unsafe_allow_html=True)

try:
    settings = Settings.from_env()
except ValueError:
    st.error("The token price settings in .env must be finite, nonnegative numbers. Correct them and restart.")
    st.stop()

if "learning_session" not in st.session_state:
    st.session_state.learning_session = LearningSession()
if "ratings" not in st.session_state:
    st.session_state.ratings = {}
session: LearningSession = st.session_state.learning_session

with st.sidebar:
    st.markdown("## 🐍 PyGuide")
    st.caption("Build understanding, one question at a time.")
    mode = st.selectbox("Tutoring mode", MODES, key="mode")
    level = st.selectbox("Your experience", LEVELS, key="level")
    hint_only = st.toggle("Hint only", value=False, key="hint_only", help="Ask for guidance without a complete solution.")
    st.divider()
    st.caption("MODEL")
    st.write(settings.model)
    if settings.api_key:
        st.success("API key configured")
        st.caption("A successful request will confirm account/model access.")
    else:
        st.warning("API setup needed")
        st.caption("Add OPENAI_API_KEY to the .env file and restart. See START_HERE.md.")
    if st.button("Start a new session", width="stretch"):
        st.session_state.learning_session = LearningSession()
        st.session_state.ratings = {}
        for key in list(st.session_state):
            if key.startswith("rating_") or key in {"selected_turn", "pending_prompt"}:
                del st.session_state[key]
        st.rerun()
    st.caption("A new session clears this conversation, active exercise, and ratings.")
    st.divider()
    st.caption("Student code is read as text. Expected outputs are predictions; the tutor does not execute code.")

st.markdown('<div class="eyebrow">INTRODUCTORY PYTHON · AI TUTOR</div>', unsafe_allow_html=True)
st.title("A little guidance. A lot of learning.")
st.write("Explore a concept, untangle an error, or practice your next Python skill.")

successful = [turn for turn in session.turns if turn.success]
known_costs = [turn.estimated_usd for turn in session.turns if turn.estimated_usd is not None]
graded = [turn for turn in successful if turn.reply["assessment"] in {"correct", "needs_work"}]
correct = sum(turn.reply["assessment"] == "correct" for turn in graded)
metrics = st.columns(3)
metrics[0].metric("Tutoring responses", len(successful))
metrics[1].metric("Answers marked correct by tutor", f"{correct} / {len(graded)}")
metrics[2].metric("Recorded cost estimate", f"${sum(known_costs):.6f}" if known_costs else "—")

learn_tab, tokens_tab, evaluation_tab = st.tabs(["Learn", "Tokens & cost", "Evaluation"])


def submit_prompt(prompt: str) -> None:
    engine = TutorEngine(settings)
    try:
        with st.spinner("Preparing your next step…"):
            turn = engine.generate(prompt, mode, level, hint_only, session.history, session.active_exercise)
        session.add(turn)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.rerun()


with learn_tab:
    if not settings.api_key:
        st.info("The interface and token explorer are ready. Connect your API key to receive live tutoring responses.")
    if session.active_exercise:
        with st.expander("Your active exercise", expanded=True):
            st.write(session.active_exercise)
            st.caption("Choose Feedback to submit an answer. Hint only keeps the current exercise in context.")
    if not session.turns:
        st.subheader("Where would you like to begin?")
        examples = [
            ("Understand a concept", "Explain the difference between a for loop and a while loop."),
            ("See Python in action", "Show an annotated example of a function that doubles a number."),
            ("Untangle an error", "Why does this code fail?\n```python\nfor i in range(3)\n    print(i)\n```"),
            ("Try a short challenge", "Give me an exercise about adding numbers in a list."),
        ]
        cols = st.columns(2)
        for index, (label, example) in enumerate(examples):
            with cols[index % 2]:
                with st.container(border=True):
                    st.markdown(f"**{label}**")
                    st.caption(example.replace("```python", "").replace("```", ""))
                    if st.button("Try this", key=f"starter_{index}", disabled=not settings.api_key):
                        submit_prompt(example)
    for index, turn in enumerate(session.turns):
        with st.chat_message("user"):
            st.markdown(turn.prompt)
        with st.chat_message("assistant"):
            if turn.success:
                st.markdown(TutorReply.model_validate(turn.reply).markdown())
                assessment = turn.reply["assessment"]
                if assessment in {"correct", "needs_work", "needs_context"}:
                    st.caption("Tutor assessment: " + assessment.replace("_", " "))
            else:
                st.error(turn.error)
            token_note = f"{turn.input_tokens} input / {turn.output_tokens} output tokens" if turn.input_tokens is not None else "usage unavailable"
            st.caption(f"{turn.mode} · {turn.level} · {turn.latency_seconds:.2f} s · {token_note}")
    prompt = st.chat_input("Ask a Python question or paste a short code snippet…", max_chars=8000, disabled=not settings.api_key)
    if prompt:
        submit_prompt(prompt)

with tokens_tab:
    st.subheader("See how text becomes tokens")
    st.write("Tokens are pieces of text, such as words, parts of words, punctuation, or whitespace. A token is not the same as a word.")
    sample = st.text_area("Text to tokenize", value="for i in range(3):\n    print(i)", height=110, max_chars=8000, key="token_sample")
    try:
        details = inspect_tokens(sample, settings.model)
        a, b = st.columns(2)
        a.metric("Characters", details["character_count"])
        b.metric("Tokens in this demonstration", details["token_count"])
        if details["model_matched"]:
            st.caption(f"Encoding: {details['encoding']}. This counts the sample text only, without instructions, history, schema, or API formatting.")
        else:
            st.info(f"This tokenizer does not map {settings.model}. The display uses {details['encoding']} for a BPE demonstration; these counts are approximate for the selected model.")
        st.dataframe(details["rows"], hide_index=True, width="stretch")
        st.caption("Up to 200 tokens shown. Byte strings preserve whitespace and partial Unicode characters.")
    except Exception:
        st.warning("Tokenizer data could not be loaded. The first run may need internet access to download the encoding. API usage will still be recorded.")
    st.subheader("Cost of your API requests")
    st.write("The app uses input and output token counts returned by the API, including output reasoning tokens when reported. Local token counts do not set the bill.")
    if settings.input_usd_per_million is not None and settings.output_usd_per_million is not None:
        st.write(f"Configured base rates: ${settings.input_usd_per_million:g} per million input tokens and ${settings.output_usd_per_million:g} per million output tokens.")
        st.code("estimate = (input_tokens × input_rate + output_tokens × output_rate) / 1,000,000", language=None)
    else:
        st.info("Cost is unavailable for this model. Set both price variables in .env using its current official rates.")
    st.caption("Estimate uses base Standard text rates. Cache discounts/write charges, taxes, failed requests without usage, and price changes can affect the actual bill. This is not a spending cap.")
    st.link_button("Check current OpenAI pricing", "https://developers.openai.com/api/docs/pricing")
    if session.turns:
        st.dataframe([{
            "Request": index + 1, "Mode": turn.mode,
            "Input tokens": turn.input_tokens, "Output tokens": turn.output_tokens,
            "Cached input": turn.cached_input_tokens, "Estimate (USD)": turn.estimated_usd,
            "Seconds": turn.latency_seconds, "Status": "Completed" if turn.success else "Error",
        } for index, turn in enumerate(session.turns)], hide_index=True, width="stretch")

with evaluation_tab:
    st.subheader("Evaluate the tutor, not just its formatting")
    st.write("Rate live responses for correctness, clarity, and educational usefulness. A well-formed response can still contain an incorrect explanation.")
    st.caption("Scale: 1 = poor, 3 = adequate, 5 = excellent. Only reviewed responses appear in the ratings export.")
    valid_indices = [index for index, turn in enumerate(session.turns) if turn.success]
    if valid_indices:
        chosen = st.selectbox("Response to review", valid_indices, format_func=lambda i: f"{i + 1}. {session.turns[i].mode}: {session.turns[i].prompt[:65]}", key="selected_turn")
        selected = session.turns[chosen]
        st.markdown(TutorReply.model_validate(selected.reply).markdown())
        with st.form(f"rating_{chosen}"):
            existing = st.session_state.ratings.get(chosen, {})
            columns = st.columns(3)
            values = {}
            for column, dimension in zip(columns, ("Correctness", "Clarity", "Usefulness")):
                values[dimension.lower()] = column.select_slider(dimension, options=[1, 2, 3, 4, 5], value=existing.get(dimension.lower(), 3))
            notes = st.text_area("Evidence and improvements", value=existing.get("notes", ""), help="Mention specific errors, useful explanations, or missing edge cases.")
            if st.form_submit_button("Save review"):
                st.session_state.ratings[chosen] = {**values, "notes": notes}
                st.success("Review saved for this response.")
        reviews = st.session_state.ratings
        if reviews:
            st.write(f"Reviewed responses: {len(reviews)}")
            st.dataframe([{"Response": i + 1, **rating} for i, rating in reviews.items()], hide_index=True)
    else:
        st.info("Complete a live tutoring interaction to begin reviewing. The test prompts and expected behaviors are in evaluation/cases.json.")
    if session.turns:
        exported = {**session.export(), "human_reviews": {str(i + 1): value for i, value in st.session_state.ratings.items()}}
        st.download_button("Download conversation and usage (JSON)", json.dumps(exported, indent=2, ensure_ascii=False), file_name="pyguide_session.json", mime="application/json")
        if st.session_state.ratings:
            stream = io.StringIO()
            writer = csv.DictWriter(stream, fieldnames=["response", "mode", "prompt", "correctness", "clarity", "usefulness", "notes"])
            writer.writeheader()
            for i, rating in st.session_state.ratings.items():
                writer.writerow({"response": i + 1, "mode": session.turns[i].mode, "prompt": session.turns[i].prompt, **rating})
            st.download_button("Download human reviews (CSV)", stream.getvalue(), file_name="pyguide_reviews.csv", mime="text/csv")

st.caption("PyGuide · Introductory Python AI Tutor · Verify important explanations with Python documentation.")

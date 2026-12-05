# PyGuide: AI Tutor for Introductory Python

PyGuide is a Python/Streamlit application that uses an LLM to explain Python
concepts, generate annotated examples, debug short snippets, create exercises,
and give feedback on student answers. It includes tokenization demonstrations,
API usage/cost accounting, session context, hint-only guidance, and human review.

**Author:** Samuel Guerrier

**Repository:** https://github.com/SamuelGuerrier/AI-Tutor

**Validation status:** 44 controlled software/interface checks passed. A recorded
manual pilot contains nine requests, seven delivered responses, and seven saved
author reviews covering all five core modules. One initial billing failure and
one hint-validation failure remain in the record; the hint succeeded after a fix.
The reviews were assisted judgments, so the pilot does not establish general
accuracy or learning gains. See [recorded evidence](docs/evaluation/README.md).

The five-page [project report](docs/AI_Tutor_Project_Report.docx) explains the
design, measured pilot results, validation, and limitations. Follow
[DEMO_GUIDE.md](DEMO_GUIDE.md) when recording the required demonstration video.

## Start

For a Mac walkthrough, read [START_HERE.md](START_HERE.md).

Python 3.11+ is required. On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python configure.py
python -m streamlit run app.py
```

On Windows, activate with `.venv\Scripts\activate` instead. Open
http://localhost:8501 after Streamlit starts. configure.py saves the API key
locally using hidden input; it does not send a request or test billing.

Default model: `gpt-6-luna`. Set OPENAI_MODEL in .env to change it. The selected
model must support the Responses API and structured JSON outputs. For a model
other than the default, configure both price variables; otherwise cost is
reported as unavailable. Pinning a model snapshot, if available, can improve
repeatability of a final evaluation. Account access must be checked in a live run.

## Core tutoring modules

| Module | Select | Behavior |
|---|---|---|
| Concept Explainer | Explain | Plain-language concepts, small examples, and check questions. |
| Code Example Generator | Example | Annotated Python source, explanations, and predicted output. |
| Error Debugger | Debug | Error cause, minimal correction, and explanation. |
| Exercise Creator | Exercise | A clear, unsolved task with requirements and a hint. |
| Feedback Provider | Feedback | Task-specific review and actionable next steps. |

Auto mode uses local intent heuristics. Explicit mode selection overrides them.
The application remembers up to eight recent user/assistant messages and keeps
the last Exercise task separately for follow-up feedback. Start a new session
to clear context. Self-reported learner level and prior conversation guide the
response; this is not a validated model of student mastery.

The structured reply has sections for explanation, code, predicted output,
exercise, hint, feedback, and a check question. Not every section applies to
every mode. Hint only asks for guidance without a complete solution and
withholds responses that include code. Prompt instructions also ask the model
not to reveal solutions in other sections, but that behavior needs human review.

## Architecture and files

| File | Responsibility |
|---|---|
| app.py | Streamlit chat interface, token explorer, usage table, ratings, exports. |
| tutor/core.py | Prompt, intent detection, structured response validation, API requests, session state. |
| tutor/tokens.py | BPE tokenization display and documented fallback encoding. |
| configure.py | Hidden-input local API-key setup. |
| evaluate.py | Live evaluation runner and human-score summarizer. |
| evaluation/cases.json | Thirteen reproducible cases with review criteria. |
| tests/ | Automated logic and UI tests using injected responses. |
| docs/TEST_RESULTS.md | Recorded local software validation, not live model evaluation. |
| docs/evaluation/ | Completed manual-session export, request records, saved reviews, and measured summary. |
| docs/AI_Tutor_Project_Report.docx | Five-page report with measured results and source notes. |
| DEMO_GUIDE.md | Recording sequence with exact test prompts and narration. |
| GITHUB_SETUP.md | Steps for publishing this code to the supplied repository. |

Request flow: the app resolves a mode, supplies level and active-task context,
sends bounded recent history to the API, validates the structured response,
records returned usage, and renders the relevant sections. Successful responses
update history; failed responses remain visible without contaminating context.

## Tokenization and cost analysis

The token explorer displays token IDs and byte pieces using tiktoken. When a
model has no local tokenizer mapping, the display explicitly falls back to
o200k_base as a BPE demonstration. That fallback is an approximation for the
selected model, not an authoritative input-token count.

API-reported input/output tokens supply request accounting. Output usage can
include reasoning tokens. The base text-cost estimate is:

```text
(input_tokens * input_USD_per_million + output_tokens * output_USD_per_million) / 1,000,000
```

The default base Standard rates, checked on December 4, 2026, are $0.10 per
million input tokens and $0.50 per million output tokens for gpt-6-luna.
For an illustrative 1,000-input/500-output request, the estimate is $0.00035.
This example is arithmetic, not a measured run. Cache discounts/write charges,
taxes, account settings, and future pricing changes may alter the invoice. The
display is not a spending cap. Failed/incomplete responses with returned usage
are still counted; transport failures without usage have unknown cost.

Source: https://developers.openai.com/api/docs/models/gpt-6-luna

## Evaluate

The completed manual pilot in docs/evaluation averaged **2.062 seconds** per
accepted response. API-returned usage totaled **10,633 input** and **1,169 output**
tokens across eight requests that returned usage, for a base estimate of
**$0.0016478**. This includes the locally rejected hint. The initial billing
failure returned no usage. All seven accepted responses were rated 5/5 on each
criterion after AI-assistant-guided author review. The sample is small and selected.

To inspect those saved ratings without making new API calls:

```bash
python evaluate.py --summarize docs/evaluation/reviews.csv
```

The separate 13-case batch suite is available for additional evaluation; it was
not run to generate the manual-pilot results above. To run software checks and,
optionally, send a new batch of live API requests:

```bash
python -m unittest discover -s tests -v
python evaluate.py --live
```

The live runner makes up to 13 paid API calls and writes responses.json,
summary.json, and a blank reviews.csv to evaluation/results/RUN. A failing
request stops the run; completed results remain saved. --limit 5 runs only the
first five cases. Each case is independent, with explicit task context where
needed. Use the UI to demonstrate multi-turn exercise feedback.

Automated checks cover response structure, required sections, and expected
assessment labels. These checks do not prove semantic correctness. Read each
response against its case's review criteria and rate:

| Score | Correctness | Clarity | Educational usefulness |
|---|---|---|---|
| 1 | Major error or fails task. | Confusing or contradictory. | Misleads or gives no useful next step. |
| 3 | Mostly right with minor issues. | Understandable with some unexplained terms. | Some useful guidance, limited adaptation. |
| 5 | Meets task, accurate code/reasoning. | Clear and suitable for the learner. | Specific, constructive guidance that supports practice. |

```bash
python evaluate.py --summarize evaluation/results/RUN/reviews.csv
```

The summarizer excludes unreviewed rows and reports how many were reviewed.
Do not describe these assisted author judgments as an objective accuracy benchmark or as
evidence of improved learning. Add observed limitations and concrete examples
to the report. The UI also supports reviews and JSON/CSV downloads.

## Boundaries

The app never executes student or generated code; all expected outputs are
predictions. It has no filesystem, shell, or web tools. Code execution in a
properly isolated service is a possible future enhancement, not an implemented
feature. A structured schema improves consistency without guaranteeing true
statements or appropriate pedagogy. Prompt instructions cannot guarantee full
resistance to role-changing input. Session data stays in Streamlit memory until
reset or restart; export it before closing if you need evidence. Requests send
the current prompt, recent history, and active exercise to the model provider.

## Sources

- OpenAI developer quickstart: https://developers.openai.com/api/docs/quickstart
- Structured outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- Prompt engineering: https://developers.openai.com/api/docs/guides/prompt-engineering
- Default model and rates: https://developers.openai.com/api/docs/models/gpt-6-luna
- tiktoken: https://github.com/openai/tiktoken
- Streamlit app testing: https://docs.streamlit.io/develop/api-reference/app-testing/st.testing.v1.apptest

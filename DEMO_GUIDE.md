# Record the PyGuide demonstration

Suggested duration: approximately 7-9 minutes. The handout does not prescribe a
length. Record real API responses, use a readable browser zoom, and narrate what
you observe. Do not claim a response succeeded before checking it. Keep the API
key and .env file off screen.

## Before recording

1. Complete the API setup and start the app.
2. Open the completed manual results in docs/evaluation and review the report.
3. Keep the seven saved reviews available in the app, or use their saved export.
4. Prepare the GitHub repository and keep its file list open.
5. Keep Your experience on First steps. You can demonstrate the current Learn
   conversation and its real API responses. If you choose to record fresh
   interactions, export the existing session before starting a new one.

## 0:00-0:45 - Introduce the system

Say: "My project is PyGuide, an AI tutor for introductory Python programming.
It uses an LLM through an API. The five modules explain concepts, generate
annotated examples, debug code, create exercises, and provide feedback. The
interface also shows tokenization, usage, cost estimates, and evaluation."

Show the mode selector, experience selector, and Hint only toggle. Explain that
Auto uses intent rules, while explicit modes let the learner choose the task.

## 0:45-1:30 - Concept Explainer

Choose Explain. Paste:

> Explain what a Python variable is and show me a simple example.

Show the explanation and code. The recorded response uses name = "Mia" and
predicts Mia as the printed output. Point out the practice exercise and hint.
Explain whether its vocabulary is appropriate for a beginner.

## 1:30-2:10 - Code Example Generator

Choose Example. Paste:

> Show an annotated function double(number) that returns twice a number. Call it with 4 and print the result.

Show the function, comments, and predicted output of 8. Say: "The application
does not execute this code. The model predicts the output, which I can verify
independently in Python."

## 2:10-3:00 - Error Debugger

Choose Debug. Paste:

````text
Why does this code fail?
```python
for i in range(3)
    print(i)
```
````

The tutor should identify the missing colon and explain the correction. Note
that range(3) produces 0, 1, and 2. If it makes a mistake, discuss that as an
observed limitation instead of hiding it.

## 3:00-3:45 - Exercise Creator

Choose Exercise. Paste:

> Give me this beginner exercise without solving it: write a function add(a, b) that returns the sum. Include examples for add(2, 3) and add(-2, 2).

Verify that a clear task is displayed in Your active exercise and no complete
solution is revealed. It should require returning a value, with results 5 and 0.

## 3:45-5:00 - Feedback Provider and adaptation

Stay in the same session. Choose Feedback and submit the incorrect answer:

````text
Here is my answer. Is it correct?
```python
def add(a, b):
    print(a + b)
```
````

The recorded tutor distinguishes printing from returning and relates its feedback
to the active exercise. Explain that a function without an explicit return value
returns None. Only claim the tutor stated that detail if it appears in the response.

Turn Hint only on and ask:

> I am stuck. Give me one hint about what the caller receives. Do not show the solution.

It should preserve the exercise and guide without a complete implementation.
Turn Hint only off. Submit the corrected answer:

````text
Here is my corrected answer. Please review it.
```python
def add(a, b):
    return a + b
```
````

The tutor should mark it correct and explain why. Describe the progress counter
as "answers marked correct by the tutor," not proven mastery.

## 5:00-6:00 - Tokenization and cost

Open Tokens & cost. Show the token IDs and byte pieces. Explain that tokens can
include parts of words, punctuation, and whitespace. If the fallback notice is
present, read it: the local encoding is a BPE demonstration and may differ from
the model's tokenizer. API-reported usage supplies request accounting.

Show the request usage table and the input/output cost formula. Distinguish an
illustrative cost calculation from recorded usage. Explain that cache treatment
and current billing rates can change the actual invoice.

## 6:00-7:20 - Demonstrate evaluation performance

Open Evaluation and show the seven saved reviews and the export buttons.
Then show docs/evaluation/summary.json and requests.csv. Use these measured facts:

| Measure | Recorded pilot result |
|---|---:|
| Model | gpt-6-luna |
| Recorded requests | 9 |
| Accepted tutoring responses | 7 |
| Failures | 1 billing error and 1 hint-validation rejection |
| Mean time for accepted responses | 2.062 seconds |
| Input tokens with returned usage | 10,633 |
| Output tokens with returned usage | 1,169 |
| Base recorded cost estimate | $0.0016478 |
| Saved reviews | 7 |
| Mean saved correctness, clarity, usefulness | 5/5 each |

Suggested narration: "These are results from one small manual pilot. I entered
the ratings after AI-assistant-guided review, so they are assisted judgments on
selected successful outputs. They are not an independent accuracy benchmark or
a measurement of learning improvement. Both failed attempts remain in the log."

Explain the hint-validation issue: Feedback mode originally required text in its
feedback section even for a hint-only response. Regression tests reproduced the
problem. The updated rule accepts guidance in the hint section; the live retry
succeeded. The code now passes 44 controlled software/interface checks. The raw
rejected response was not retained, so its full content cannot be reviewed.

The 13-case batch runner is prepared for future evaluation and was not run for
this pilot. If recording fresh interactions, label their usage as a new run;
the figures above describe the saved pilot, not an updated session total.

## 7:20-8:15 - Implementation, repository, and close

Show tutor/core.py: role instructions, mode resolution, JSON schema, bounded
history, and API usage extraction. Show the repository file list and README.

Say: "The project implements the five required modules with context-aware
feedback and transparent usage reporting. Main limitations include possible
model errors, heuristic intent routing, and the lack of code execution. Future
work could add isolated execution and a larger evaluation with real learners."

Record with your preferred screen recorder. On a Mac, Shift-Command-5 opens the
screen-recording controls; enable the microphone in Options if narrating live.
Review the recording before submitting it with the final report and GitHub URL.

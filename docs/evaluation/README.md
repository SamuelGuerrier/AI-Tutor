# Recorded manual evaluation

This folder contains the completed manual pilot from December 4, 2026 (America/New_York).
It covers nine recorded requests, seven delivered responses, and seven saved reviews.
The first request failed before API funding, and an initial hint request was rejected
by an overly strict validation rule. The hint request succeeded after that rule was fixed.

- pyguide_session.json: original exported session bytes, including failed attempts and saved ratings.
- summary.json: computed totals, latency summaries, scoring method, and limitations.
- requests.csv: one row for every recorded request, including the two failures.
- reviews.csv: the seven saved author reviews.

The project author entered ratings with AI-assistant guidance. All seven selected
successful responses were rated 5/5 for correctness, clarity, and usefulness.
These are assisted judgments on a small, selected sample, not an independent
accuracy benchmark or evidence of student learning gains. Successful-response
latency excludes the two failures; token/cost totals include the rejected hint
because it returned usage. The initial billing error has unknown token usage.

The separate 13-case suite in evaluation/cases.json is prepared for future
evaluation. It was not run to produce the results in this folder.

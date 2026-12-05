# Software verification results

Checked on December 4, 2026.

```bash
python -m unittest discover -s tests -v
```

**Result: 44 tests passed.** Python 3.12.16.

| Test group | Count | What it covers |
|---|---:|---|
| Core and evaluation helpers | 37 | Routing, explicit modes, context, validation, hint/exercise constraints, API errors, accounting, bounded history, secret-free exports, prices, token fallback, and human-rating summaries. |
| Streamlit interface | 7 | Missing-key state, chat/progress, exercise-to-feedback context, API errors, saved reviews, reset, and hint-only guidance through the actual engine. |

## Hint-only regression

A live manual hint test exposed an overly strict feedback validation rule.
Feedback mode required a nonempty feedback field even when Hint only was enabled
and the model could place the requested guidance in the hint field. The update
accepts either a constructive review or a nonempty hint for that combination.
Regular answer reviews still require feedback, and hint-only responses containing
code are still withheld. The prompt now states the section requirement explicitly.

Before the fix, the core and interface tests that supplied a valid hint with an
empty feedback field both failed. After the fix, all 44 checks passed, including
blank-hint rejection and continued code-solution rejection. The live evaluation
case uses the same hint-or-feedback rule. The live hint retry succeeded after the update; the controlled tests alone do
not establish model teaching quality.

## Live evidence

The student supplied successful initial examples for Explain, Example, Debug,
Exercise, and Feedback. The complete nine-request export and all seven saved reviews are retained in
docs/evaluation. The separate 13-case batch suite was not run. No real API requests were made from the verification workspace.

Run `python evaluate.py --live` locally after API setup. Review each saved model
response before entering correctness, clarity, or usefulness ratings.

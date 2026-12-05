"""Run real model evaluations, or summarize human reviews. No fabricated scores.

  python evaluate.py --live
  python evaluate.py --live --limit 5
  python evaluate.py --summarize evaluation/results/RUN/reviews.csv
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean

from dotenv import load_dotenv

from tutor.core import Settings, TutorEngine

ROOT = Path(__file__).resolve().parent


def format_checks(reply: dict | None, checks: dict) -> dict[str, bool]:
    if reply is None:
        return {"response_received": False}
    result = {"response_received": True}
    for name in checks.get("nonempty", []):
        result[f"{name}_present"] = bool(reply.get(name, "").strip())
    if checks.get("any_nonempty"):
        result["one_required_section_present"] = any(
            reply.get(name, "").strip() for name in checks["any_nonempty"]
        )
    for name in checks.get("empty", []):
        result[f"{name}_empty"] = not reply.get(name, "").strip()
    if "assessment" in checks:
        result["expected_assessment_label"] = reply.get("assessment") == checks["assessment"]
    return result


def summarize_reviews(path: Path) -> dict:
    with path.open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    reviewed = []
    for row in rows:
        values = [row.get(name, "").strip() for name in ("correctness", "clarity", "usefulness")]
        if not any(values):
            continue
        if not all(value.isdigit() and 1 <= int(value) <= 5 for value in values):
            raise ValueError(f"Enter all three ratings as integers 1-5 for case {row.get('case_id', row.get('response', '?'))}.")
        reviewed.append([int(value) for value in values])
    return {
        "total_rows": len(rows), "human_reviewed_rows": len(reviewed),
        "unreviewed_rows": len(rows) - len(reviewed),
        "mean_correctness": round(mean(row[0] for row in reviewed), 2) if reviewed else None,
        "mean_clarity": round(mean(row[1] for row in reviewed), 2) if reviewed else None,
        "mean_usefulness": round(mean(row[2] for row in reviewed), 2) if reviewed else None,
        "note": "Human ratings; unreviewed responses are excluded from averages. This does not measure learning gains.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--live", action="store_true", help="Send real API requests; API charges apply.")
    actions.add_argument("--summarize", type=Path, metavar="REVIEWS_CSV", help="Summarize completed human ratings without calling the API.")
    parser.add_argument("--limit", type=int, default=13, help="Maximum number of live cases (1-13).")
    args = parser.parse_args()
    if args.summarize:
        try:
            print(json.dumps(summarize_reviews(args.summarize), indent=2))
            return 0
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    if not 1 <= args.limit <= 13:
        parser.error("--limit must be between 1 and 13.")
    load_dotenv(ROOT / ".env", override=False)
    try:
        settings = Settings.from_env()
    except ValueError:
        parser.error("Correct the token-price variables in .env; use finite, nonnegative numbers.")
    if not settings.api_key:
        parser.error("Add OPENAI_API_KEY to your local .env file first. No requests were sent.")
    cases = json.loads((ROOT / "evaluation" / "cases.json").read_text())[:args.limit]
    run_name = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "evaluation" / "results" / run_name
    output.mkdir(parents=True)
    engine = TutorEngine(settings)
    records = []
    print(f"Running {len(cases)} real API cases with {settings.model}. Charges apply.")
    for case in cases:
        turn = engine.generate(case["prompt"], mode=case["mode"], hint_only=case["hint_only"], active_exercise=case["active_exercise"])
        checks = format_checks(turn.reply, case["checks"])
        records.append({"case_id": case["id"], "active_exercise": case["active_exercise"], "review_criteria": case["review_criteria"], "format_checks": checks, **turn.export()})
        (output / "responses.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{case['id']}: {'response received' if turn.success else 'ERROR'}")
        if not turn.success:
            print(turn.error)
            print("Stopped to avoid repeated failing requests. Completed responses remain saved.")
            break
    complete = [record for record in records if record["reply"] is not None]
    summary = {
        "model": settings.model, "started_at_utc": run_name,
        "planned_cases": len(cases), "attempted_cases": len(records), "responses_received": len(complete),
        "cases_with_all_format_checks": sum(all(record["format_checks"].values()) for record in records),
        "mean_latency_seconds": round(mean(record["latency_seconds"] for record in records), 3) if records else None,
        "recorded_input_tokens": sum(record["input_tokens"] or 0 for record in records),
        "recorded_output_tokens": sum(record["output_tokens"] or 0 for record in records),
        "recorded_base_cost_estimate_usd": sum(record["estimated_usd"] or 0 for record in records) if any(record["estimated_usd"] is not None for record in records) else None,
        "human_reviewed_cases": 0,
        "note": "Format and expected-label checks are limited automated proxies. Human review is required for correctness, clarity, and educational usefulness.",
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (output / "reviews.csv").open("w", newline="", encoding="utf-8") as target:
        writer = csv.DictWriter(target, fieldnames=["case_id", "correctness", "clarity", "usefulness", "notes", "review_criteria"])
        writer.writeheader()
        for record in complete:
            writer.writerow({"case_id": record["case_id"], "review_criteria": record["review_criteria"]})
    print(f"Results: {output.relative_to(ROOT)}")
    print("Read responses.json and fill reviews.csv, then use --summarize on that CSV.")
    return 0 if len(complete) == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())

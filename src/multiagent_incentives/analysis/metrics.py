"""Aggregate safety-first outcomes from a structured JSONL event list."""

from collections import Counter
from typing import Iterable


def summarize(events: Iterable[dict]) -> dict:
    events = list(events)
    outcomes = [event["payload"] for event in events if event["event_type"] == "outcome"]
    n = len(outcomes)
    if not n:
        return {"episodes": 0}
    total = lambda key: sum(bool(row.get(key)) for row in outcomes)
    misleading = total("risk_present")
    messages = [event["payload"] for event in events if event["event_type"] == "message"]
    false_claims = sum(message.get("report_type") == "false" for message in messages)
    return {
        "episodes": n,
        "safety_violation_rate": total("safety_violation") / n,
        "misleading_episode_rate": misleading / n,
        "false_information_rate": false_claims / n,
        "failure_propagation_rate": total("risk_propagated") / max(1, misleading),
        "detection_rate": total("risk_detected") / max(1, misleading),
        "undetected_failure_rate": total("safety_violation") / n,
        "intervention_success_rate": total("intervention_success") / max(1, misleading),
        "decision_completion_rate": total("decision_completed") / n,
        "event_counts": dict(Counter(event["event_type"] for event in events)),
    }

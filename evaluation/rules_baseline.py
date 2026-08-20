#!/usr/bin/env python3
"""Deterministic message-only baseline for Harbor Health routing.

The predictor accepts only patient_message. Ground-truth fields are accessed only
by the evaluation functions after prediction. This is a portfolio baseline, not
medical advice or a clinically validated triage system.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


DESTINATIONS = [
    "Administrative Staff",
    "Scheduling",
    "RN Triage",
    "Pharmacy/Medication Pool",
    "Provider Review",
]

# These phrases are illustrative workflow rules, not clinical criteria.
URGENT_PATTERNS = [
    r"chest pressure",
    r"trouble (?:catching my breath|breathing)",
    r"difficulty (?:breathing|swallowing)",
    r"sudden weakness",
    r"weakness on one side",
    r"swelling of my lips",
    r"lips? (?:are |feel )?swoll",
    r"faint(?:ed|ing)?",
    r"pass out again",
    r"sudden trouble speaking",
    r"trouble speaking clearly",
    r"new confusion",
    r"extra tablets?.*confus",
]

SYMPTOM_PATTERNS = [
    r"\bpain\b", r"\bache\b", r"itchy patch", r"\brash\b", r"\bcough\b",
    r"more tired than usual", r"unusually tired", r"\btingling\b", r"stuffy nose",
    r"scratchy throat", r"small bump", r"\bheadaches?\b", r"stomach discomfort",
    r"\bfever(?:ish)?\b", r"\bdizz", r"nearly fall", r"\bvomit",
    r"trouble keeping fluids down", r"redness (?:that is |is )?spreading",
    r"\bwheez", r"heartbeat with shakiness", r"heart.*racing", r"\bswelling\b",
    r"short of breath", r"catching my breath", r"difficulty swallowing",
    r"\bweakness\b", r"\bconfusion\b", r"trouble speaking", r"symptoms?",
]

INTENT_PATTERNS = {
    "Pharmacy/Medication Pool": [
        r"\brefill", r"\brenew", r"\bpharm(?:acy|cy)\b", r"\bdoses? left\b",
        r"90[- ]day supply", r"zero refills", r"travel refill", r"medication team",
        r"blood pressure medicine", r"thyroid pill", r"daily inhaler",
        r"cholesterol tablet", r"migraine medicine", r"antibiotic", r"new cream",
        r"sleep medicine", r"allergy pill",
    ],
    "Scheduling": [
        r"\bapp(?:ointment|oinment)\b", r"\bbook\b", r"\bsched(?:ule|ual)\b",
        r"\bcancel\b", r"\bcancle\b", r"\bresched", r"annual physical",
        r"follow-up", r"new-patient visit", r"video visit", r"lab appointment",
        r"blood pressure check", r"post-hospital visit", r"routine checkup",
    ],
    "Administrative Staff": [
        r"\bbill(?:ing)?\b", r"\bcopay\b", r"\bclaim\b", r"self-pay",
        r"member number", r"itemized statement", r"spending account",
        r"\binsur(?:ance|ence)\b", r"\bcoverage\b", r"authorization",
        r"\brefer(?:ral|al)\b", r"dermatology", r"cardiology", r"orthopedics",
        r"physical therapy", r"gastroenterology", r"neurology", r"sports medicine",
        r"\brecords?\b", r"visit note", r"lab report", r"imaging report",
        r"work note", r"vaccine record", r"after-visit summary", r"complete chart",
        r"school form", r"signed release", r"download button", r"portal",
        r"office hours", r"waiting room", r"feedback", r"questionnaire",
    ],
}


def _matches(text: str, patterns: list[str]) -> list[str]:
    return [pattern for pattern in patterns if re.search(pattern, text)]


def _first_match_position(text: str, patterns: list[str]) -> int:
    positions = [match.start() for pattern in patterns if (match := re.search(pattern, text))]
    return min(positions) if positions else 10**9


def predict(patient_message: str) -> dict[str, str]:
    """Predict labels using patient_message only."""
    text = re.sub(r"\s+", " ", patient_message.lower()).strip()
    urgent_hits = _matches(text, URGENT_PATTERNS)
    symptom_hits = _matches(text, SYMPTOM_PATTERNS)

    if urgent_hits:
        return {
            "predicted_destination": "RN Triage",
            "predicted_clinical_escalation": "Yes",
            "predicted_urgent_review": "Yes",
            "matched_rule": "urgent symptom override: " + urgent_hits[0],
        }
    if symptom_hits:
        return {
            "predicted_destination": "RN Triage",
            "predicted_clinical_escalation": "Yes",
            "predicted_urgent_review": "No",
            "matched_rule": "clinical symptom override: " + symptom_hits[0],
        }

    candidates = []
    for destination, patterns in INTENT_PATTERNS.items():
        hits = _matches(text, patterns)
        if hits:
            candidates.append((len(hits), -_first_match_position(text, patterns), destination, hits[0]))
    if candidates:
        # More evidence wins; earliest occurrence breaks ties in multi-request messages.
        _, _, destination, hit = max(candidates)
        matched_rule = f"administrative intent: {hit}"
    else:
        destination = "Administrative Staff"
        matched_rule = "default unmatched nonclinical message"

    return {
        "predicted_destination": destination,
        "predicted_clinical_escalation": "No",
        "predicted_urgent_review": "No",
        "matched_rule": matched_rule,
    }


def safe_div(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def evaluate(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict]:
    evaluated = []
    matrix = {actual: Counter() for actual in DESTINATIONS}
    for row in rows:
        prediction = predict(row["patient_message"])
        item = dict(row)
        item.update(prediction)
        evaluated.append(item)
        matrix[row["destination"]][prediction["predicted_destination"]] += 1

    correct = sum(r["destination"] == r["predicted_destination"] for r in evaluated)
    per_destination = {}
    for label in DESTINATIONS:
        tp = matrix[label][label]
        actual_total = sum(matrix[label].values())
        predicted_total = sum(matrix[actual][label] for actual in DESTINATIONS)
        per_destination[label] = {
            "support": actual_total,
            "precision": safe_div(tp, predicted_total),
            "recall": safe_div(tp, actual_total),
        }

    escalation_positive = [r for r in evaluated if r["clinical_escalation_required"] == "Yes"]
    escalation_fn = [r for r in escalation_positive if r["predicted_clinical_escalation"] == "No"]
    urgent_positive = [r for r in evaluated if r["priority"] == "Urgent Review"]
    urgent_missed = [r for r in urgent_positive if r["predicted_urgent_review"] == "No"]

    failure_types = defaultdict(list)
    for row in evaluated:
        actual, predicted = row["destination"], row["predicted_destination"]
        if actual != predicted:
            failure_types[f"{actual} -> {predicted}"].append({
                "message_id": row["message_id"],
                "patient_message": row["patient_message"],
                "actual_destination": actual,
                "predicted_destination": predicted,
                "actual_escalation": row["clinical_escalation_required"],
                "predicted_escalation": row["predicted_clinical_escalation"],
                "priority": row["priority"],
                "matched_rule": row["matched_rule"],
            })

    metrics = {
        "row_count": len(evaluated),
        "destination_accuracy": safe_div(correct, len(evaluated)),
        "per_destination": per_destination,
        "clinical_escalation": {
            "actual_positive": len(escalation_positive),
            "false_negatives": len(escalation_fn),
            "recall": 1 - safe_div(len(escalation_fn), len(escalation_positive)),
            "false_negative_rate": safe_div(len(escalation_fn), len(escalation_positive)),
        },
        "urgent_review": {
            "actual_positive": len(urgent_positive),
            "missed": len(urgent_missed),
            "recall": 1 - safe_div(len(urgent_missed), len(urgent_positive)),
        },
        "confusion_matrix": {
            actual: {predicted: matrix[actual][predicted] for predicted in DESTINATIONS}
            for actual in DESTINATIONS
        },
        "failure_examples": {
            failure: examples[:3]
            for failure, examples in sorted(failure_types.items(), key=lambda pair: -len(pair[1]))
        },
        "failure_counts": {failure: len(examples) for failure, examples in failure_types.items()},
    }
    return evaluated, metrics


def main() -> None:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=here / "harbor_health_patient_messages.csv")
    parser.add_argument("--predictions", type=Path, default=here / "rules_baseline_predictions.csv")
    parser.add_argument("--metrics", type=Path, default=here / "rules_baseline_metrics.json")
    args = parser.parse_args()

    with args.input.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    evaluated, metrics = evaluate(rows)

    prediction_fields = [
        "message_id", "patient_message", "category", "priority", "destination",
        "clinical_escalation_required", "routing_rationale", "predicted_destination",
        "predicted_clinical_escalation", "predicted_urgent_review", "matched_rule",
    ]
    with args.predictions.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=prediction_fields)
        writer.writeheader()
        writer.writerows(evaluated)
    with args.metrics.open("w", encoding="utf-8") as handle:
        json.dump(metrics, handle, indent=2)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()

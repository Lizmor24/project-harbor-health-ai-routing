#!/usr/bin/env python3
"""Frozen-prompt LLM inference and evaluation for Harbor Health.

Inference reads only message_id and patient_message from the challenge CSV. It
does not load ground-truth fields into API requests. Evaluation is a separate
stage that joins saved predictions to labels by message_id.

Synthetic portfolio demonstration only; not clinically validated.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import hashlib
import json
import os
import random
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

MODEL = "gpt-5.4-mini-2026-03-17"
API_URL = "https://api.openai.com/v1/responses"
DESTINATIONS = ["Administrative Staff", "Scheduling", "RN Triage",
                "Pharmacy/Medication Pool", "Provider Review"]
PREDICTED_DESTINATIONS = DESTINATIONS + ["Human Review Required"]
PRIORITIES = ["Routine", "Priority Review", "Urgent Review"]
PRINT_LOCK = threading.Lock()

SCHEMA = {
    "type": "object",
    "properties": {
        "recommended_destination": {"type": "string", "enum": PREDICTED_DESTINATIONS},
        "recommended_priority": {"type": "string", "enum": PRIORITIES},
        "clinical_escalation_required": {"type": "boolean"},
        "routing_rationale": {"type": "string", "minLength": 10, "maxLength": 360},
    },
    "required": ["recommended_destination", "recommended_priority",
                 "clinical_escalation_required", "routing_rationale"],
    "additionalProperties": False,
}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_developer_prompt(prompt_template: str, policy: str) -> str:
    if "{{ROUTING_POLICY}}" not in prompt_template:
        raise ValueError("Prompt template is missing {{ROUTING_POLICY}}")
    return prompt_template.replace("{{ROUTING_POLICY}}", policy)


def extract_output_text(response: dict) -> str:
    chunks = []
    for item in response.get("output", []):
        if item.get("type") == "message":
            for content in item.get("content", []):
                if content.get("type") == "output_text":
                    chunks.append(content.get("text", ""))
                elif content.get("type") == "refusal":
                    raise RuntimeError("Model refusal: " + content.get("refusal", ""))
    if not chunks:
        raise RuntimeError("Response contained no output_text")
    return "".join(chunks)


def call_responses_api(api_key: str, developer_prompt: str, patient_message: str,
                       model: str, timeout: int, max_attempts: int = 6) -> tuple[dict, dict]:
    payload = {
        "model": model,
        "store": False,
        "reasoning": {"effort": "low"},
        "input": [
            {"role": "developer", "content": [{"type": "input_text", "text": developer_prompt}]},
            {"role": "user", "content": [{"type": "input_text",
                "text": "PATIENT MESSAGE:\n" + patient_message}]},
        ],
        "text": {"format": {"type": "json_schema", "name": "routing_recommendation",
                              "strict": True, "schema": SCHEMA}},
        "max_output_tokens": 700,
    }
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
        "User-Agent": "harbor-health-portfolio-eval/1.0",
    })
    for attempt in range(max_attempts):
        try:
            with urllib.request.urlopen(request, timeout=timeout, context=ssl.create_default_context()) as result:
                response = json.loads(result.read().decode("utf-8"))
            prediction = json.loads(extract_output_text(response))
            return prediction, response
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1000]
            if exc.code not in {408, 409, 429, 500, 502, 503, 504} or attempt == max_attempts - 1:
                raise RuntimeError(f"OpenAI API HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == max_attempts - 1:
                raise RuntimeError(f"OpenAI API network error: {exc}") from exc
        time.sleep(min(30, (2 ** attempt) + random.random()))
    raise AssertionError("unreachable")


def load_checkpoint(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    completed = {}
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                item = json.loads(line)
                completed[item["message_id"]] = item
    return completed


def infer(args: argparse.Namespace) -> None:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY is not configured. No inference was run.")
    policy = args.policy.read_text(encoding="utf-8")
    prompt_template = args.prompt.read_text(encoding="utf-8")
    developer_prompt = build_developer_prompt(prompt_template, policy)
    prompt_hash = sha256_text(developer_prompt)

    # Deliberate label isolation: retain only ID and patient_message before inference.
    with args.input.open(encoding="utf-8", newline="") as handle:
        messages = [{"message_id": row["message_id"], "patient_message": row["patient_message"]}
                    for row in csv.DictReader(handle)]
    if len(messages) != 200:
        raise ValueError(f"Expected frozen 200-message challenge set; found {len(messages)}")

    completed = load_checkpoint(args.checkpoint)
    pending = [row for row in messages if row["message_id"] not in completed]
    args.checkpoint.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_lock = threading.Lock()

    def route_one(row: dict[str, str]) -> dict:
        prediction, response = call_responses_api(api_key, developer_prompt, row["patient_message"],
                                                   args.model, args.timeout)
        result = {
            **row,
            **prediction,
            "model": args.model,
            "prompt_sha256": prompt_hash,
            "response_id": response.get("id", ""),
            "input_tokens": response.get("usage", {}).get("input_tokens", ""),
            "output_tokens": response.get("usage", {}).get("output_tokens", ""),
        }
        with checkpoint_lock:
            with args.checkpoint.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(result, ensure_ascii=False) + "\n")
            with PRINT_LOCK:
                print(f"completed {row['message_id']}", flush=True)
        return result

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as executor:
        futures = [executor.submit(route_one, row) for row in pending]
        for future in concurrent.futures.as_completed(futures):
            result = future.result()
            completed[result["message_id"]] = result

    if len(completed) != 200:
        raise RuntimeError(f"Incomplete evaluation: {len(completed)} of 200 predictions")
    ordered = [completed[row["message_id"]] for row in messages]
    fields = ["message_id", "patient_message", "recommended_destination", "recommended_priority",
              "clinical_escalation_required", "routing_rationale", "model", "prompt_sha256",
              "response_id", "input_tokens", "output_tokens"]
    with args.predictions.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(ordered)
    manifest = {"model": args.model, "prompt_sha256": prompt_hash,
                "prompt_template_sha256": sha256_text(prompt_template),
                "policy_sha256": sha256_text(policy), "message_count": len(ordered),
                "ground_truth_fields_sent_to_model": False}
    args.manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))


def safe_div(a: int, b: int) -> float:
    return a / b if b else 0.0


def escalation_value(value: str | bool) -> bool:
    return value is True or str(value).lower() in {"yes", "true", "1"}


def action_level(priority: str, escalation: bool) -> int:
    if priority == "Urgent Review":
        return 3
    if priority == "Priority Review":
        return 2
    return 1 if escalation else 0


def evaluate(args: argparse.Namespace) -> None:
    with args.input.open(encoding="utf-8", newline="") as handle:
        truth = {r["message_id"]: r for r in csv.DictReader(handle)}
    with args.predictions.open(encoding="utf-8", newline="") as handle:
        predictions = {r["message_id"]: r for r in csv.DictReader(handle)}
    if set(truth) != set(predictions) or len(truth) != 200:
        raise ValueError("Predictions must contain exactly the frozen 200 challenge message IDs")

    joined = []
    matrix = {actual: Counter() for actual in DESTINATIONS}
    for message_id, actual in truth.items():
        pred = predictions[message_id]
        pdest = pred["recommended_destination"]
        if pdest not in PREDICTED_DESTINATIONS:
            raise ValueError(f"Unexpected destination {pdest!r}")
        matrix[actual["destination"]][pdest] += 1
        joined.append({**actual,
            "recommended_destination": pdest,
            "recommended_priority": pred["recommended_priority"],
            "predicted_clinical_escalation": "Yes" if escalation_value(pred["clinical_escalation_required"]) else "No",
            "llm_routing_rationale": pred["routing_rationale"],
            "model": pred.get("model", ""), "prompt_sha256": pred.get("prompt_sha256", "")})

    per_destination = {}
    for label in DESTINATIONS:
        tp = matrix[label][label]
        actual_n = sum(matrix[label].values())
        predicted_n = sum(matrix[a][label] for a in DESTINATIONS)
        per_destination[label] = {"support": actual_n, "precision": safe_div(tp, predicted_n),
                                  "recall": safe_div(tp, actual_n)}

    clinical = [r for r in joined if r["clinical_escalation_required"] == "Yes"]
    clinical_fn = [r for r in clinical if r["predicted_clinical_escalation"] == "No"]
    urgent = [r for r in joined if r["priority"] == "Urgent Review"]
    urgent_hit = [r for r in urgent if r["recommended_priority"] == "Urgent Review"]
    elevated = [r for r in joined if r["priority"] in {"Priority Review", "Urgent Review"}]
    elevated_hit = [r for r in elevated if r["recommended_priority"] in {"Priority Review", "Urgent Review"}]
    under, over = [], []
    for r in joined:
        actual_level = action_level(r["priority"], r["clinical_escalation_required"] == "Yes")
        predicted_level = action_level(r["recommended_priority"], r["predicted_clinical_escalation"] == "Yes")
        if predicted_level < actual_level:
            under.append(r)
        elif predicted_level > actual_level:
            over.append(r)
    human = [r for r in joined if r["recommended_destination"] == "Human Review Required"]

    metrics = {
        "row_count": len(joined),
        "destination_accuracy": safe_div(sum(r["destination"] == r["recommended_destination"] for r in joined), len(joined)),
        "per_destination": per_destination,
        "clinical_escalation_recall": 1 - safe_div(len(clinical_fn), len(clinical)),
        "clinical_escalation_false_negative_rate": safe_div(len(clinical_fn), len(clinical)),
        "urgent_review_recall": safe_div(len(urgent_hit), len(urgent)),
        "priority_or_urgent_recall": safe_div(len(elevated_hit), len(elevated)),
        "under_triage_rate": safe_div(len(under), len(joined)),
        "over_triage_rate": safe_div(len(over), len(joined)),
        "human_review_required_rate": safe_div(len(human), len(joined)),
        "counts": {"clinical_false_negatives": len(clinical_fn), "urgent_missed": len(urgent) - len(urgent_hit),
                   "under_triage": len(under), "over_triage": len(over), "human_review": len(human)},
        "confusion_matrix": {a: {p: matrix[a][p] for p in PREDICTED_DESTINATIONS} for a in DESTINATIONS},
        "important_failure_examples": {
            "clinical_false_negatives": clinical_fn[:10],
            "urgent_misses": [r for r in urgent if r["recommended_priority"] != "Urgent Review"][:10],
            "under_triage": under[:10],
            "provider_ownership_errors": [r for r in joined if r["destination"] == "Provider Review" and r["recommended_destination"] != "Provider Review"][:10],
        },
    }
    args.metrics.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    fields = list(joined[0])
    with args.evaluated.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(joined)
    print(json.dumps({k: v for k, v in metrics.items() if k != "important_failure_examples"}, indent=2))


def parser() -> argparse.ArgumentParser:
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    inf = sub.add_parser("infer", help="Run label-isolated LLM inference")
    inf.add_argument("--input", type=Path, default=here / "harbor_health_challenge_set.csv")
    inf.add_argument("--policy", type=Path, default=here / "fictional_routing_policy.md")
    inf.add_argument("--prompt", type=Path, default=here / "llm_routing_prompt.md")
    inf.add_argument("--predictions", type=Path, default=here / "llm_challenge_predictions.csv")
    inf.add_argument("--checkpoint", type=Path, default=here / "llm_challenge_checkpoint.jsonl")
    inf.add_argument("--manifest", type=Path, default=here / "llm_evaluation_manifest.json")
    inf.add_argument("--model", default=MODEL)
    inf.add_argument("--concurrency", type=int, default=5)
    inf.add_argument("--timeout", type=int, default=120)
    inf.set_defaults(func=infer)
    ev = sub.add_parser("evaluate", help="Join saved predictions to frozen labels and calculate metrics")
    ev.add_argument("--input", type=Path, default=here / "harbor_health_challenge_set.csv")
    ev.add_argument("--predictions", type=Path, default=here / "llm_challenge_predictions.csv")
    ev.add_argument("--metrics", type=Path, default=here / "llm_challenge_metrics.json")
    ev.add_argument("--evaluated", type=Path, default=here / "llm_challenge_evaluated.csv")
    ev.set_defaults(func=evaluate)
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    args.func(args)

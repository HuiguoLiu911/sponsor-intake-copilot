"""Rule-based guardrails for sponsor intake outputs."""

from __future__ import annotations

import json
import re


OVERPROMISE_TERMS = [
    "guarantee",
    "guaranteed",
    "prove causation",
    "causal lift",
    "exact forecast",
    "complete automation",
    "100%",
]


def check_citations(output_text: str, evidence_count: int) -> list[str]:
    warnings: list[str] = []
    for match in re.findall(r"\[(\d+)\]", output_text or ""):
        rank = int(match)
        if rank < 1 or rank > evidence_count:
            warnings.append(f"Citation [{rank}] is out of range (1-{evidence_count}).")
    return warnings


def check_overpromising(output_text: str) -> list[str]:
    text = (output_text or "").lower()
    return [f"Possible overpromise term: '{term}'." for term in OVERPROMISE_TERMS if term in text]


def check_required_sections(charter: dict, delivery: dict) -> list[str]:
    warnings: list[str] = []
    for key in ("business_problem", "key_question", "kpis", "data_requests", "open_questions"):
        if not charter.get(key):
            warnings.append(f"Missing or empty charter section: {key}.")
    email_options = delivery.get("email_options", [])
    legacy_email = delivery.get("follow_up_email", {})
    if not email_options and not legacy_email.get("body"):
        warnings.append("Missing follow-up email.")
    if not delivery.get("action_plan_options"):
        warnings.append("Missing action plan options.")
    if not delivery.get("action_items"):
        warnings.append("Missing action items.")
    return warnings


def collect_warnings(charter: dict, delivery: dict, evidence_count: int) -> list[str]:
    serialized = json.dumps({"charter": charter, "delivery": delivery}, ensure_ascii=False)
    warnings: list[str] = []
    warnings.extend(check_citations(serialized, evidence_count))
    warnings.extend(check_overpromising(serialized))
    warnings.extend(check_required_sections(charter, delivery))
    return list(dict.fromkeys(warnings))

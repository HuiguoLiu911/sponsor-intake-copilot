"""RAG orchestration for Sponsor Intake Copilot."""

from __future__ import annotations

import json
import os
import re

from dotenv import load_dotenv
from openai import AzureOpenAI

from src.guardrails import collect_warnings
from src.intake_processor import chunk_notes, format_evidence_block
from src.prompts import (
    CALL1_SYSTEM,
    CALL1_USER,
    CALL2_SYSTEM,
    CALL2_USER,
    CALL3_SYSTEM,
    CALL3_USER,
    CHARTER_SCHEMA,
    DELIVERY_SCHEMA,
    REPAIR_SYSTEM,
    REPAIR_USER,
    format_prompt,
)
from src.retrieval import build_index, retrieve

load_dotenv()

API_VERSION = "2024-12-01-preview"


def get_client() -> AzureOpenAI:
    return AzureOpenAI(
        api_key=os.getenv("OPENAI_API_KEY"),
        azure_endpoint=os.getenv("OPENAI_BASE_URL"),
        api_version=API_VERSION,
    )


def _chat(system: str, user: str, json_mode: bool = False) -> str:
    client = get_client()
    kwargs: dict = {
        "model": os.getenv("OPENAI_DEPLOYMENT"),
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(**kwargs)
    return response.choices[0].message.content or ""


def _extract_json_text(raw: str) -> str:
    text = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        return fence.group(1)
    if text.startswith("{"):
        return text
    block = re.search(r"\{.*\}", text, re.DOTALL)
    return block.group(0) if block else text


def _parse_json(raw: str, default: dict) -> dict:
    text = _extract_json_text(raw)
    for candidate in (text, re.sub(r",\s*([}\]])", r"\1", text)):
        try:
            parsed = json.loads(candidate)
            return parsed if isinstance(parsed, dict) else default
        except json.JSONDecodeError:
            continue
    return default


def default_charter() -> dict:
    return {
        "project_name": "Sponsor Intake Project",
        "situation": "",
        "complication": "",
        "key_question": "",
        "business_problem": "",
        "stakeholders": [],
        "in_scope": [],
        "out_of_scope": [],
        "assumptions": [],
        "kpis": [],
        "data_requests": [],
        "risks": [],
        "open_questions": [],
        "evidence_refs": [],
    }


def default_delivery() -> dict:
    return {
        "email_options": [],
        "action_plan_options": [],
        "action_items": [],
        "next_meeting_agenda": [],
        "executive_brief": "",
    }


def _context_block(current_notes: str, previous_notes: str = "", synthetic_data: str = "") -> str:
    parts = [
        "## CURRENT MEETING NOTES - authoritative source for this analysis\n"
        f"{current_notes.strip()}"
    ]
    if previous_notes.strip():
        parts.append(
            "## PREVIOUS MEETING NOTES - lower-weight historical reference only\n"
            f"{previous_notes.strip()}"
        )
    if synthetic_data.strip():
        parts.append(
            "## SYNTHETIC / ANONYMIZED PROJECT DATA - directional context only, not raw client data\n"
            f"{synthetic_data.strip()}"
        )
    return "\n\n".join(parts)


def _email_context_text(email_context: dict | None) -> str:
    if not email_context:
        return "No additional email preferences provided."
    lines = []
    for key, value in email_context.items():
        if value:
            lines.append(f"- {key.replace('_', ' ').title()}: {value}")
    return "\n".join(lines) if lines else "No additional email preferences provided."


def _normalize_delivery(delivery: dict) -> dict:
    for key, fallback in default_delivery().items():
        delivery.setdefault(key, fallback)
    if not delivery.get("email_options") and delivery.get("follow_up_email"):
        legacy_email = delivery.get("follow_up_email", {})
        delivery["email_options"] = [
            {
                "label": "Default follow-up",
                "best_for": "General sponsor follow-up",
                "subject": legacy_email.get("subject", ""),
                "body": legacy_email.get("body", ""),
            }
        ]
    return delivery


def call_1_summary(context_block: str) -> str:
    user = format_prompt(CALL1_USER, context_block=context_block)
    return _chat(CALL1_SYSTEM, user)


def call_2_charter(summary: str, evidence_block: str) -> dict:
    user = format_prompt(
        CALL2_USER,
        intake_summary=summary,
        evidence_block=evidence_block,
        charter_schema=CHARTER_SCHEMA,
    )
    raw = _chat(CALL2_SYSTEM, user, json_mode=True)
    charter = _parse_json(raw, default_charter())
    for key, fallback in default_charter().items():
        charter.setdefault(key, fallback)
    return charter


def call_3_delivery(
    summary: str,
    charter: dict,
    evidence_block: str,
    email_context: dict | None = None,
) -> dict:
    user = format_prompt(
        CALL3_USER,
        intake_summary=summary,
        charter_json=json.dumps(charter, ensure_ascii=False, indent=2),
        evidence_block=evidence_block,
        email_context=_email_context_text(email_context),
        delivery_schema=DELIVERY_SCHEMA,
    )
    raw = _chat(CALL3_SYSTEM, user, json_mode=True)
    delivery = _parse_json(raw, default_delivery())
    return _normalize_delivery(delivery)


def call_4_repair(charter: dict, delivery: dict, warnings: list[str], evidence_block: str) -> tuple[dict, dict]:
    user = format_prompt(
        REPAIR_USER,
        warnings_json=json.dumps(warnings, ensure_ascii=False),
        evidence_block=evidence_block,
        original_json=json.dumps({"charter": charter, "delivery": delivery}, ensure_ascii=False, indent=2),
        charter_schema=CHARTER_SCHEMA,
        delivery_schema=DELIVERY_SCHEMA,
    )
    raw = _chat(REPAIR_SYSTEM, user, json_mode=True)
    repaired = _parse_json(raw, {"charter": charter, "delivery": delivery})
    return repaired.get("charter", charter), repaired.get("delivery", delivery)


def _source_present(chunks: list[dict], source_type: str) -> bool:
    return any(chunk.get("metadata", {}).get("source_type") == source_type for chunk in chunks)


def _rank_evidence(candidates: list[dict], chunks: list[dict], max_items: int = 8) -> list[dict]:
    ordered = sorted(candidates, key=lambda item: item.get("weighted_score", 0), reverse=True)
    unique: list[dict] = []
    seen = set()
    for item in ordered:
        key = (item.get("text", ""), item.get("metadata", {}).get("source_type", ""))
        if key in seen:
            continue
        seen.add(key)
        unique.append(dict(item))
        if len(unique) >= max_items:
            break

    available_sources = {
        chunk.get("metadata", {}).get("source_type")
        for chunk in chunks
    }
    for source_type in ("current_meeting", "previous_meeting", "synthetic_data"):
        if source_type not in available_sources or _source_present(unique, source_type):
            continue
        source_candidates = [
            item
            for item in ordered
            if item.get("metadata", {}).get("source_type") == source_type
        ]
        if not source_candidates:
            source_candidates = [
                {**chunk, "score": 0.0, "weighted_score": 0.0}
                for chunk in chunks
                if chunk.get("metadata", {}).get("source_type") == source_type
            ]
        if source_candidates:
            unique.append(dict(source_candidates[0]))

    for rank, item in enumerate(unique, start=1):
        item["rank"] = rank
    return unique


def run_intake_analysis(
    current_notes: str,
    previous_notes: str = "",
    synthetic_data: str = "",
    email_context: dict | None = None,
) -> dict:
    chunks = []
    chunks.extend(
        chunk_notes(
            current_notes,
            source_type="current_meeting",
            source_label="Current meeting notes",
            source_weight=1.0,
        )
    )
    if previous_notes.strip():
        chunks.extend(
            chunk_notes(
                previous_notes,
                source_type="previous_meeting",
                source_label="Previous meeting notes",
                source_weight=0.55,
            )
        )
    if synthetic_data.strip():
        chunks.extend(
            chunk_notes(
                synthetic_data,
                source_type="synthetic_data",
                source_label="Synthetic/anonymized data context",
                source_weight=0.75,
            )
        )

    index = build_index(chunks)
    queries = [
        "business problem stakeholder pain points analytics question KPI",
        "data needed tables fields sources owners limitations",
        "scope assumptions risks open questions next steps action items",
        "synthetic anonymized data patterns stockout promotion operational pain points",
    ]
    retrieved_candidates: list[dict] = []
    for query in queries:
        retrieved_candidates.extend(retrieve(index, query, k=7))

    unique_texts = _rank_evidence(retrieved_candidates, chunks)
    evidence_block = format_evidence_block(unique_texts)
    summary = call_1_summary(_context_block(current_notes, previous_notes, synthetic_data))
    charter = call_2_charter(summary, evidence_block)
    delivery = call_3_delivery(summary, charter, evidence_block, email_context=email_context)

    initial_warnings = collect_warnings(charter, delivery, len(unique_texts))
    warnings = initial_warnings
    repair_attempted = False
    guardrail_repaired = False
    if initial_warnings:
        repair_attempted = True
        repaired_charter, repaired_delivery = call_4_repair(
            charter, delivery, initial_warnings, evidence_block
        )
        repaired_delivery = _normalize_delivery(repaired_delivery)
        repaired_warnings = collect_warnings(
            repaired_charter, repaired_delivery, len(unique_texts)
        )
        if len(repaired_warnings) <= len(initial_warnings):
            charter = repaired_charter
            delivery = repaired_delivery
            warnings = repaired_warnings
            guardrail_repaired = repaired_warnings != initial_warnings

    return {
        "summary": summary,
        "charter": charter,
        "delivery": delivery,
        "evidence": unique_texts,
        "evidence_block": evidence_block,
        "warnings": warnings,
        "initial_warnings": initial_warnings,
        "repair_attempted": repair_attempted,
        "guardrail_repaired": guardrail_repaired,
    }

"""Prompt templates for Sponsor Intake Copilot."""

from __future__ import annotations

from collections import defaultdict


CALL1_SYSTEM = """You are an analytics project intake assistant.
Extract only what is supported by the provided intake context. Do not invent client facts.
Current meeting notes are authoritative. Previous meeting notes are lower-weight historical context.
Synthetic/anonymized data is directional context only, not raw client data and not exact ground truth.
If sources conflict, follow the current meeting notes and list the conflict as an open question.
Separate decisions from assumptions and open questions."""

CALL1_USER = """Summarize this sponsor intake context for an analytics project team.

INTAKE CONTEXT:
{context_block}

OUTPUT FORMAT:
## Business Context
[short paragraph]

## Sponsor Pain Point
[short paragraph]

## Candidate Analytics Questions
[bullets]

## Decisions Already Made
[bullets]

## Open Questions
[bullets]

## Evidence Notes
[mention whether each key point comes from current notes, previous notes, or synthetic/anonymized data]"""


CALL2_SYSTEM = """You create analytics project charters from messy sponsor intake context.
Use only retrieved evidence. Current meeting evidence is authoritative.
Previous meeting evidence is historical context only. Synthetic/anonymized data is directional only.
If something is unclear, mark it as an assumption or open question.
Return ONLY valid JSON."""

CALL2_USER = """Create a project charter, ranked KPI list, and data request list.

Rules:
- Rank KPI and data request items by action urgency.
- Use traffic_light values: Red = needs action now, Yellow = important but not first, Green = monitor or lower urgency.
- Put the most urgent items first by action_rank.
- For EACH KPI, also score it on two independent 1-5 axes for a 2x2 prioritization matrix:
  - urgency_score (1 = can wait, 5 = must act now): how time-sensitive acting on this KPI is.
  - feasibility_score (1 = data not available / hard to measure, 5 = data ready and easy to measure now): how ready and available the underlying data is to measure this KPI today.
  - Add a short feasibility_reason explaining the feasibility_score (e.g., what data exists or is missing).
  - Keep urgency_score consistent with traffic_light/priority, but judge feasibility separately from urgency.
- Data requests keep traffic_light only (no matrix scores).
- Do not treat synthetic/anonymized data as real client data.
- If previous notes conflict with current notes, follow current notes and add the conflict to open_questions.

INTAKE SUMMARY:
{intake_summary}

RETRIEVED EVIDENCE:
{evidence_block}

Return ONLY this JSON schema:
{charter_schema}"""


CALL3_SYSTEM = """You create professional sponsor follow-up artifacts for analytics teams.
Use only the provided charter and evidence. Current meeting notes are the primary source.
Do not overpromise causality, model accuracy, data availability, or production readiness.
Return ONLY valid JSON."""

CALL3_USER = """Generate ONE sponsor follow-up email, several plausible action plan options, a Jira-style action-item backlog, and a next-meeting agenda.

Rules:
- Generate exactly ONE follow-up email using the user email context. The user already has email settings configured, so a single email is enough. Return it as the only item in email_options.
- Generate 3 plausible action plan options with different tradeoffs, so the team can choose between approaches.
- For EACH action item, also assign Jira sprint-board fields:
  - status: one of "Backlog", "To Do", "In Progress", or "Done". For a fresh kickoff, most items are "Backlog" or "To Do"; only mark "In Progress"/"Done" if the notes clearly show work already started or finished.
  - story_points: an estimate from 1, 2, 3, 5, or 8 (Fibonacci) reflecting effort.
- Keep actions aligned to the ranked KPI/data requests.
- Use current meeting notes as the source of truth.
- Synthetic/anonymized data can support pain-point understanding, but must not be described as raw client data.

INTAKE SUMMARY:
{intake_summary}

PROJECT CHARTER JSON:
{charter_json}

RETRIEVED EVIDENCE:
{evidence_block}

USER EMAIL CONTEXT:
{email_context}

Return ONLY this JSON schema:
{delivery_schema}"""


REPAIR_SYSTEM = """You are a guardrail repair assistant for an analytics project intake app.
Revise output that failed quality checks.

Rules:
1. Do not invent KPIs, data assets, owners, deadlines, or sponsor decisions.
2. Any unsupported item must be moved to assumptions, risks, or open questions.
3. Remove overpromising language such as guaranteed, causal proof, exact forecast, or complete automation unless the evidence supports it.
4. Fix invalid citations by using only valid evidence chunk numbers, or remove the citation.
5. Keep current meeting notes as the source of truth if context conflicts.
6. Keep synthetic/anonymized data clearly framed as directional context only.
7. Return ONLY valid JSON with top-level keys "charter" and "delivery"."""

REPAIR_USER = """Repair this output.

GUARDRAIL WARNINGS:
{warnings_json}

RETRIEVED EVIDENCE:
{evidence_block}

ORIGINAL OUTPUT:
{original_json}

Return ONLY:
{{
  "charter": {charter_schema},
  "delivery": {delivery_schema}
}}"""


CHARTER_SCHEMA = """{
  "project_name": "concise project name",
  "situation": "what is happening in the business",
  "complication": "why this is hard or urgent",
  "key_question": "main analytics question",
  "business_problem": "one paragraph",
  "stakeholders": ["name or role"],
  "in_scope": ["scope item"],
  "out_of_scope": ["out of scope item"],
  "assumptions": ["assumption"],
  "kpis": [
    {
      "kpi": "metric name",
      "definition": "plain English definition",
      "numerator": "what is counted",
      "denominator": "if applicable",
      "data_needed": ["field or table"],
      "priority": "High, Medium, or Low",
      "traffic_light": "Red, Yellow, or Green",
      "action_rank": 1,
      "urgency_score": 4,
      "feasibility_score": 3,
      "feasibility_reason": "why the data is or is not ready to measure this now",
      "priority_reason": "why this needs this urgency level",
      "source_basis": "current meeting, previous context, synthetic data, or mixed"
    }
  ],
  "data_requests": [
    {
      "data_asset": "dataset or file",
      "fields_needed": ["field"],
      "owner_or_source": "person, team, or unknown",
      "why_needed": "why the team needs it",
      "priority": "High, Medium, or Low",
      "traffic_light": "Red, Yellow, or Green",
      "action_rank": 1
    }
  ],
  "risks": [
    {"risk": "risk", "mitigation": "mitigation"}
  ],
  "open_questions": ["question"],
  "evidence_refs": ["[1]"]
}"""


DELIVERY_SCHEMA = """{
  "email_options": [
    {
      "label": "option label",
      "best_for": "when this version is useful",
      "subject": "email subject",
      "body": "professional email body"
    }
  ],
  "action_plan_options": [
    {
      "label": "plan label",
      "rationale": "why this is plausible",
      "steps": ["step"],
      "tradeoffs": "tradeoff or limitation"
    }
  ],
  "action_items": [
    {
      "owner": "person or team",
      "task": "task",
      "due_date": "date or TBD",
      "dependency": "dependency",
      "priority": "High, Medium, or Low",
      "traffic_light": "Red, Yellow, or Green",
      "status": "Backlog, To Do, In Progress, or Done",
      "story_points": 3
    }
  ],
  "next_meeting_agenda": ["agenda item"],
  "executive_brief": "three-sentence brief"
}"""


class _DefaultDict(defaultdict):
    def __missing__(self, key):
        return "{" + key + "}"


def format_prompt(template: str, **kwargs) -> str:
    return template.format_map(_DefaultDict(str, kwargs))

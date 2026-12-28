"""Streamlit UI for Sponsor Intake Copilot."""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path

import streamlit as st

from src.rag_chain import run_intake_analysis

CURRENT_SAMPLE_PATH = Path("data") / "sample_sponsor_notes.txt"
PREVIOUS_SAMPLE_PATH = Path("data") / "sample_previous_meeting_notes.txt"
SYNTHETIC_SAMPLE_PATH = Path("data") / "sample_synthetic_project_data.csv"


def init_state() -> None:
    defaults = {
        "current_notes": "",
        "previous_notes": "",
        "synthetic_data": "",
        "email_sender": "MSBA analytics team",
        "email_recipients": "Sponsor team",
        "email_tone": "Professional and concise",
        "email_goal": "Confirm scope, data needs, owners, and next steps",
        "next_meeting_date": "TBD",
        "results": None,
        "analyzing": False,
        "error": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def inject_css() -> None:
    st.markdown(
        """
        <style>
        .block-container { max-width: 1180px; padding-top: 1.4rem; }
        .hero {
            background:#F6F7F9;
            border-left: 8px solid #1769E0;
            padding: 26px 30px;
            margin-bottom: 18px;
            border-radius: 8px;
        }
        .hero h1 { margin:0 0 8px 0; font-size:2rem; font-weight:800; color:#151515 !important; }
        .hero p { margin:0; color:#4B5563 !important; font-size:1rem; max-width:860px; }
        .section-title { font-size:1.1rem; font-weight:800; margin:20px 0 8px 0; color:inherit; }
        .muted { color:#64748B; font-size:.9rem; }
        .card, .priority-card {
            border:1px solid #E2E8F0;
            border-radius:8px;
            padding:16px 18px;
            background:#FFFFFF;
            color:#0F172A !important;
            margin-bottom:12px;
            box-shadow:0 1px 2px rgba(15, 23, 42, .08);
        }
        .card b, .priority-card b, .priority-card h3 { color:#0F172A !important; }
        .card p, .priority-card p, .card li, .priority-card li { color:#334155 !important; }
        .priority-card { border-left-width:8px; }
        .priority-red { border-left-color:#DC2626; }
        .priority-yellow { border-left-color:#D97706; }
        .priority-green { border-left-color:#16A34A; }
        .card-top { display:flex; gap:8px; align-items:center; margin-bottom:8px; flex-wrap:wrap; }
        .rank-pill {
            display:inline-block;
            border-radius:999px;
            padding:3px 9px;
            background:#E2E8F0;
            color:#0F172A !important;
            font-size:.78rem;
            font-weight:800;
        }
        .priority-badge {
            display:inline-block;
            border-radius:999px;
            padding:3px 9px;
            color:#FFFFFF !important;
            font-size:.78rem;
            font-weight:800;
        }
        .badge-red { background:#DC2626; }
        .badge-yellow { background:#D97706; }
        .badge-green { background:#16A34A; }
        .meta { color:#475569 !important; font-size:.86rem; margin-top:8px; }
        .source-pill {
            display:inline-block;
            border-radius:999px;
            padding:2px 8px;
            background:#F1F5F9;
            color:#475569 !important;
            font-size:.78rem;
            margin-top:6px;
        }

        /* ---- KPI Urgency x Feasibility matrix ---- */
        .matrix-wrap { display:flex; gap:12px; align-items:stretch; margin:6px 0 14px 0; }
        .matrix-yaxis {
            writing-mode:vertical-rl; transform:rotate(180deg);
            text-align:center; font-weight:800; color:#475569 !important;
            font-size:.8rem; letter-spacing:.05em; padding:6px 0;
        }
        .matrix-main { flex:1; min-width:0; }
        .matrix-plot {
            position:relative; width:100%; height:470px;
            border:1px solid #CBD5E1; border-radius:10px; overflow:hidden;
            background:
              linear-gradient(to right, transparent calc(50% - 1px), #94A3B8 calc(50% - 1px), #94A3B8 calc(50% + 1px), transparent calc(50% + 1px)),
              linear-gradient(to top, transparent calc(50% - 1px), #94A3B8 calc(50% - 1px), #94A3B8 calc(50% + 1px), transparent calc(50% + 1px));
        }
        .q-zone { position:absolute; width:50%; height:50%; padding:10px 12px; display:flex; }
        .q-tl { top:0; left:0; background:rgba(217,119,6,.07); align-items:flex-start; justify-content:flex-start; }
        .q-tr { top:0; right:0; background:rgba(22,163,74,.10); align-items:flex-start; justify-content:flex-end; }
        .q-bl { bottom:0; left:0; background:rgba(100,116,139,.06); align-items:flex-end; justify-content:flex-start; }
        .q-br { bottom:0; right:0; background:rgba(23,105,224,.07); align-items:flex-end; justify-content:flex-end; }
        .q-label { font-size:.72rem; font-weight:800; line-height:1.25; text-transform:uppercase; letter-spacing:.03em; max-width:48%; }
        .q-tr .q-label { color:#15803D !important; text-align:right; }
        .q-tl .q-label { color:#B45309 !important; }
        .q-br .q-label { color:#1769E0 !important; text-align:right; }
        .q-bl .q-label { color:#64748B !important; }
        .kpi-dot {
            position:absolute; width:30px; height:30px; transform:translate(-50%, 50%);
            border-radius:50%; color:#fff !important; font-weight:800; font-size:.86rem;
            display:flex; align-items:center; justify-content:center;
            box-shadow:0 2px 6px rgba(15,23,42,.30); border:2px solid #fff; z-index:2;
        }
        .dot-quickwin { background:#16A34A; }
        .dot-major { background:#D97706; }
        .dot-easy { background:#1769E0; }
        .dot-low { background:#64748B; }
        .matrix-xaxis { text-align:center; font-weight:800; color:#475569 !important; font-size:.8rem; letter-spacing:.05em; margin-top:8px; padding-left:26px; }
        .kpi-legend-card {
            border:1px solid #E2E8F0; border-left-width:6px; border-radius:8px;
            padding:12px 14px; background:#fff; color:#0F172A !important; margin-bottom:10px;
            box-shadow:0 1px 2px rgba(15,23,42,.08);
        }
        .kpi-legend-card p, .kpi-legend-card li { color:#334155 !important; }
        .legend-num { display:inline-flex; width:24px; height:24px; align-items:center; justify-content:center;
            border-radius:50%; color:#fff !important; font-weight:800; font-size:.8rem; margin-right:8px; }
        .quad-tag { display:inline-block; border-radius:999px; padding:2px 9px; font-size:.72rem; font-weight:800; color:#fff !important; }
        .score-pill { display:inline-block; border-radius:6px; padding:2px 8px; background:#EEF2F7; color:#334155 !important; font-size:.74rem; font-weight:700; margin-right:6px; }

        /* ---- Jira-style sprint board ---- */
        .jira-board { display:flex; gap:12px; align-items:flex-start; overflow-x:auto; padding-bottom:8px; }
        .jira-col { flex:1 1 0; min-width:210px; background:#F1F5F9; border-radius:10px; padding:8px 8px 12px 8px; }
        .jira-col-head {
            font-weight:800; font-size:.8rem; color:#334155 !important; padding:6px 6px 10px 6px;
            text-transform:uppercase; letter-spacing:.04em; display:flex; justify-content:space-between; align-items:center;
        }
        .jira-count { background:#E2E8F0; color:#475569 !important; border-radius:999px; padding:1px 9px; font-size:.72rem; }
        .jira-col-body { display:flex; flex-direction:column; gap:8px; min-height:44px; }
        .jira-card {
            background:#fff; border:1px solid #E2E8F0; border-radius:8px; padding:10px 12px;
            box-shadow:0 1px 2px rgba(15,23,42,.10); border-left:4px solid #CBD5E1;
        }
        .jira-card.pr-red { border-left-color:#DC2626; }
        .jira-card.pr-yellow { border-left-color:#D97706; }
        .jira-card.pr-green { border-left-color:#16A34A; }
        .jira-card-top { display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; }
        .jira-key { font-weight:800; font-size:.72rem; color:#1769E0 !important; letter-spacing:.04em; }
        .jira-summary { color:#0F172A !important; font-size:.9rem; font-weight:600; margin-bottom:8px; line-height:1.3; }
        .jira-meta { display:flex; justify-content:space-between; align-items:center; gap:6px; flex-wrap:wrap; }
        .jira-assignee { font-size:.76rem; color:#334155 !important; background:#EEF2F7; border-radius:999px; padding:2px 9px; }
        .jira-points { font-size:.74rem; font-weight:800; color:#475569 !important; background:#E2E8F0; border-radius:6px; padding:2px 8px; }
        .jira-sub { font-size:.74rem; color:#64748B !important; margin-top:7px; }
        .jira-empty { color:#94A3B8 !important; font-size:.8rem; text-align:center; padding:16px 0; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _read_sample(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _decode_upload(uploaded_file) -> str:
    return uploaded_file.getvalue().decode("utf-8", errors="ignore")


def _escape(value) -> str:
    return html.escape(str(value or ""))


def _as_list(value) -> list:
    if isinstance(value, list):
        return value
    if not value:
        return []
    return [value]


def _priority_info(item: dict) -> tuple[str, str, int]:
    raw = f"{item.get('traffic_light', '')} {item.get('priority', '')}".lower()
    if "red" in raw or "high" in raw or "urgent" in raw:
        return "Red", "red", 0
    if "yellow" in raw or "medium" in raw:
        return "Yellow", "yellow", 1
    return "Green", "green", 2


def _action_rank(item: dict, fallback: int) -> int:
    try:
        return int(item.get("action_rank") or fallback)
    except (TypeError, ValueError):
        return fallback


def _sorted_by_priority(items: list[dict]) -> list[dict]:
    indexed = list(enumerate(items, start=1))
    indexed.sort(
        key=lambda pair: (
            _priority_info(pair[1])[2],
            _action_rank(pair[1], pair[0]),
            pair[0],
        )
    )
    return [item for _, item in indexed]


def _email_options(delivery: dict) -> list[dict]:
    options = delivery.get("email_options") or []
    if not options and delivery.get("follow_up_email"):
        legacy_email = delivery.get("follow_up_email", {})
        options = [
            {
                "label": "Default follow-up",
                "best_for": "General sponsor follow-up",
                "subject": legacy_email.get("subject", ""),
                "body": legacy_email.get("body", ""),
            }
        ]
    return options


def _clamp_score(value, fallback: float) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError):
        return fallback
    return max(1.0, min(5.0, score))


def _matrix_scores(item: dict) -> tuple[float, float]:
    """Return (urgency_score, feasibility_score) on a 1-5 scale, with fallbacks."""
    _, _, order = _priority_info(item)
    urgency_fallback = {0: 5.0, 1: 3.0, 2: 1.5}[order]
    feas_words = {"high": 4.5, "medium": 3.0, "med": 3.0, "moderate": 3.0, "low": 1.5}
    feas_fallback = feas_words.get(str(item.get("feasibility", "")).lower(), 3.0)
    urgency = _clamp_score(item.get("urgency_score"), urgency_fallback)
    feasibility = _clamp_score(item.get("feasibility_score"), feas_fallback)
    return urgency, feasibility


def _quadrant(urgency: float, feasibility: float) -> tuple[str, str, str]:
    """Return (quadrant_name, css_dot_class, hex_color) for a KPI's position."""
    high_u = urgency >= 3.0
    high_f = feasibility >= 3.0
    if high_u and high_f:
        return "Quick Win - Do Now", "dot-quickwin", "#16A34A"
    if high_u and not high_f:
        return "Critical but Hard - Plan & Resource", "dot-major", "#D97706"
    if not high_u and high_f:
        return "Easy - Schedule / Fill-in", "dot-easy", "#1769E0"
    return "Low Priority - Monitor", "dot-low", "#64748B"


KANBAN_COLUMNS = ["Backlog", "To Do", "In Progress", "Done"]
KANBAN_ACCENT = {
    "Backlog": "#64748B",
    "To Do": "#1769E0",
    "In Progress": "#D97706",
    "Done": "#16A34A",
}


def _kanban_status(item: dict) -> str:
    raw = str(item.get("status", "")).strip().lower()
    mapping = {
        "backlog": "Backlog",
        "to do": "To Do",
        "todo": "To Do",
        "to-do": "To Do",
        "open": "To Do",
        "not started": "To Do",
        "in progress": "In Progress",
        "in-progress": "In Progress",
        "doing": "In Progress",
        "started": "In Progress",
        "done": "Done",
        "complete": "Done",
        "completed": "Done",
        "closed": "Done",
    }
    return mapping.get(raw, "To Do")


def _story_points(item: dict) -> int:
    raw = item.get("story_points")
    try:
        if raw is not None and str(raw).strip() != "":
            return max(1, int(round(float(raw))))
    except (TypeError, ValueError):
        pass
    _, _, order = _priority_info(item)
    return {0: 5, 1: 3, 2: 2}[order]


def export_markdown(results: dict) -> str:
    charter = results.get("charter", {})
    delivery = results.get("delivery", {})
    lines = [
        "# Sponsor Intake Copilot Report",
        f"\nGenerated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n",
        "## Intake Summary\n",
        results.get("summary", ""),
        "\n## Project Charter\n",
        f"**Project name:** {charter.get('project_name', '')}\n",
        f"**Situation:** {charter.get('situation', '')}\n",
        f"**Complication:** {charter.get('complication', '')}\n",
        f"**Key question:** {charter.get('key_question', '')}\n",
        f"**Business problem:** {charter.get('business_problem', '')}\n",
        "\n### In Scope\n",
    ]
    for item in charter.get("in_scope", []):
        lines.append(f"- {item}")
    lines.append("\n### Out of Scope\n")
    for item in charter.get("out_of_scope", []):
        lines.append(f"- {item}")
    lines.append("\n## KPI Priority Matrix (Urgency x Feasibility)\n")
    for idx, item in enumerate(_sorted_by_priority(charter.get("kpis", [])), start=1):
        urgency, feasibility = _matrix_scores(item)
        quad_name, _, _ = _quadrant(urgency, feasibility)
        lines.append(
            f"{idx}. **{item.get('kpi', '')}** - {quad_name} "
            f"(Urgency {urgency:.0f}/5, Feasibility {feasibility:.0f}/5): {item.get('definition', '')}"
        )
        if item.get("feasibility_reason"):
            lines.append(f"   - Feasibility: {item.get('feasibility_reason', '')}")
        if item.get("priority_reason"):
            lines.append(f"   - Why action now: {item.get('priority_reason', '')}")
        lines.append(
            f"   - Numerator: {item.get('numerator', '')}; Denominator: {item.get('denominator', '')}"
        )
    lines.append("\n## Data Requests\n")
    for idx, item in enumerate(_sorted_by_priority(charter.get("data_requests", [])), start=1):
        level, _, _ = _priority_info(item)
        fields = ", ".join(_as_list(item.get("fields_needed", [])))
        lines.append(
            f"{idx}. **{item.get('data_asset', '')}** - {level} / {item.get('priority', '')}: "
            f"{fields}. Why: {item.get('why_needed', '')}"
        )
    lines.append("\n## Risks\n")
    for item in charter.get("risks", []):
        lines.append(f"- **{item.get('risk', '')}:** {item.get('mitigation', '')}")
    lines.append("\n## Open Questions\n")
    for item in charter.get("open_questions", []):
        lines.append(f"- {item}")

    lines.append("\n## Follow-Up Email\n")
    email_opts = _email_options(delivery)
    if email_opts:
        email = email_opts[0]
        lines.append(f"**Subject:** {email.get('subject', '')}\n")
        lines.append(email.get("body", ""))
        lines.append("")

    lines.append("\n## Action Plan Options\n")
    for idx, plan in enumerate(delivery.get("action_plan_options", []), start=1):
        lines.append(f"### Option {idx}: {plan.get('label', '')}")
        lines.append(plan.get("rationale", ""))
        for step in _as_list(plan.get("steps", [])):
            lines.append(f"- {step}")
        if plan.get("tradeoffs"):
            lines.append(f"Tradeoff: {plan.get('tradeoffs')}")

    lines.append("\n## Action Items - Sprint Board\n")
    keyed_items = list(enumerate(delivery.get("action_items", []), start=1))
    for col in KANBAN_COLUMNS:
        col_items = [(i, it) for i, it in keyed_items if _kanban_status(it) == col]
        if not col_items:
            continue
        lines.append(f"### {col} ({len(col_items)})")
        for i, it in col_items:
            lines.append(
                f"- **SIC-{i}** [{it.get('priority', 'Med')}] {it.get('task', '')} "
                f"- {it.get('owner', 'Unassigned')}, {_story_points(it)} pts "
                f"(Due: {it.get('due_date', 'TBD')}; Dependency: {it.get('dependency', '')})"
            )
    lines.append("\n## Next Meeting Agenda\n")
    for item in delivery.get("next_meeting_agenda", []):
        lines.append(f"- {item}")
    if results.get("repair_attempted"):
        status = "applied" if results.get("guardrail_repaired") else "attempted"
        lines.append(f"\n## Guardrail Repair\n\nRepair pass {status}.")
    if results.get("warnings"):
        lines.append("\n## Remaining Warnings\n")
        for warning in results["warnings"]:
            lines.append(f"- {warning}")
    lines.append("\n## Retrieved Evidence\n")
    lines.append(results.get("evidence_block", ""))
    return "\n".join(lines)


def render_charter(charter: dict) -> None:
    st.markdown('<div class="section-title">Project Charter</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Project name:** {charter.get('project_name', '')}")
        st.markdown(f"**Situation:** {charter.get('situation', '')}")
        st.markdown(f"**Complication:** {charter.get('complication', '')}")
    with col2:
        st.markdown(f"**Key question:** {charter.get('key_question', '')}")
        st.markdown(f"**Business problem:** {charter.get('business_problem', '')}")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**In scope**")
        for item in charter.get("in_scope", []):
            st.markdown(f"- {item}")
    with c2:
        st.markdown("**Out of scope**")
        for item in charter.get("out_of_scope", []):
            st.markdown(f"- {item}")
    with c3:
        st.markdown("**Assumptions**")
        for item in charter.get("assumptions", []):
            st.markdown(f"- {item}")


def render_priority_card(item: dict, index: int, title_key: str, body_key: str) -> None:
    level, css_class, _ = _priority_info(item)
    rank = _action_rank(item, index)
    fields = item.get("fields_needed") or item.get("data_needed") or []
    fields_text = ", ".join(_as_list(fields))
    source_basis = item.get("source_basis", "")
    priority_reason = item.get("priority_reason") or item.get("why_needed", "")
    detail_lines = []
    if item.get("numerator") or item.get("denominator"):
        detail_lines.append(
            f"Numerator: {_escape(item.get('numerator'))} | Denominator: {_escape(item.get('denominator'))}"
        )
    if fields_text:
        detail_lines.append(f"Data needed: {_escape(fields_text)}")
    if item.get("owner_or_source"):
        detail_lines.append(f"Owner/source: {_escape(item.get('owner_or_source'))}")
    details = "<br>".join(detail_lines)
    st.markdown(
        f"""
        <div class="priority-card priority-{css_class}">
          <div class="card-top">
            <span class="rank-pill">#{rank}</span>
            <span class="priority-badge badge-{css_class}">{level}</span>
            <span class="source-pill">{_escape(item.get('priority', ''))}</span>
          </div>
          <h3>{_escape(item.get(title_key, ''))}</h3>
          <p>{_escape(item.get(body_key, ''))}</p>
          <p><b>Why action now:</b> {_escape(priority_reason)}</p>
          <div class="meta">{details}</div>
          <div class="source-pill">{_escape(source_basis)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_matrix(kpis: list[dict]) -> None:
    st.markdown(
        '<div class="section-title">KPI Priority Matrix &mdash; Urgency &times; Feasibility</div>',
        unsafe_allow_html=True,
    )
    if not kpis:
        st.info("No KPI candidates generated.")
        return

    dots = []
    legend_cards = []
    for idx, item in enumerate(kpis, start=1):
        urgency, feasibility = _matrix_scores(item)
        quad_name, dot_cls, color = _quadrant(urgency, feasibility)
        left = max(7.0, min(93.0, feasibility / 5.0 * 100.0))
        bottom = max(7.0, min(93.0, urgency / 5.0 * 100.0))
        dots.append(
            f'<div class="kpi-dot {dot_cls}" style="left:{left:.1f}%; bottom:{bottom:.1f}%;" '
            f'title="{_escape(item.get("kpi", ""))}">{idx}</div>'
        )
        reason = item.get("feasibility_reason") or item.get("priority_reason", "")
        data_needed = ", ".join(_as_list(item.get("data_needed", [])))
        legend_cards.append(
            f"""
            <div class="kpi-legend-card" style="border-left-color:{color};">
              <p style="margin:0 0 4px 0;">
                <span class="legend-num" style="background:{color};">{idx}</span>
                <b>{_escape(item.get('kpi', ''))}</b>
                &nbsp;<span class="quad-tag" style="background:{color};">{_escape(quad_name)}</span>
              </p>
              <p style="margin:4px 0;">
                <span class="score-pill">Urgency {urgency:.0f}/5</span>
                <span class="score-pill">Feasibility {feasibility:.0f}/5</span>
              </p>
              <p style="margin:4px 0;">{_escape(item.get('definition', ''))}</p>
              <p style="margin:4px 0;" class="muted">Data needed: {_escape(data_needed) or 'TBD'}</p>
              <p style="margin:4px 0 0 0;" class="muted"><b>Feasibility note:</b> {_escape(reason)}</p>
            </div>
            """
        )

    matrix_html = f"""
    <div class="matrix-wrap">
      <div class="matrix-yaxis">URGENCY &rarr; (low &middot; high)</div>
      <div class="matrix-main">
        <div class="matrix-plot">
          <div class="q-zone q-tl"><span class="q-label">Critical but Hard<br>Plan &amp; resource</span></div>
          <div class="q-zone q-tr"><span class="q-label">Quick Wins<br>Do now</span></div>
          <div class="q-zone q-bl"><span class="q-label">Low Priority<br>Monitor</span></div>
          <div class="q-zone q-br"><span class="q-label">Easy<br>Schedule / fill-in</span></div>
          {''.join(dots)}
        </div>
        <div class="matrix-xaxis">FEASIBILITY &rarr; (low &middot; high)</div>
      </div>
    </div>
    """
    st.markdown(matrix_html, unsafe_allow_html=True)
    st.caption("Numbered dots map to the KPI list below. Position = data feasibility (x) vs action urgency (y).")
    for card in legend_cards:
        st.markdown(card, unsafe_allow_html=True)


def render_kpi_data(charter: dict) -> None:
    kpis = _sorted_by_priority(charter.get("kpis", []))
    render_kpi_matrix(kpis)

    st.markdown('<div class="section-title">Data Request Checklist</div>', unsafe_allow_html=True)
    data_requests = _sorted_by_priority(charter.get("data_requests", []))
    if not data_requests:
        st.info("No data requests generated.")
    for idx, item in enumerate(data_requests, start=1):
        render_priority_card(item, idx, "data_asset", "why_needed")


def render_action_board(items: list[dict]) -> None:
    st.markdown('<div class="section-title">Action Items &mdash; Sprint Board</div>', unsafe_allow_html=True)
    if not items:
        st.info("No action items generated.")
        return

    # Keep stable issue keys (SIC-1..) by original order; group into columns.
    keyed = list(enumerate(items, start=1))
    columns_html = []
    for col in KANBAN_COLUMNS:
        col_items = [(i, it) for i, it in keyed if _kanban_status(it) == col]
        cards = []
        for i, it in col_items:
            _, css_class, _ = _priority_info(it)
            points = _story_points(it)
            dependency = it.get("dependency", "")
            dep_html = f" &middot; Dep: {_escape(dependency)}" if dependency and str(dependency).lower() not in ("none", "n/a", "") else ""
            cards.append(
                f"""
                <div class="jira-card pr-{css_class}">
                  <div class="jira-card-top">
                    <span class="jira-key">SIC-{i}</span>
                    <span class="priority-badge badge-{css_class}">{_escape(it.get('priority', '') or 'Med')}</span>
                  </div>
                  <div class="jira-summary">{_escape(it.get('task', ''))}</div>
                  <div class="jira-meta">
                    <span class="jira-assignee">{_escape(it.get('owner', '') or 'Unassigned')}</span>
                    <span class="jira-points">{points} pts</span>
                  </div>
                  <div class="jira-sub">Due: {_escape(it.get('due_date', '') or 'TBD')}{dep_html}</div>
                </div>
                """
            )
        body = "".join(cards) or '<div class="jira-empty">No items</div>'
        columns_html.append(
            f"""
            <div class="jira-col">
              <div class="jira-col-head" style="border-bottom:3px solid {KANBAN_ACCENT[col]};">
                {col}<span class="jira-count">{len(col_items)}</span>
              </div>
              <div class="jira-col-body">{body}</div>
            </div>
            """
        )
    st.markdown(f'<div class="jira-board">{"".join(columns_html)}</div>', unsafe_allow_html=True)


def render_delivery(delivery: dict) -> None:
    st.markdown('<div class="section-title">Sponsor Follow-Up Email</div>', unsafe_allow_html=True)
    options = _email_options(delivery)
    if options:
        option = options[0]
        if option.get("best_for"):
            st.caption(option.get("best_for", ""))
        st.markdown(f"**Subject:** {option.get('subject', '')}")
        st.text_area(
            "Email body",
            value=option.get("body", ""),
            height=260,
            key="email_body_1",
        )
        if len(options) > 1:
            st.caption(
                f"{len(options)} variants were returned; showing the primary email "
                "(email settings already cover tone and recipients)."
            )
    else:
        st.info("No email generated.")

    st.markdown('<div class="section-title">Action Plan Options</div>', unsafe_allow_html=True)
    plans = delivery.get("action_plan_options", [])
    if not plans:
        st.info("No action plan options generated.")
    else:
        st.caption(f"{len(plans)} approaches to choose from &mdash; pick one or blend them.")
    for idx, plan in enumerate(plans, start=1):
        steps = "".join(f"<li>{_escape(step)}</li>" for step in _as_list(plan.get("steps", [])))
        st.markdown(
            f"""
            <div class="card">
              <b>Option {idx}: {_escape(plan.get('label', ''))}</b>
              <p>{_escape(plan.get('rationale', ''))}</p>
              <ul>{steps}</ul>
              <p class="meta"><b>Tradeoff:</b> {_escape(plan.get('tradeoffs', ''))}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    render_action_board(delivery.get("action_items", []))

    st.markdown('<div class="section-title">Next Meeting Agenda</div>', unsafe_allow_html=True)
    for item in delivery.get("next_meeting_agenda", []):
        st.markdown(f"- {item}")


def render_inputs() -> None:
    input_tabs = st.tabs(["Current Notes", "Previous Notes", "Synthetic Data", "Email Settings"])
    with input_tabs[0]:
        col1, col2 = st.columns([1, 1])
        with col1:
            uploaded_current = st.file_uploader("Upload current meeting notes (.txt)", type=["txt"], key="upload_current")
        with col2:
            if st.button("Load sample current notes"):
                st.session_state.current_notes = _read_sample(CURRENT_SAMPLE_PATH)
        if uploaded_current is not None:
            st.session_state.current_notes = _decode_upload(uploaded_current)
        st.text_area("Current sponsor meeting notes", key="current_notes", height=250)

    with input_tabs[1]:
        col1, col2 = st.columns([1, 1])
        with col1:
            uploaded_previous = st.file_uploader("Upload previous meeting notes (.txt)", type=["txt"], key="upload_previous")
        with col2:
            if st.button("Load sample previous notes"):
                st.session_state.previous_notes = _read_sample(PREVIOUS_SAMPLE_PATH)
        if uploaded_previous is not None:
            st.session_state.previous_notes = _decode_upload(uploaded_previous)
        st.text_area("Previous meeting notes", key="previous_notes", height=210)

    with input_tabs[2]:
        col1, col2 = st.columns([1, 1])
        with col1:
            uploaded_data = st.file_uploader("Upload synthetic/anonymized data (.txt or .csv)", type=["txt", "csv"], key="upload_data")
        with col2:
            if st.button("Load sample synthetic data"):
                st.session_state.synthetic_data = _read_sample(SYNTHETIC_SAMPLE_PATH)
        if uploaded_data is not None:
            st.session_state.synthetic_data = _decode_upload(uploaded_data)
        st.caption("Use anonymized or synthetic data only. This context is directional and should not expose raw client data.")
        st.text_area("Synthetic/anonymized project data context", key="synthetic_data", height=230)

    with input_tabs[3]:
        c1, c2 = st.columns(2)
        with c1:
            st.text_input("Sender", key="email_sender")
            st.text_input("Recipient(s)", key="email_recipients")
        with c2:
            st.selectbox(
                "Tone",
                [
                    "Professional and concise",
                    "Friendly and collaborative",
                    "Executive-ready",
                ],
                key="email_tone",
            )
            st.text_input("Target next meeting date", key="next_meeting_date")
        st.text_area("Email goal", key="email_goal", height=90)


def main() -> None:
    st.set_page_config(
        page_title="Sponsor Intake Copilot",
        page_icon="random",
        layout="wide",
    )
    inject_css()
    init_state()

    st.markdown(
        """
        <div class="hero">
          <h1>Analytics Project Sponsor Intake Copilot</h1>
          <p>Turn messy sponsor meeting context into a clean charter, ranked KPIs, data requests,
          email options, action plans, and guardrail notes.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_inputs()

    if st.session_state.error:
        st.error(st.session_state.error)

    can_analyze = bool(st.session_state.current_notes.strip())
    if st.button("Analyze Sponsor Intake", type="primary", disabled=not can_analyze or st.session_state.analyzing):
        st.session_state.analyzing = True
        st.session_state.error = None
        email_context = {
            "sender": st.session_state.email_sender,
            "recipients": st.session_state.email_recipients,
            "tone": st.session_state.email_tone,
            "email_goal": st.session_state.email_goal,
            "target_next_meeting_date": st.session_state.next_meeting_date,
        }
        try:
            with st.spinner("Running weighted RAG intake analysis..."):
                st.session_state.results = run_intake_analysis(
                    current_notes=st.session_state.current_notes.strip(),
                    previous_notes=st.session_state.previous_notes.strip(),
                    synthetic_data=st.session_state.synthetic_data.strip(),
                    email_context=email_context,
                )
        except Exception as exc:
            st.session_state.results = None
            st.session_state.error = str(exc)
        finally:
            st.session_state.analyzing = False

    results = st.session_state.results
    if not results:
        st.markdown('<p class="muted">Load the sample notes or paste a sponsor transcript to begin.</p>', unsafe_allow_html=True)
        return

    charter = results.get("charter", {})
    delivery = results.get("delivery", {})
    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Summary", "Charter", "KPI & Data", "Email & Actions", "Guardrails & Export"]
    )
    with tab1:
        st.markdown(results.get("summary", ""))
        st.markdown('<div class="section-title">Executive Brief</div>', unsafe_allow_html=True)
        st.write(delivery.get("executive_brief", ""))
    with tab2:
        render_charter(charter)
    with tab3:
        render_kpi_data(charter)
    with tab4:
        render_delivery(delivery)
    with tab5:
        if results.get("guardrail_repaired"):
            st.success("Guardrail repair pass applied.")
        elif results.get("repair_attempted"):
            st.info("Guardrail repair pass attempted.")
        else:
            st.info("No guardrail repair needed.")
        if results.get("warnings"):
            st.warning("Remaining warnings:")
            for warning in results["warnings"]:
                st.write(f"- {warning}")
        with st.expander("Retrieved evidence"):
            st.text(results.get("evidence_block", ""))
        md = export_markdown(results)
        st.download_button(
            "Download Intake Report (.md)",
            data=md,
            file_name="sponsor_intake_report.md",
            mime="text/markdown",
        )


if __name__ == "__main__":
    main()

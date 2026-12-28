# Sponsor Intake Copilot

Turns messy kickoff-meeting notes into a first draft of a project plan, and flags anything the client did not actually promise.

Solo proof of concept for a Generative AI course (University of Minnesota, June 2026). All sample data is invented; "North Star Bikes" is a fictional client.

## What you get from one set of notes

- Business problem summary and project charter, with scope and open questions
- KPI matrix (urgency by feasibility)
- Data request checklist
- One follow-up email draft
- Several action plans, a task board and the next agenda

## How it works

```mermaid
flowchart LR
  A[Current notes] --> D[Chunk and embed]
  B[Previous notes, lower weight] --> D
  C[Synthetic data, lower weight] --> D
  D --> E[Weighted retrieval] --> F[Structured model calls] --> G{Rule checks}
  G -- warnings --> H[One repair pass] --> I[Human review]
  G -- clean --> I
```

- **Not all context is equal.** Current notes are the source of truth. Older notes and sample data get a lower retrieval weight.
- **Rules check the model.** `src/guardrails.py` looks for invalid citations, overpromising words such as "guarantee", and missing sections.
- **A person decides.** Remaining warnings are shown to the user instead of being hidden.

## Run it

You need an Azure OpenAI chat deployment and an embedding deployment.

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # then fill in your own values
streamlit run app.py
```

Use the "Load sample" buttons to try it. The guardrail tests need no API key:

```bash
pip install pytest
python -m pytest -q
```

## Known limits

- It has not been piloted with real teams. The time savings in my project memo were targets, not results.
- The overpromise check is a fixed word list and will miss subtler claims.
- Meeting notes are sent to your Azure deployment, so do not use confidential notes without permission.

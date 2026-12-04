# Autonomous AI Job Search Agent

A personal project for matching a candidate profile to job requirements and managing the application process without removing the candidate from the decision loop.

## Current implementation

The repository currently contains a deterministic matching engine, a small FastAPI boundary, and an approval-gated workflow state machine.

The matcher compares four signals:

- Required skills against the candidate's skills, using case-insensitive set matching
- Candidate experience against the role's minimum experience
- Candidate location against the role's location requirement
- Candidate employment preference against the role's employment type

The default weights are 55%, 25%, 10%, and 10%. Callers can override the weights; they are validated and normalised before scoring. Each result includes its component scores and matched/missing skills so a ranking can be inspected rather than treated as a black box. Ties are ordered by `job_id` for repeatable output.

The workflow module keeps state transitions explicit. Moving a draft to approved, or approved to submitted, requires a human approval flag. This is a guard in the domain layer, not a claim that an application is submitted to a real job board.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -e ".[dev]"
pytest -q
uvicorn autonomous_ai_job_search_agent.api:app --reload
```

The API is available at `http://127.0.0.1:8000`; the interactive schema is at `/docs`.

## Example request

`POST /analyze` accepts a `records` array. See [`data/sample.json`](data/sample.json) for two complete sample roles and a candidate profile embedded in each record.

## Repository layout

- `src/autonomous_ai_job_search_agent/core.py` — validation and explainable ranking
- `src/autonomous_ai_job_search_agent/workflow.py` — allowed workflow transitions and approval gate
- `src/autonomous_ai_job_search_agent/api.py` — HTTP interface
- `tests/` — scoring, validation, edge-case, and ranking tests
- `docs/` — architecture, operations, and security notes

## Scope and limitations

Job-board connectors, resume parsing, LLM-based document drafting, persistent application storage, browser automation, and real submission are not implemented in this version. The included sample records are synthetic. No production deployment or external job-board integration is claimed.

## License

MIT

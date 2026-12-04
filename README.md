# Autonomous AI Job Search Agent

A human-supervised job-search workflow that discovers public ATS postings, extracts role signals, ranks opportunities against a candidate profile, drafts application material from supplied evidence, and tracks each application in SQLite.

## Implemented workflows

### 1. Public job discovery

Read-only adapters are implemented for:

- **Greenhouse:** public board JSON endpoint.
- **Lever:** public postings JSON endpoint.

The adapters normalize job IDs, company/board, title, location, employment type where available, description, URL, and source metadata. No login, authenticated scraping, CAPTCHA bypass, or automatic job-board submission is performed.

### 2. Explainable job matching

The matcher scores four explicit dimensions:

- Required skills, extracted from a transparent skill vocabulary
- Minimum experience, only when an explicit years requirement is found in the description
- Location
- Employment type

Default weights are 55%, 25%, 10%, and 10%. Results include component scores and matched/missing skills. Skill extraction is a vocabulary baseline, not a semantic skill model; missing requirements in a job description are not treated as proof that a skill is unnecessary.

### 3. Resume parsing

The text parser extracts known skills and experience only when a numeric years-of-experience statement is present. TXT and Markdown work with the base install. PDF and DOCX support is optional.

```bash
pip install -e ".[documents]"
```

`POST /resume/parse` accepts resume text and returns an explainable candidate profile. The parser does not infer employers, education, dates, seniority, or work authorization.

### 4. Evidence-grounded application drafting

`POST /draft` uses the Anthropic Messages API to draft an application email using the supplied resume text and job description. The prompt prohibits inventing employers, dates, achievements, metrics, tools, certifications, or work authorization. The API marks every output as requiring human review.

Install the optional LLM dependency and configure the key:

```bash
pip install -e ".[llm]"
export ANTHROPIC_API_KEY="your-key"
export ANTHROPIC_MODEL="claude-sonnet-4-5"
```

A generated draft is not submitted automatically.

### 5. Persistent application tracking

Applications are stored in SQLite. The workflow is:

`discovered → analyzed → drafted → approved → submitted`

A human approval flag is required for both the `approved` and `submitted` transitions. The `submitted` state is a manually attested tracker state; this repository does not send applications to ATS platforms.

## Setup and run

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -e ".[dev,documents,llm]"
uvicorn autonomous_ai_job_search_agent.api:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## API overview

| Endpoint | Purpose |
|---|---|
| `POST /discover` | Fetch public Greenhouse or Lever postings and rank them against candidate attributes |
| `POST /analyze` | Rank supplied job records |
| `POST /resume/parse` | Extract skills and explicit experience from resume text |
| `POST /draft` | Generate an application email draft from resume and job evidence |
| `POST /applications` | Add a job to the persistent tracker |
| `GET /applications` | List tracked applications |
| `GET /applications/{job_id}` | Retrieve one application |
| `POST /applications/{job_id}/transition` | Advance the workflow; approval is required for approval/submission states |

### Discover jobs

Example `POST /discover` body:

```json
{
  "provider": "greenhouse",
  "board": "example",
  "company_name": "Example Incorporated",
  "candidate_skills": ["Python", "SQL", "Spark"],
  "candidate_experience_years": 4,
  "candidate_location": "Remote - US",
  "candidate_employment_type": "Full-time"
}
```

The `board` value is the public Greenhouse board token or Lever site slug. Use `company_name` to provide the human-readable company label returned with the normalized jobs; if omitted, the board token or site slug is used.

### Track an application

Create an application with the normalized job object returned by discovery:

```json
{
  "job": {
    "job_id": "greenhouse:123",
    "company": "example",
    "title": "Data Engineer",
    "url": "https://boards.greenhouse.io/example/jobs/123"
  },
  "notes": "Review the role and tailor the resume."
}
```

Advance it with `POST /applications/greenhouse:123/transition` and a target status. Set `human_approved: true` only after the candidate has reviewed and approved the transition.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `APPLICATION_DB_PATH` | `data/applications.sqlite3` | Persistent application tracker |
| `ANTHROPIC_API_KEY` | unset | Required for LLM drafting |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-5` | Draft generation model |

## Tests

```bash
pytest -q
python -m compileall -q src tests
```

Provider tests use mocked HTTP responses and do not call live job boards. Resume and matching tests are offline. Drafting tests use a fake client; live drafting requires an Anthropic key.

## Technology

Python, FastAPI, Pydantic, SQLite, Greenhouse public board API, Lever public postings API, Anthropic Messages API (optional), pypdf/python-docx (optional), pytest.

## Operational boundaries

- Public job-board availability and schemas can change; adapters surface upstream errors rather than pretending a fetch succeeded.
- Skill extraction is exact-vocabulary matching, not an embedding-based or LLM-based skill ontology.
- Experience matching uses only explicit numeric requirements found in posting text.
- Location and employment-type matching are exact normalized string comparisons; users should normalize candidate preferences to the board's wording.
- The service has no authentication or multi-user isolation. Keep it local or add access controls before exposing it.
- Application submission is not automated. The tracker records a human-attested state only.

## License

MIT

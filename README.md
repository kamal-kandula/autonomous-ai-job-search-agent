# Autonomous AI Job Search & Application Agent

An individual portfolio project for a human-supervised job-search workflow. It discovers public ATS postings, ranks roles against an evidence-based candidate profile, drafts application material, and tracks reviewed applications. It does not submit applications automatically.

## Implemented workflows

### Public ATS discovery and caching
- Read-only Greenhouse public board JSON and Lever public postings APIs.
- Normalizes role title, company label, location, description, source, and posting URL.
- Optional Redis cache with configurable TTL to reduce repeated public-board requests.
- Optional Playwright page inspection restricted to approved HTTPS Greenhouse and Lever hostnames.

### Explainable matching
- Scores skills, explicit minimum experience, location, and employment type.
- Returns matched/missing skills and component scores.
- Direct FastAPI workflow or an optional LangGraph discovery-and-ranking workflow.
- Skill extraction is an exact-vocabulary baseline, not a semantic skill ontology.

### Resume parsing and grounded drafting
- Parses TXT/Markdown by default; optional PDF and DOCX parsing.
- Extracts skills from a transparent vocabulary and years only when an explicit numeric experience statement is present.
- Uses the Anthropic Messages API for application-email drafting constrained to supplied resume and job facts.
- Drafts are always marked for human review; no automatic submission.

### Application tracking
- Human-gated state transitions: discovered → analyzed → drafted → approved → submitted.
- SQLite is the default local store.
- Optional PostgreSQL and Azure Cosmos DB tracker backends.
- Approval is required before approved/submitted transitions. Submitted is a human-attested tracker state, not an ATS submission.

### Agent and integration interfaces
- FastMCP server exposes public job discovery, ranking, application tracking, and status lookup tools.
- LangGraph orchestrates public discovery and ranking.
- React + TypeScript + Vite frontend calls the FastAPI discovery endpoint and displays ranked opportunities.
- OpenTelemetry FastAPI instrumentation and Langfuse client helper are available as optional observability integrations.
- Dockerfile and Kubernetes Deployment/Service/PVC manifests are included.

## Technology stack

Python, FastAPI, FastMCP, LangGraph, Anthropic Claude, Greenhouse API, Lever API, PostgreSQL, Azure Cosmos DB, Redis, Playwright, React, TypeScript, Docker, Kubernetes, OpenTelemetry, Langfuse, SQLite.

Optional dependencies are separated into extras so the basic API and offline tests remain lightweight.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,documents,llm,agentic,mcp]"
uvicorn autonomous_ai_job_search_agent.api:app --reload
```

Open http://127.0.0.1:8000/docs.

## React frontend

```bash
cd frontend
npm install
npm run dev
```

Set VITE_API_URL if the API is not running at http://localhost:8000.

## Optional integrations

Install only the integrations you plan to run:

```bash
python -m pip install -e ".[postgres,redis,cosmos,browser,observability]"
```

- PostgreSQL: set APPLICATION_STORE_BACKEND=postgres and DATABASE_URL.
- Cosmos DB: set APPLICATION_STORE_BACKEND=cosmos, COSMOS_ENDPOINT, COSMOS_KEY, and optionally COSMOS_DATABASE/COSMOS_CONTAINER.
- Redis: set REDIS_URL to enable public ATS response caching.
- Playwright: install a Chromium browser with playwright install chromium. POST /browser/inspect accepts only HTTPS Greenhouse and Lever job-board hosts.
- OpenTelemetry: set OTEL_EXPORTER_OTLP_ENDPOINT to enable FastAPI tracing.
- Langfuse: set LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY, then use get_langfuse_client from the telemetry module.

## LangGraph workflow

POST /discover accepts orchestration=langgraph to execute the discovery-and-ranking graph. Install the agentic extra first. Direct mode remains the lightweight default.

## FastMCP server

Run the MCP tool server locally:

```bash
python -m pip install -e ".[mcp]"
python -m autonomous_ai_job_search_agent.mcp_server
```

Tools expose public ATS discovery, matching, tracker creation, and tracker status. No tool submits an application.

## API overview

| Endpoint | Purpose |
|---|---|
| POST /discover | Fetch public Greenhouse/Lever postings and rank them |
| POST /analyze | Rank supplied job records |
| POST /resume/parse | Extract skills and explicit experience from resume text |
| POST /draft | Draft an evidence-constrained application email |
| POST /browser/inspect | Inspect an approved public ATS job page with Playwright |
| POST /applications | Add a job to the application tracker |
| GET /applications | List tracked applications |
| GET /applications/{job_id} | Retrieve one application |
| POST /applications/{job_id}/transition | Advance workflow with human approval where required |

### Example discovery request

```json
{
  "provider": "greenhouse",
  "board": "example",
  "company_name": "Example Incorporated",
  "candidate_skills": ["Python", "SQL", "Spark"],
  "candidate_experience_years": 4,
  "candidate_location": "Remote - US",
  "candidate_employment_type": "Full-time",
  "orchestration": "direct"
}
```

The board value is a public Greenhouse board token or Lever site slug. Set orchestration to langgraph to use the graph workflow.

## Tests

```bash
pytest -q
python -m compileall -q src tests
```

Provider tests use mocked HTTP responses. Offline tests do not call live job boards, LLMs, databases, Redis, or browsers.

## Boundaries and limitations

- No authenticated ATS scraping, CAPTCHA bypass, or automatic job application submission.
- Matching scores are heuristic relevance signals, not hiring recommendations.
- Experience extraction only recognizes explicit numeric year requirements.
- The API has no built-in user authentication or tenant isolation; keep it local or add access controls before public deployment.
- PostgreSQL, Cosmos DB, Redis, Playwright, LangGraph, and observability integrations require their respective external services/configuration.
- The React UI currently covers job discovery and ranking; application review and tracking are available through the API/MCP tools.

## License

MIT

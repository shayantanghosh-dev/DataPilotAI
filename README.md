<h1 align="center">DataPilot AI</h1>
<p align="center"><b>Agentic business intelligence · From spreadsheets to auditable decisions</b><br/>Ask business questions in natural language, inspect the generated SQL, explore data quality and share report-ready insights.</p>
<p align="center">
  <a href="https://datapilot-ai-topaz.vercel.app/"><img src="https://img.shields.io/badge/Live_Demo-4F46E5?style=flat-square&logo=vercel&logoColor=white" alt="Live demo"/></a>
  <a href="https://github.com/shayantanghosh-dev/DataPilotAI/actions/workflows/ci.yml"><img src="https://github.com/shayantanghosh-dev/DataPilotAI/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI"/></a>
  <a href="https://docs.python.org/3/"><img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python"/></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/></a>
  <a href="https://ai.google.dev/gemini-api/docs"><img src="https://img.shields.io/badge/Gemini-4285F4?style=flat-square&logo=googlegemini&logoColor=white" alt="Gemini"/></a>
  <a href="https://duckdb.org/docs/"><img src="https://img.shields.io/badge/DuckDB-FFF000?style=flat-square&logo=duckdb&logoColor=black" alt="DuckDB"/></a>
  <a href="https://react.dev/"><img src="https://img.shields.io/badge/React-61DAFB?style=flat-square&logo=react&logoColor=black" alt="React"/></a>
</p>

[![DataPilot's live overview with synthetic sales data, record counts and completeness charts](docs/screenshots/overview.jpg)](docs/screenshots/overview.jpg)

## Overview

Business analysts often spend more time cleaning spreadsheets and writing repetitive SQL than interpreting results. DataPilot AI combines ingestion, data profiling, conversational analysis and reporting in one browser workspace. Its key engineering decision is to separate the language model from execution: Gemini proposes a query, an independent validator constrains it, DuckDB executes it, and the assistant explains the resulting rows rather than inventing metrics.

**[Open the live demo](https://datapilot-ai-topaz.vercel.app/)** · [Screenshots](#product-walkthrough) · [Architecture](#architecture) · [Local setup](#local-development) · [API](#api-reference) · [Testing](#verification) · [Deployment](#deployment-and-security-boundaries) · [Release readiness](docs/RELEASE_READINESS.md)

## Try it in two minutes

1. Choose **Create an account** beneath the sign-in form to register a disposable workspace with a unique demo password, or **Explore sample workspace** for credential-free access. No email, shared password or API key is necessary.
2. Inspect the six-row synthetic sales dataset. The overview reports **one missing cell, one duplicate row and 95.8% completeness**.
3. Open AI Analyst, choose **region** and **revenue**, then select **Sum by group**. Review the actual SQL, result rows and visualizations.
4. Open Data Quality, Query History and Reports. Generate a PDF from a successful analysis.
5. For genuine natural-language questions, use the configured private owner workspace; the public demo runs real deterministic calculations without incurring Gemini costs.

> The Vercel-hosted interface loads independently of the Render API. The free API can still take time to wake up; the sign-in screen indicates connection status and automatically retries the initial session connection a limited number of times. It does not run background keep-alive checks. Accounts and demo data can reset on sleep or redeploy. Upload only synthetic or non-sensitive data.

## Product walkthrough

| Capability | Benefit |
|---|---|
| **CSV / XLSX ingestion** | Import a spreadsheet, infer field types, retain duplicates and load a dataset-specific DuckDB table. |
| **Data quality** | Inspect completeness, missing values, uniqueness, duplicates and numeric statistics. |
| **Quick analysis** | Compute full-dataset summaries, missing values, group counts and numeric sums without an LLM. |
| **AI Analyst** | Natural-language question → constrained SQL → calculated rows → grounded explanation; owner-only on hosted demo. |
| **Conversations and history** | Resume previous successful analyses, inspect SQL, elapsed time and results. |
| **Reports** | Generate and download formatted PDF reports from successful analyses. |
| **Workspace access** | Owner sign-in, disposable registration and isolated guest workspaces with scoped datasets and session revocation. |

### Live Gemini query

[![Actual live owner-workspace Gemini analysis, generated SQL, completed workflow stages and result table](docs/screenshots/gemini-analysis.jpg)](docs/screenshots/gemini-analysis.jpg)

The live test on **29 December 2026** asked: “What is the total revenue for each region, retaining duplicate records and preserving missing revenue as null? Identify the highest-revenue region.”

| Region | Calculated revenue |
|---|---:|
| East | 130,000 |
| West | 95,000 |
| South | 30,000 |
| North | NULL |

All four groups matched the independently calculated sample. East was correctly identified as the highest-revenue region. The generated SQL was displayed alongside the completed generation, validation, execution and summarization stages. This is a verified synthetic-data example, not a general AI accuracy guarantee.

### Data quality

[![Live field-level profile, completeness and numeric statistics](docs/screenshots/data-quality.jpg)](docs/screenshots/data-quality.jpg)

## Architecture

```mermaid
flowchart LR
    U["React / TypeScript workspace"] --> F["FastAPI REST API"]
    F --> A["Session and workspace scope"]
    A --> P["Pandas ingestion / profiling"]
    P --> D[("DuckDB dataset tables")]
    A --> M[("PostgreSQL metadata / SQLite hosted demo")]
    A --> Q["Quick SQL analysis"]
    Q --> D
    A --> L["LangGraph workflow"]
    L --> G["Gemini: generate SELECT"]
    G --> V["SQLGlot validation"]
    V --> D
    D --> S["Gemini: summarize result rows"]
    S --> M
    A --> R["ReportLab PDF reports"]
    M --> R
```

### Natural-language execution contract

- A LangGraph state carries the dataset ID, schema, question and recent conversation context.
- The generation step requests a single DuckDB SELECT against the designated table.
- SQLGlot parses and restricts statements: no arbitrary writes, joins, subqueries, CTEs or unrestricted external access. DuckDB external access is disabled and query connections are read-only.
- Execution is bounded to 500 returned rows (with an extra row for truncation detection) and a 10-second interrupt timer.
- Gemini receives the question, schema, recent context and up to 50 result rows for summarization; the UI exposes the SQL and trace. AI responses require human review.

### Technology stack

| Layer | Implementation |
|---|---|
| Web client | React 19, TypeScript, Vite, Chart.js |
| Application/API | Python 3.12, FastAPI, Pydantic, Uvicorn |
| Data pipeline | Pandas, openpyxl, DuckDB, SQLGlot |
| GenAI | Google Gemini API, LangGraph orchestration |
| Metadata | SQLAlchemy, PostgreSQL / SQLite in hosted demo |
| Reporting | ReportLab |
| Quality & delivery | pytest, Ruff, GitHub Actions, Docker, Vercel, Render |

## Repository layout

```text
backend/app/
  api/          Authentication, dataset, query and report endpoints
  agents/       LangGraph planning, execution and summarization
  core/         Settings, database, sessions and workspace scoping
  models/       Dataset, query, conversation, message, report, workspace
  services/     Analytics, SQL validation, profiling and PDF generation
backend/tests/  Configuration, health, analytics and reporting tests
frontend/       React + TypeScript dashboard
data/samples/   Synthetic sales.csv
scripts/       Hosted verification scripts
docs/screenshots/
compose.yaml    Private local PostgreSQL stack
Dockerfile.hosted
```

## Local development

Prerequisites: Python 3.12, Node.js 22 or 24 (24 recommended for hosted builds), npm and a disposable PostgreSQL database. Never expose the default unauthenticated local mode to the internet.

```bash
git clone https://github.com/shayantanghosh-dev/DataPilotAI.git
cd DataPilotAI
python -m venv .venv
source .venv/bin/activate # Windows PowerShell: .\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
cp .env.example .env # Windows: Copy-Item .env.example .env
# Set DB_PASSWORD and database host/name/user in .env.
# Optionally set GOOGLE_API_KEY on the backend to enable Gemini.
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:5173`; local OpenAPI documentation: `http://localhost:8000/docs`. Upload [sales.csv](data/samples/sales.csv) to reproduce the sample.

### Docker

With a dedicated .env configured, run `docker compose up --build -d` and open `http://localhost:8080`. Inspect logs with `docker compose logs -f backend`; stop with `docker compose down` (named volumes remain). The private local stack uses PostgreSQL and named volumes.

### Environment configuration

| Variable | Purpose |
|---|---|
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Local PostgreSQL settings |
| `GOOGLE_API_KEY`, `GEMINI_MODEL` | Optional server-side Gemini configuration; default model is in `.env.example` |
| `DUCKDB_PATH`, `MAX_UPLOAD_SIZE_MB` | Analytics storage and upload bound |
| `FRONTEND_URL` | Local UI origin |
| `APP_ENV=production`, `HOSTED_UI=true`, `METADATA_BACKEND=sqlite` | Same-origin disposable hosted mode |
| `WORKSPACE_PASSWORD` | Unique owner password (24+ bytes) for hosted mode |

Never commit credentials, databases, uploads, reports or .env files.

## API reference

Routes are relative to `/api/v1` unless noted.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /auth/login, /auth/signup, /auth/demo | Access a hosted workspace |
| GET / POST | /auth/me, /auth/logout | Inspect / revoke session |
| POST | /datasets/upload | Import CSV or Excel |
| GET | /datasets, /datasets/{id}, /datasets/{id}/profile, /datasets/{id}/preview | Scoped dataset browsing |
| POST | /datasets/{id}/analyze | Deterministic calculations |
| POST | /datasets/{id}/ask | Gemini query, where enabled |
| GET | /datasets/{id}/conversations, /datasets/{id}/conversations/{cid}, /datasets/{id}/history | Analysis history |
| POST / GET | /datasets/{id}/reports | Generate / list PDFs |
| GET | /datasets/{id}/reports/{reportId} | Download scoped report |
| DELETE | /datasets/{id} | Delete owned dataset |
| GET | /healthz (root) | Hosted readiness |

## Verification

[Browser verification runs](https://github.com/shayantanghosh-dev/DataPilotAI/actions/workflows/browser-verification.yml) cover four viewport sizes, keyboard entry, accessible controls and sample data analysis. Versioned, checksummed SQLite/PostgreSQL migrations and synthetic performance/restore tests are described in [release readiness](docs/RELEASE_READINESS.md).

```bash
python -m pytest backend/tests -v --cov=backend.app --cov-report=term-missing
python -m ruff check backend/
cd frontend && npm ci && npm run build
```

Backend CI uses a disposable PostgreSQL service; frontend CI builds the TypeScript application. The hosted CI job builds the frontend, installs `backend/requirements.hosted.lock.txt` and runs `scripts/verify-hosted.py` against SQLite with a disposable owner password. The smoke script covers signup, guest entry, owner login, re-login, session revocation, scoped access, sample totals and report downloads. Live Gemini was separately verified above; no API key is needed for deterministic tests. The hosted smoke checks request correlation, redacted validation and API throttling. [CI runs](https://github.com/shayantanghosh-dev/DataPilotAI/actions/workflows/ci.yml) · See the [20-control release readiness checklist](docs/RELEASE_READINESS.md) for security, testing, observability, operational limits and recovery procedures.

## Deployment and security boundaries

Vercel serves the React/Vite frontend from `frontend/` and forwards same-origin API requests through [frontend/vercel.json](frontend/vercel.json) to the Render FastAPI service. The original [Render entry point](https://datapilot-ai-e0k8.onrender.com/) remains a fallback, and [Dockerfile.hosted](Dockerfile.hosted) packages both frontend and API. Free-host SQLite/DuckDB storage is ephemeral; hosted sessions expire after 12 hours. Demo identities use salted scrypt hashes, with scoped previews, queries, conversations and reports. Hosted demo limits include 40 workspaces per instance, three datasets per workspace, 1 MB / 20,000 rows / 50 columns per demo upload, 30 quick analyses and five reports per dataset. Public demo users cannot spend the owner's AI quota. Hosted API requests are bounded to 180/minute per client in addition to login and signup limits; these limits are process-local. API request logs record a generated correlation ID, matched route template, status and duration without request payloads or query strings. Validation errors do not echo submitted passwords. The separate weekly Python dependency audit checks the hosted lockfile; review its latest results before release.

This is a portfolio demonstration, not a durable production SaaS or complete adversarial SQL sandbox. Upload parsing is bounded but not a complete resource-isolation solution; only the first Excel sheet is read; failed AI queries are not persisted. Production use still requires a reviewed migration rollout, durable storage, coordinated backup/recovery, stronger isolation, rate-limit and security review, and larger-scale AI quality testing.


### Live end-to-end verification

The [live E2E workflow](https://github.com/shayantanghosh-dev/DataPilotAI/actions/workflows/live-e2e.yml) recorded [47 passing checks, zero failures](https://github.com/shayantanghosh-dev/DataPilotAI/actions/runs/52795003316) for the public sample workspace: synthetic CSV import, data preview search, data quality, deterministic SQL analysis, query history, PDF download, dataset deletion and logout across 1440, 768, 390 and 320 px. An [earlier live registration run](https://github.com/shayantanghosh-dev/DataPilotAI/actions/runs/52750354525) also confirmed signup and registered-account sign-in. The upload check now waits for workspace initialization. Registration is opt-in on manual runs; owner-only Gemini is outside this public-demo suite.

---

<p align="center"><sub>Built by <a href="https://github.com/shayantanghosh-dev">Shayantan Ghosh</a> · Backend engineering, data systems and applied GenAI</sub></p>

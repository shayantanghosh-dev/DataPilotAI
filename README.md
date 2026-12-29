# DataPilot AI

Local, single-user conversational business intelligence prototype. Upload CSV/XLSX, inspect data quality, ask Gemini questions, review validated DuckDB SQL and results, resume conversations, and generate PDF reports.

## Windows setup (existing project)
Extract this archive over the existing project root, preserving `.env` and `.venv`. Stop running servers first. From PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
python -m pip check
python -m ruff check backend/ --fix
python -m ruff format backend/
python -m pytest backend/tests -v --cov=backend.app --cov-report=term-missing
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm install
npm run build
npm run dev
```

Open http://localhost:5173 and http://127.0.0.1:8000/docs. Upload `data/samples/sales.csv`; ask “Total revenue by region”. Expected East 130000, West 95000, South 30000, North null (duplicates retained). Select a previous conversation and generate a PDF. Set `GEMINI_MODEL` in `.env` if the default model is unavailable. Gemini receives schema, question, recent conversation text and up to 50 query result rows; use synthetic/non-sensitive data only.

## Architecture
React/Vite → FastAPI → PostgreSQL metadata and history + DuckDB dataset tables. LangGraph orchestrates SQL generation, validation/execution and summarization. SQLGlot enforces a restrictive single-table SELECT policy, DuckDB disables external access and uses read-only query connections. Query results are limited to 500 rows with a 10-second interrupt timer. PDF reports use ReportLab.

## Docker local deployment
With `.env` configured, run `docker compose up --build -d` then `docker compose logs -f backend`. Open http://localhost:8080. Docker uses a separate PostgreSQL database and persistent named volumes. `docker compose down` stops services without deleting data. Do not expose publicly: authentication and tenant isolation are not implemented.

## Verification and publication
Run `python -m pip install pip-audit`, `python -m pip_audit -r backend/requirements.txt`, and `npm audit` inside frontend. Review results rather than automatically applying breaking upgrades. Check `git status --short`, `git diff --check`, `git ls-files -- .env .venv/ data/uploads/ data/processed/ reports/`. Review staged files and repository history for secrets before publishing. Commit only after local tests and builds pass. GitHub Actions runs tests with a disposable PostgreSQL service and builds frontend.

## Limitations
Prototype, not production-ready. No authentication, tenant isolation, migrations, cross-database atomic transactions, full adversarial SQL sandbox verification, or public hosting configuration. Upload parsing is bounded but not a complete resource-isolation solution. First Excel sheet only. SQL supports a deliberately restricted subset. AI can make errors. Failed AI queries are not persisted. Existing tests use configured PostgreSQL; use a disposable database for testing. The supplied lock file is the original environment snapshot; regenerate after dependency changes. Live Gemini, Docker, frontend build and full tests must be verified locally.

## Professional dashboard update
Six workspace views: Overview, Datasets, AI Analyst, Data Quality, Query History and Reports. Includes drag-and-drop upload, dataset search, preview sorting/filtering/pagination (first 20 rows only), column completeness, numeric statistics, basic safe Markdown rendering, SQL highlighting/copy, completed workflow trace, selectable result charts (first 20 rows), conversation history and branded PDF reports. Existing PDFs are unchanged; generate new reports to use the updated format. No new frontend dependencies are required. Query history records successful queries only and durations include the AI workflow. This remains a local single-user prototype.

## Protected hosted portfolio workspace

Build with `Dockerfile.hosted` on Render. The deployment uses a single FastAPI instance serving
the compiled React app and API at the same origin. Set a unique 24+ byte `WORKSPACE_PASSWORD`
in the hosting dashboard and sign in as `owner` using HTTP Basic over HTTPS. No account sharing,
public signup, or tenant isolation is provided. All API mutations require a same-origin request header.
Set `GOOGLE_API_KEY` separately in the dashboard to enable Gemini analyst questions and AI PDF
reports. Without it, the dataset views, profiles and previews still work; AI requests return a clear
503, not a fabricated AI answer. The built-in sample data is synthetic.

The hosting profile uses SQLite metadata and DuckDB together on the instance filesystem to avoid
a separately billed database. Both are **ephemeral on Render Free**: datasets, conversation history,
and reports can disappear on restart/deploy. Do not upload sensitive data. For durable private
use, attach an appropriate persistent volume and configure the data paths, or retain the local
PostgreSQL setup with a persistent volume. Do not expose this as a multi-user production service.
The existing PostgreSQL/Docker Compose workflow remains the default for local development.

Health check: `/healthz` (public minimal readiness response). All other hosted routes require authentication.

# DataPilot AI

Conversational business intelligence workspace with a public, isolated portfolio demo and a private local development mode. Upload CSV/XLSX, inspect data quality, ask Gemini questions, review validated DuckDB SQL and results, resume conversations, and generate PDF reports.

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
The local mode is single-user only; the hosted portfolio demo has workspace authentication and dataset scoping but is not production SaaS. There are no comprehensive migrations, cross-database atomic transactions or full adversarial SQL sandbox verification. Upload parsing is bounded but not a complete resource-isolation solution. First Excel sheet only. SQL supports a deliberately restricted subset. AI can make errors. Failed AI queries are not persisted. Existing tests use configured PostgreSQL; use a disposable database for testing. The supplied lock file is the original environment snapshot; regenerate after dependency changes. Live Gemini, Docker, frontend build and full tests must be verified locally.

## Professional dashboard update
Six workspace views: Overview, Datasets, AI Analyst, Data Quality, Query History and Reports. Includes drag-and-drop upload, dataset search, preview sorting/filtering/pagination (first 20 rows only), column completeness, numeric statistics, basic safe Markdown rendering, SQL highlighting/copy, completed workflow trace, selectable result charts (first 20 rows), conversation history and branded PDF reports. Existing PDFs are unchanged; generate new reports to use the updated format. No new frontend dependencies are required. Query history records successful queries only and durations include the AI workflow. This remains a local single-user prototype.

## Live portfolio demo

[Open DataPilot AI](https://datapilot-ai-e0k8.onrender.com).

- Sign in as the owner using the private `WORKSPACE_PASSWORD` configured in Render, create a disposable demo account, or start an isolated guest workspace with synthetic sample sales data.
- Explore datasets, calculated quality statistics, SQL-backed grouping and totals, query history, and downloadable PDF reports. Public demo workspaces run deterministic calculations; they do not consume the owner's Gemini API quota.
- The owner workspace can use Gemini and LangGraph for natural-language analysis when `GOOGLE_API_KEY` is configured on Render. Keep keys server-side. AI output requires verification.
- Hosted sessions expire after 12 hours, and logout revokes the session. Demo identities have salted scrypt hashes; scoped dataset ownership protects previews, queries, conversations and reports from other workspaces. Use only non-sensitive or synthetic files.
- Free hosting uses ephemeral SQLite/DuckDB storage. Accounts, uploaded data, history and PDFs may reset on restart. Demo capacity: 40 workspaces per instance, three datasets per workspace, 1 MB / 20,000 rows / 50 columns per demo upload, 30 quick analyses and five PDF reports per dataset. This is not a durable production SaaS or a substitute for a production security audit.

The same-origin container uses `Dockerfile.hosted` and requires a 24+ byte owner password. The local PostgreSQL/Docker Compose mode remains intended for private use. Do not expose the local unauthenticated mode to the internet.

**Verification:** Run frontend `npm ci && npm run build`, backend analytics/reporting tests, and `scripts/verify-hosted.py` in a fresh disposable checkout with `APP_ENV=production HOSTED_UI=true METADATA_BACKEND=sqlite` and a private test password. The smoke suite verifies signup, guest entry, owner login, logout and re-login, ownership boundaries, report downloads and the synthetic sample's calculated totals. Live Gemini requires an actual API key.

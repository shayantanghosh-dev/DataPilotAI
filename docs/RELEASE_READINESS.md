# Release readiness checklist

Audit scope: 30 December 2026. This is an engineering portfolio release with synthetic data and free-tier hosting, not a production certification. The controls below distinguish implemented protections from remaining verification or operational work.

| Control | Evidence and remaining work |
|---|---|
| Authentication | Hosted session, scrypt password storage, 12-hour expiry, credential-free synthetic guest; local unauthenticated mode must stay private. |
| Authorization | Dataset ownership enforced for preview, history, conversations, reporting and deletion; hosted smoke verifies guest/owner isolation. |
| Input validation | Pydantic schemas, size limits and SQL validation; validation errors now avoid returning raw request inputs. |
| Database transactions | SQLAlchemy commit/rollback + upload compensation. Metadata, DuckDB and files cannot share one atomic transaction; reconcile after failures. |
| API rate limiting | Per-client login/provision limits and 180 hosted API requests/minute; process-local, not distributed. Readiness is exempt. |
| Error handling | Structured application errors, redacted validation, bounded upload response and generic internal errors. |
| Automated testing | 21 local non-PostgreSQL tests and expanded isolated hosted smoke passed; PostgreSQL-dependent suite runs in CI. |
| Secret management | Server-side Gemini and owner secrets configured in hosting; no secrets in frontend. Rotate on exposure; audit provider settings separately. |
| Dependency scanning | Weekly pip-audit workflow for hosted lockfile and Dependabot updates added. [Current audit finding](#open-dependency-advisory) remains a production-readiness blocker. |
| Database migrations | Immutable dialect-specific SQL migration snapshots, transaction lock, checksum ledger and safe adoption of a compatible legacy schema. CI exercises PostgreSQL and isolated SQLite migration tests. |
| Deployment pipeline | GitHub Actions build/test + Vercel static client / Render API; verify both deployment revisions after changes. |
| Application monitoring | GET /healthz checks metadata connection; Render logs and status. Durable alerting/SLOs not configured here. |
| Request logging | Generated request IDs, route templates, response code and elapsed time; no body, password or query string in request log. |
| Performance testing | Bounded DuckDB execution, demo row/file/report limits; hosted smoke checks contracts, not sustained load. Browser interaction budgets and repeatable synthetic 50,000-row CSV profiling regression test; no production load claim. |
| Accessibility | Password show/hide control, labeled auth fields and keyboard inputs; Chromium + axe checks for login, overview and analysis at 320, 390, 768 and 1440 px; manual assistive-technology audit remains outstanding. |
| Mobile responsiveness | Responsive workspace/login; desktop live routes previously checked. Automated browser checks at 320, 390, 768 and 1440 px. |
| Backup and recovery | Free host SQLite/DuckDB/uploads are disposable. SQLite backup/restore regression test covers metadata and migration ledger. Private PostgreSQL and DuckDB/upload files need coordinated backups and restore drills. |
| Rollback strategy | Record known-good Vercel and Render deployment IDs and schema compatibility; redeploy prior revision if smoke tests fail. |
| Code review | Reviewable changes and PR checklist. Independent human review not completed. |
| Security testing | Hosted contract exercises CSRF header, authentication, ownership denial, input redaction, throttling and AI quota isolation; not a penetration test. |

## Release and rollback checklist

1. Review the diff and dependency advisory results. Run the repository CI and all applicable isolated tests; do not deploy a failed build.
2. Record the currently working deployment revision(s), configuration names (never values), and health endpoint. For persistent data, take a backup before any migration and prove a restore on a separate disposable database.
3. Deploy the reviewed revision; smoke test anonymous access, sign-in, ownership boundaries, invalid inputs and mobile navigation with synthetic data only. Never stress-test a free public deployment.
4. Check provider logs, error frequency and response latency. On regression, restore the previous compatible deployment, verify health and test the critical journey again. Data/schema rollback must be separately planned and validated.
5. Track outstanding controls as release blockers for real production use; do not claim independent review, zero vulnerabilities, availability SLOs or tested disaster recovery without evidence.

## Open dependency advisory

The automated scan on 30 December 2026 reported Pillow 13.0.0 (transitive PDF dependency), CVE-2026-137940. The [maintainer advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9) identifies 13.1.0 as patched, but a patched PyPI release could not be verified. Application reporting uses text and tables and does not call ImageMath directly; this is not proof of absence of exploitability. The audit remains enabled and the finding is not suppressed. Track the upgrade, both lockfiles, the clean audit and report regression tests in [issue #11](https://github.com/shayantanghosh-dev/DataPilotAI/issues/11). Do not treat this portfolio deployment as approved for production use.

## Repeatable verification

Run `python -m pytest backend/tests/test_migrations.py backend/tests/test_performance.py` with the disposable metadata configuration. Migration files are under `backend/app/migrations`; do not modify an applied version. The ledger rejects checksum drift and unknown newer versions. SQLite serializes writers with BEGIN IMMEDIATE; PostgreSQL uses a transaction-scoped advisory lock. The first migration creates any missing baseline tables and checks legacy column shape before recording version 0001. Review type, foreign key and index compatibility before adopting an older production database. The browser workflow tests isolated local app startup and interactions at four widths, retains axe findings, and reports measured readiness time; this is not a full screen-reader audit or live load test. Chart.js now loads only when a chart is requested.

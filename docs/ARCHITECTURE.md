# Architecture — Budget vs Actual Variance Analysis

**What it is.** A variance workbench: budget against actual spending for 55 New York City agencies across
nine fiscal years, ranked so the lines that matter surface first, with a place to record why each
variance happened. A stranger can open the live link, pick a fiscal year, sort by the significance score,
and read the analyst note left on the line with the largest underspend.

**Live.** https://nyc-variance.vercel.app · **API docs.** https://nyc-variance.vercel.app/docs ·
**Health.** https://nyc-variance.vercel.app/api/health · **Status.** https://nyc-variance.vercel.app/status ·
**Code.** https://github.com/moamen-altanahy/nyc-variance

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| API | FastAPI on Python 3.11 (`app/main.py`) | small surface, OpenAPI for free, next to the maths |
| Variance rules | `app/logic.py`, no HTTP and no database | variance, utilisation, status and the significance score are pure functions |
| Data | `app/db.py`: Postgres in production, SQLite in tests, one `?`-placeholder dialect | the suite runs without a container |
| Hardening | `app/hardening.py`: request id, timing, security headers, gzip, one JSON error shape, write budget | once, for every route |
| Status and health | `app/portfolio_kit.py`: `/status`, `/api/health`, `/api/errors`, `/api/errors/summary` | the numbers page and the error sink are part of the app |
| UI | server-rendered HTML from `app/ui.py`, Arabic RTL | one deploy unit, usable on a phone |
| Hosting | Vercel Python runtime; Neon Postgres through `DATABASE_URL` | the repo is the deployment |

## The maths

```
variance_musd = budget - actual        (positive = spending under budget)
variance_pct  = variance / budget * 100
utilisation   = actual / budget * 100
status        = within if |variance_pct| <= 5, else over / under by sign
significance  = 50 × (rank by |amount|) + 50 × (rank by |percent|)     0 = most significant
```

Ranking by amount alone hides a line that overspent by 161.9%; ranking by percent alone hides a 663.8 M$
underspend. The score averages the two ranks, which is why both appear near the top.

## Data model

| Table | Carries |
| --- | --- |
| `budget_lines` | one row per agency-year: agency code and name, fiscal year, budget, actual |
| `notes` | the analyst's reason for a variance, against an agency and a year |
| `audit_log` | every note written, with actor and request id |
| `error_events` | browser and server errors with the request id |

Invariants: a note must name a real agency-year; variance, utilisation, status and significance are
computed at read time from `budget_lines`, so nothing can drift; an agency-year with no matched budget
line is not shown as a variance of zero.

## Routes

- `GET /` the app; `GET /api/health`; `GET /status`; `GET /status.json`
- `GET /api/years`, `GET /api/variance`, `GET /api/variance.csv`, `GET /api/agency/{code}`
- `GET /api/notes`, `POST /api/notes`
- `POST /api/errors`, `GET /api/errors/summary`
- guided demo: `GET /demo`, `GET /demo/refuse`, `POST /demo/write`, `GET /demo/audit`, `GET /demo/limited`

## Where the numbers on the status page come from

CI starts Postgres 16, seeds, runs the suite with coverage, starts the app, runs `tests/e2e.py`, the load
test (300 requests, concurrency 15, p95 budget 2000 ms) and the backup/restore drill, then
`scripts/status_report.py` writes `status.json`, which `/status` renders and CI commits back to `main`.

## Known limits

- No staging deployment with its own database.
- In-process write budget, per serverless instance.
- Cold start on the free plan.
- The extract keeps an agency-year only when the same appropriation units appear in both the budget
  report and the following year's actual report, so 3,316 published rows become 321 comparable ones; the
  scope caveat is in `data/SOURCE.md`.

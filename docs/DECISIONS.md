# Technical decisions — NYC Variance

Format: what was chosen, what was rejected, why, and what it costs. The file that carries each decision
is named so the reader can check it.

## D-001 — Rank by two ranks, not by one number

**Chosen.** `significance = 50 × (rank by |amount|) + 50 × (rank by |percent|)`, computed in
`app/logic.py`, with 0 the most significant.
**Rejected.** Sorting by amount, or by percent, or a hand-picked weighted score.
**Why.** Either single sort hides the other kind of problem: the largest underspend (663.8 M$) and the
worst overspend (161.9%) both matter, and a manager who sees only one list trusts the wrong one. Ranks
are scale-free, so a $2 M agency and a $2 B agency can be compared.
**Cost.** The score is not a dollar figure and cannot be summed; it is an ordering, and the table shows
the raw variance next to it so the reader can disagree.

## D-002 — An agency-year is kept only when the appropriation units match

**Chosen.** A row survives the extract only when the same appropriation units are reported in the budget
report and in the following year's actual report; 3,316 published rows become 321 agency-years over 55
agencies, FY2016–FY2025.
**Rejected.** Pairing every budget row with whatever actual row shares its agency and year.
**Why.** A partial budget compared with a full expenditure produces a variance that looks like a finding
and is an artefact of the report structure.
**Cost.** Coverage is narrower than the published data, and the excluded agencies are simply absent
rather than shown as zero.

## D-003 — Variance is derived at read time

**Chosen.** Variance, percent, utilisation and status are computed from `budget_lines` per request.
**Rejected.** Storing computed columns.
**Why.** One source of truth; a stored derived column drifts the first time the definition changes, and
the definition here (a ±5% band) is a decision, not a fact.
**Cost.** Every read pays for the arithmetic; the measured p95 is on the status page (89.7 ms in the CI
load test).

## D-004 — Notes are rows with an audit trail

**Chosen.** `POST /api/notes` writes a note against an agency and year, plus an `audit_log` row with the
actor and the request id; `GET /api/notes` lists them.
**Rejected.** A single editable text field per agency-year.
**Why.** "Why did this line move" is the most valuable text in a variance review, and it has to keep its
author and its time.
**Cost.** The notes list grows, and there is no edit yet: a correction is a second note.

## D-005 — One SQL dialect for Postgres and SQLite

**Chosen.** `app/db.py` runs the same `?`-placeholder statements on Postgres (Neon) and SQLite (tests).
**Rejected.** A Postgres-only test setup.
**Why.** The maths is what needs testing, and `pytest -q` should run with nothing installed.
**Cost.** No engine-specific SQL, and each query is checked on both.

## D-006 — The write budget is in-process

**Chosen.** A rolling window per client address in `app/hardening.py`, limit from `RATE_LIMIT`.
**Rejected.** Redis counters.
**Why.** It exists to stop a script filling the database, not to be a quota.
**Cost.** Per instance on a serverless host, written down rather than hidden.

## D-007 — The status numbers are a file CI writes

**Chosen.** `scripts/status_report.py` reads coverage, pytest, load and drill output and writes
`status.json`; `/status` renders it and CI commits it back.
**Rejected.** Typed numbers.
**Why.** The page must describe the run that produced the deployment, with the run link.
**Cost.** CI needs write permission, and the status commit itself deploys.

## D-006 — search_path stays at the server default

**Chosen:** connect to Postgres without a startup `options` parameter.
**Rejected:** pinning `search_path=public` through `options="-c search_path=public"`.
**Why:** the deployed database is Neon through its PgBouncer pooler, which rejects a `search_path`
startup parameter outright ("unsupported startup parameter in options: search_path"). The pin would
have turned every health check and every query into a connection error on the live deployment, and a
session-level `SET` instead would leak onto other clients' pooled connections. The schema is owned by
the app and there is no second schema to shadow `public`, so the default is the safer setting here.
Found by running the integration suite against the staging database, not by reading the code.

## Limits of the free tier

- No staging deployment with its own database.
- In-process write budget, per instance.
- Cold starts on the free plan.
- Free Neon Postgres has no managed backup: the restore drill in CI plus a `pg_dump` is the story, in
  `docs/RUNBOOK.md`.

## The dashboard reads a second NYC dataset, not a derived one

**Decision:** the dashboard's fact table comes from *Capital Projects Dashboard* (`fb86-vt7u`),
not from the expense series the rest of the app uses.
**Why:** the expense series has no borough, no programme and no sub-annual report. The brief asks
for a drill by region and by product with a real target; deriving borough or quarter from an
agency total would be invented data, and inventing data is the one thing this project does not do.
Both datasets are real, both are documented in `data/SOURCE.md`, and the app says which one each
view reads.

## A quarter resolves to the nearest published report

**Decision:** `resolve_period()` picks the latest report on or before the quarter's end and returns
`exact: false` when it had to step back.
**Why:** the City publishes a few times a year. Pretending every quarter has its own figures, or
hiding the ones that do not, would both mislead. The page prints which report the numbers are from.

## The 60,000-row fact table is loaded by the app, once, under a lock

**Decision:** `capital.ensure_seeded()` loads the committed gzip on the first request, inside a
Postgres advisory lock, using `COPY`.
**Why:** the deployment has no shell and no migration step, and inserting 60,000 rows one statement
at a time over a pooled Neon connection is the difference between a two-second first request and a
timeout. `COPY` takes about a second; the advisory lock stops two cold instances loading it twice.

## No .pbix file, and the page says so

**Decision:** ship the star schema as five CSVs plus a bilingual rebuild guide at `/powerbi`.
**Why:** a real `.pbix` needs Power BI Desktop, which does not run on the Linux host that builds
this. A hand-made file that opens with broken relationships would be worse than no file.

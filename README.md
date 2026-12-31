# تحليل الانحراف — Budget vs Actual Variance Analysis

A variance workbench: budget against actual spending for 55 New York City agencies across
nine fiscal years, ranked so the lines that matter surface first, with a place to record why
each variance happened.

**Live app:** <https://nyc-variance.vercel.app> · **API docs:** <https://nyc-variance.vercel.app/docs>

**فيديو عربي (دقيقتان):** [docs/walkthrough-video.mp4](docs/walkthrough-video.mp4) · **دراسة الحالة (عربي/إنجليزي):** [docs/case-study.pdf](docs/case-study.pdf)

**Two-minute Arabic walkthrough:** [docs/walkthrough-video.mp4](docs/walkthrough-video.mp4) · **One-page case study (Arabic + English):** [docs/case-study.pdf](docs/case-study.pdf)

![Variance table](docs/screenshots/01-variance-mobile.png)

## What it does

| Area | What you get |
| --- | --- |
| Variance table | Every agency-year with budget, actual, variance in dollars, variance in percent, utilisation and a status (over / under / within +-5%). |
| Ranking | A significance score that combines the rank by amount with the rank by percent, so a 663.8 $M underspend and a 161.9% overspend both surface. Sorting by either ranking alone hides one of them. |
| Drill-down | Tap a row to see that agency's whole series year by year. |
| Analyst notes | Write the reason for a variance against an agency and year; notes are saved in Postgres and listed in their own tab. |
| Filters | Fiscal year, agency search, status and sort, all applied server-side. |

## The maths

```
variance_musd = budget - actual          (positive = spending under budget)
variance_pct  = variance / budget * 100
utilisation   = actual / budget * 100
status        = within if |variance_pct| <= 5, else over/under by the sign
significance  = 50 * (rank by |amount|) + 50 * (rank by |percent|)     0 = most significant
```

## Data

NYC Open Data, *Mayor's Management Report Spending and Budget* (`2jrp-puwz`): 3,316 published
rows, reduced to 321 agency-years covering 55 agencies, FY2016-FY2025. An agency-year is
kept only when the same appropriation units are reported in both the budget report and the
following year's actual report, so no line compares a partial budget with a full expenditure. Budget for a year and
the actual for the same year sit in adjacent reports, so the extract pairs them; the exact
pandas code and the scope caveat are in [`data/SOURCE.md`](data/SOURCE.md).

## Architecture

```
browser (Arabic RTL UI) --> FastAPI (app/main.py) --> app/logic.py   variance, ranking, validation
                                  |                        |
                                  +--> app/db.py ----------+--> Postgres (Neon) / SQLite (tests)
```

`app/logic.py` holds the variance and ranking maths with no HTTP and no database, which is why
the tests run without a server.

## Run it locally

```bash
pip install -r requirements.txt
python -m app.seed data/nyc_budget_vs_actual.csv
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q
```

Checks the variance sign and percentage, the +-5% tolerance boundary, that the significance
score lifts both the largest amount and the largest percentage above a boring line, the summary
totals, note validation, and the shape of the real dataset (321 rows, 55 agencies).

## API

| Endpoint | What it returns |
| --- | --- |
| `GET /api/health` | rows, agencies, year range |
| `GET /api/years` | fiscal years available |
| `GET /api/variance?year=&q=&status=&sort=` | summary plus ranked lines |
| `GET /api/agency/{code}` | one agency's series and its notes |
| `GET /api/notes?year=` | saved analyst notes |
| `POST /api/notes` | save a note for an agency-year |

## The dashboard (`/dashboard`)

A dark, bilingual analytics view over New York City's capital projects reporting: a radial gauge
of spend against the budget target, KPI tiles, a drill panel by borough and by category, a phase
breakdown, a trend across the eleven published reports, and a table that follows the drill.
Every figure is a SQL aggregate over `cap_fact` served by `/api/dash/*`; the page ships no data.

| Endpoint | What it returns |
| --- | --- |
| `GET /api/dash/meta` | source, reporting periods, years, quarters, boroughs, latest totals |
| `GET /api/dash/summary?fy=&q=&borough=&category=` | KPIs for the period, the previous report, `exact` |
| `GET /api/dash/breakdown?by=borough\|category\|phase` | budget, spend, variance, share per key |
| `GET /api/dash/projects?sort=&limit=` | the project table behind the drill |
| `GET /api/dash/margin` | category margin table |
| `GET /api/dash/trend` | one point per published report |
| `GET /api/dash/powerbi/{fact_capital_budget,dim_date,dim_borough,dim_agency,dim_category}.csv` | star schema export |

`/powerbi` is the bilingual rebuild guide for Power BI Desktop. There is no `.pbix`: one needs
Power BI Desktop, which does not run on the Linux host that builds this, and the page says so.

Source of the fact table: `data/SOURCE.md`; the extract is `scripts/extract_capital.py`.

## The star schema, as CSV

`data/star/` holds the model a BI tool loads: `fact_capital`, `fact_budget`, `dim_project`,
`dim_agency` and `dim_date`. They are written by `python -m scripts.export_star`, which reads the
same database the app reads, and `data/star/README.md` states the grain and the keys.

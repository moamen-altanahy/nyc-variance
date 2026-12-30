# Source of the data

`nyc_budget_vs_actual.csv` is built from one public dataset:

- **Publisher:** NYC Open Data (City of New York)
- **Dataset:** *Mayor's Management Report Spending and Budget*, id `2jrp-puwz`
- **URL:** <https://data.cityofnewyork.us/City-Government/Mayor-s-Management-Report-Spending-and-Budget/2jrp-puwz>
- **Download used:** <https://data.cityofnewyork.us/resource/2jrp-puwz.csv?$limit=20000> (3,316 rows)
- **Retrieved:** 2026-12-04
- **Units:** millions of dollars, as published

## How the extract was made

Each row of the source reports the **modified budget of the reporting year** and the
**expenditure of the previous year**. The budget and the actual for the same fiscal year
therefore sit in two adjacent reports: the budget for FY *Y* comes from the report of
year *Y*, and the actual for FY *Y* comes from the report of year *Y+1*.

An agency-year is kept only when the **same set of appropriation units** is reported with a
value in both the budget report and the following year's actual report. Without that rule a
report that leaves a unit blank (several FY2017-FY2020 rows do) produces a variance that
compares a partial budget with a complete expenditure, which is not a variance at all.

```python
m = pd.read_csv("mmr_raw.csv", dtype=str)                       # full dataset, 3,316 rows
m["budget"] = pd.to_numeric(m.modified_budget_current_fy, errors="coerce")
m["prev_actual"] = pd.to_numeric(m.expenditures_previous_fy, errors="coerce")
g = m.groupby(["agency_code", "agency_name", "reporting_fiscal_year"], as_index=False).agg(
    budget=("budget", "sum"), prev_actual=("prev_actual", "sum"))
# budget for Y from report Y, actual for Y from report Y+1
```

## What the extract contains

| Measure | Value |
| --- | --- |
| Agency-year pairs | 321 |
| Agencies | 55 |
| Fiscal years | 2016-2025 |
| Total budget | 321,392.2 $M |
| Total actual | 312,301.7 $M |

## Scope note

This dataset covers the agencies that appear in the Mayor's Management Report. Its totals are
**not** comparable to the all-funds *Expense Actuals* dataset (`7yay-m4ae`), which includes
debt service, pensions and reserves; for FY2017 that series totals about 168,000 $M against
28,776 $M here. The comparison in this app is always budget against actual inside the same
reporting series, so the scope mismatch does not affect any variance shown.

---

# Second source: the capital budget dashboard

The dashboard at `/dashboard` reads a second public dataset, because the Mayor's Management
Report above is an agency-level expense series: it has no borough, no programme and no
monthly or quarterly report, so a region-and-product drill built on it would have to invent
those dimensions. This one has them.

- **Publisher:** NYC Open Data (City of New York)
- **Dataset:** *Capital Projects Dashboard - Citywide Budget and Schedule*, id `fb86-vt7u`
- **URL:** <https://data.cityofnewyork.us/City-Government/Capital-Projects-Dashboard-Citywide-Budget-and-Sc/gyhf-rsr3>
- **Download used:** <https://data.cityofnewyork.us/resource/fb86-vt7u.csv?$limit=100000&$order=reporting_period> (62,354 rows)
- **Retrieved:** 2026-12-30
- **Units:** dollars, as published

## What the extract does

`scripts/extract_capital.py` builds `data/capital_budget_fact.csv.gz` (committed, ~2 MB gzipped).
Grain: one row per project (`fms_id`) per reporting period.

1. A budget line reported twice keeps its **highest** reported value, so a line is never summed twice.
2. The project's budget lines are then **summed** into the project-period row. The lines carry
   their own spend, which is why they are summed rather than maxed: 270 of the 306 multi-line
   project-periods report different spend per line.
3. `fiscal_year` and `fiscal_quarter` are **derived from the reporting period** in `app/capital.py`
   (`fiscal()`), never read from a file: the City's fiscal year runs July-June, so `202305` is
   FY2023 Q4 and `202309` is FY2024 Q1.
4. A row with no borough, agency or category is kept with the value `Unspecified` rather than dropped:
   it is 481 of 62,354 source rows and removing it would make the totals disagree with the source.

| Measure | Value |
| --- | --- |
| Source rows | 62,354 |
| Fact rows | 60,473 |
| Projects | 8,503 |
| Reporting periods | 11 (202305 - 202609) |
| Latest period | 202609: 5,608 projects, $160.1B budget, $44.3B spend to date (27.7%) |

## The reporting cadence, and what a quarter means

The City publishes this dashboard a few times a year (roughly May, September and January), not
every quarter. A fiscal quarter with no report of its own therefore resolves to the latest report
published on or before that quarter's end, and the API returns `exact: false` so the page prints
"figures are from <period>" instead of claiming a quarter it does not have.

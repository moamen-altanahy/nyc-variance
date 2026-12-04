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

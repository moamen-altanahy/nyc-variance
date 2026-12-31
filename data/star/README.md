# The star schema, exported from the database

These files are written by `scripts/export_star.py` reading the tables the app itself reads. They
are not typed by hand, and they are regenerated, not edited:

    python -m app.seed          # build the database (or point DATABASE_URL at the deployment)
    python -m scripts.export_star

| file | grain | keys |
| --- | --- | --- |
| `fact_capital.csv` | one capital project, in one reporting period | `fms_id` → `dim_project`, `period` → `dim_date` |
| `fact_budget.csv` | one agency, in one fiscal year | `agency_code` → `dim_agency`, `fiscal_year` → `dim_date` (via any period of that year) |
| `dim_project.csv` | one capital project | `fms_id` |
| `dim_agency.csv` | one agency | `agency_code` |
| `dim_date.csv` | one reporting period | `period` (`yyyymm`), with its fiscal year and quarter |

Money is in US dollars in the capital facts and in millions of dollars in `fact_budget`, which is
how the source reports each series; `SOURCE.md` in `data/` says where both came from.

A Power BI model wants `fact_capital` related to `dim_project` on `fms_id` and to `dim_date` on
`period`, and `fact_budget` related to `dim_agency` on `agency_code`. The fiscal year and quarter
are carried on the fact as well, so a slicer works without a join.

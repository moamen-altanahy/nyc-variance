"""Export the dashboard's star schema from the database, as CSV a BI tool can load.

This is not a hand-written sample. It reads the same tables the app reads and writes them in the
shape a Power BI model wants: one fact per business event, and a dimension per thing you filter by.

    python -m scripts.export_star              # writes data/star/
    python -m scripts.export_star --out /tmp/x # somewhere else

The grain of each fact is in data/star/README.md, next to the files it describes.
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so `python scripts/export_star.py` works as well as -m
    sys.path.insert(0, str(ROOT))

from app.db import Database  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "star"

# One query per file, in dependency order: dimensions first, then the facts that point at them.
# A dimension is written from what the facts actually reference, so the model never carries a key
# with no row behind it.
FILES: list[tuple[str, str]] = [
    ("dim_date", """
        SELECT period, fiscal_year, fiscal_quarter, period_end
        FROM dim_date ORDER BY period
    """),
    ("dim_agency", """
        SELECT agency_code, agency_name
        FROM (SELECT agency_code, MAX(agency_name) AS agency_name
              FROM budget_lines GROUP BY agency_code) AS a
        ORDER BY agency_code
    """),
    ("dim_project", """
        SELECT fms_id, project_name, agency, borough, category, phase
        FROM (SELECT fms_id, MAX(project_name) AS project_name, MAX(agency) AS agency,
                     MAX(borough) AS borough, MAX(category) AS category, MAX(phase) AS phase
              FROM cap_fact GROUP BY fms_id) AS p
        ORDER BY fms_id
    """),
    ("fact_budget", """
        SELECT agency_code, fiscal_year, budget_musd, actual_musd, units_compared
        FROM budget_lines ORDER BY fiscal_year, agency_code
    """),
    ("fact_capital", """
        SELECT fms_id, period, fiscal_year, fiscal_quarter, budget_usd, spend_usd
        FROM cap_fact ORDER BY period, fms_id
    """),
]


def export(db: Database, out: Path) -> dict:
    """Write every table above and return the row count written for each."""
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, sql in FILES:
        rows = db.query(sql)
        path = out / f"{name}.csv"
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if rows:
                writer.writerow(list(rows[0].keys()))
                for row in rows:
                    writer.writerow([row[key] for key in rows[0].keys()])
            else:  # a header is still worth having: an empty file looks like a failure
                writer.writerow([c.strip() for c in sql.split("SELECT", 1)[1].split("FROM", 1)[0].split(",")])
        counts[name] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the star schema as CSV")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="directory to write the CSVs into")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    db = Database()
    counts = export(db, Path(args.out))
    if not args.quiet:
        for name, n in counts.items():
            print(f"{name}: {n} rows")
    if not counts.get("fact_capital") and not counts.get("fact_budget"):
        print("no fact rows: the database is empty, so the export would be a set of headers", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

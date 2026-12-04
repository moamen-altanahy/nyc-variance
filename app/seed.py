"""Load the NYC budget-versus-actual series into the database.

    python -m app.seed data/nyc_budget_vs_actual.csv

Source: NYC Open Data, "Mayor's Management Report Spending and Budget" (2jrp-puwz).
Each row reports the modified budget of the reporting year and the expenditure of the
previous year, so the budget and the actual for the same fiscal year sit in two adjacent
reports; seed.py pairs them. See data/SOURCE.md.
"""
import csv
import os
import sys

from .db import Database, init_db

CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "nyc_budget_vs_actual.csv")


def read_lines(path=CSV_PATH):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append({
                "agency_code": row["agency_code"],
                "agency_name": row["agency_name"],
                "fiscal_year": row["fiscal_year"],
                "budget_musd": float(row["budget_musd"]),
                "actual_musd": float(row["actual_musd"]),
                "units_compared": int(row.get("units_compared") or 0),
            })
    return rows


def seed(db, path=CSV_PATH):
    db.execute("DROP TABLE IF EXISTS budget_lines")
    init_db(db)
    rows = read_lines(path)
    db.executemany(
        "INSERT INTO budget_lines (agency_code, agency_name, fiscal_year, budget_musd, actual_musd, units_compared)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        [(r["agency_code"], r["agency_name"], r["fiscal_year"], r["budget_musd"], r["actual_musd"], r["units_compared"]) for r in rows],
    )
    return len(rows)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else CSV_PATH
    database = Database()
    print(f"seeded {seed(database, path)} budget lines into {'postgres' if database.pg else database.sqlite_path}")

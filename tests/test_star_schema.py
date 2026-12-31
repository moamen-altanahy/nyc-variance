"""The star schema is exported from the database, and its keys hold.

A model is only usable if every fact row points at a dimension row that exists, so that is what
this checks: the export runs against a database built from the repository's own data, the counts
match that database, no key is orphaned, and the files committed in data/star are that export.
"""
import csv
from pathlib import Path

import pytest

from app.db import Database
from app.seed import seed
from scripts.export_star import export


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    """A database built from the repository's data, so the export has something real to read."""
    path = tmp_path_factory.mktemp("star") / "star.db"
    database = Database(sqlite_path=str(path))
    seed(database)
    return database


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_the_export_writes_one_row_per_row_in_the_database(db, tmp_path):
    counts = export(db, tmp_path)
    assert counts["fact_capital"] == db.query("SELECT COUNT(*) AS n FROM cap_fact")[0]["n"]
    assert counts["fact_budget"] == db.query("SELECT COUNT(*) AS n FROM budget_lines")[0]["n"]
    assert counts["dim_project"] == db.query("SELECT COUNT(DISTINCT fms_id) AS n FROM cap_fact")[0]["n"]
    assert counts["dim_agency"] == db.query("SELECT COUNT(DISTINCT agency_code) AS n FROM budget_lines")[0]["n"]
    assert counts["dim_date"] == db.query("SELECT COUNT(*) AS n FROM dim_date")[0]["n"]


def test_every_fact_key_has_its_dimension_row(db, tmp_path):
    export(db, tmp_path)
    projects = {r["fms_id"] for r in _read(tmp_path / "dim_project.csv")}
    periods = {r["period"] for r in _read(tmp_path / "dim_date.csv")}
    agencies = {r["agency_code"] for r in _read(tmp_path / "dim_agency.csv")}

    capital = _read(tmp_path / "fact_capital.csv")
    assert capital, "the capital fact is empty"
    assert {r["fms_id"] for r in capital} <= projects
    assert {r["period"] for r in capital} <= periods

    budget = _read(tmp_path / "fact_budget.csv")
    assert budget, "the budget fact is empty"
    assert {r["agency_code"] for r in budget} <= agencies


def test_the_committed_files_are_that_export(db, tmp_path):
    """data/star is the export, not a sample: same columns, same row counts."""
    counts = export(db, tmp_path)
    committed = Path(__file__).resolve().parents[1] / "data" / "star"
    for name, n in counts.items():
        fresh = _read(tmp_path / f"{name}.csv")
        shipped = _read(committed / f"{name}.csv")
        assert list(shipped[0].keys()) == list(fresh[0].keys()), f"data/star/{name}.csv has the wrong columns"
        assert len(shipped) == n, f"data/star/{name}.csv is stale: {n} rows in the database"

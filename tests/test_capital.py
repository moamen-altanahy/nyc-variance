"""The capital fact table: how the City's CSV becomes rows, and what the aggregates must add up to.

The numbers these tests check are the dashboard's promises: a budget line reported twice is not
counted twice, a quarter with no report resolves to the latest one that exists, and every
breakdown adds up to the summary it is a breakdown of.
"""
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

from app import capital  # noqa: E402
from app.db import Database, init_db  # noqa: E402

RAW = (HERE / "tests" / "fixtures" / "capital_raw_sample.csv").read_text(encoding="utf-8")
FACT = HERE / "tests" / "fixtures" / "capital_sample.csv"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = tmp_path_factory.mktemp("capital") / "cap.db"
    handle = Database(url="", sqlite_path=str(path))
    init_db(handle)
    capital.seed(handle, path=FACT)
    return handle


def test_fiscal_year_runs_july_to_june():
    assert capital.fiscal("202305") == (2023, 4)   # May 2023 closes FY2023 Q4
    assert capital.fiscal("202309") == (2024, 1)   # Sep 2023 opens FY2024
    assert capital.fiscal("202401") == (2024, 3)   # Jan 2024 is FY2024 Q3 (Jul-Sep is Q1)
    assert capital.fiscal("202506") == (2025, 4)   # Jun 2025 closes FY2025


def test_a_repeated_budget_line_is_not_counted_twice():
    _rows, facts = capital.build_facts(RAW)
    p1 = [f for f in facts if f["fms_id"] == "P1" and f["period"] == "202505"][0]
    # 600,000 + 400,000 across two lines; the second line is in the file twice and must not
    # become 800,000
    assert p1["budget_usd"] == 1_000_000
    assert p1["spend_usd"] == 500_000


def test_a_missing_borough_or_agency_keeps_its_row():
    _rows, facts = capital.build_facts(RAW)
    p9 = [f for f in facts if f["fms_id"] == "P9"][0]
    assert p9["borough"] == "Unspecified"
    assert p9["agency"] == "Unspecified"
    assert p9["category"] == "Unspecified"


def test_rows_without_a_project_id_are_dropped():
    raw = RAW + "\n202505,DEP,,100,50,nameless,Design,Queens,Q-1,LIBRARIES\n"
    _rows, facts = capital.build_facts(raw)
    assert all(f["fms_id"] for f in facts)


def test_seed_loads_the_fact_and_the_date_dimension(db):
    assert db.query("SELECT COUNT(*) AS n FROM cap_fact")[0]["n"] == 9
    dates = db.query("SELECT period, fiscal_year, fiscal_quarter, period_end FROM dim_date ORDER BY period")
    assert [d["period"] for d in dates] == ["202505", "202509"]
    assert dates[0]["fiscal_year"] == 2025 and dates[0]["fiscal_quarter"] == 4
    assert dates[1]["fiscal_year"] == 2026 and dates[1]["fiscal_quarter"] == 1
    assert dates[1]["period_end"] == "2025-09-30"


def test_latest_period_is_the_default(db):
    row, rows, exact = capital.resolve_period(db)
    assert row["period"] == "202509" and exact is True and len(rows) == 2


def test_a_quarter_with_its_own_report_is_exact(db):
    row, _rows, exact = capital.resolve_period(db, 2026, 1)
    assert row["period"] == "202509" and exact is True


def test_a_quarter_without_a_report_steps_back_and_says_so(db):
    # FY2026 Q2 (Oct-Dec 2025) has no report of its own; the answer is the last report before it
    row, _rows, exact = capital.resolve_period(db, 2026, 2)
    assert row["period"] == "202509"
    assert exact is False, "the page must be able to say the figures are from an earlier report"


def test_summary_is_budget_minus_spend(db):
    s = capital.summary(db, "202509")
    assert s["budget"] == pytest.approx(2_800_000)
    assert s["spend"] == pytest.approx(1_970_000)
    assert s["remaining"] == pytest.approx(s["budget"] - s["spend"])
    assert s["over_budget"] == 1  # the bridge is past its budget
    assert s["spend_pct"] == pytest.approx(round(s["spend"] / s["budget"] * 100, 2))


def test_breakdown_adds_up_to_the_summary(db):
    total = capital.summary(db, "202509")
    for by in ("borough", "category"):
        rows = capital.breakdown(db, "202509", by)
        assert sum(r["budget"] for r in rows) == pytest.approx(total["budget"])
        assert sum(r["spend"] for r in rows) == pytest.approx(total["spend"])
        assert sum(r["projects"] for r in rows) == total["projects"]


def test_breakdown_folds_the_tail_into_other(db):
    rows = capital.breakdown(db, "202509", "borough", limit=2)
    assert len(rows) == 2
    assert rows[-1]["key"] == "__other__"
    assert sum(r["budget"] for r in rows) == pytest.approx(capital.summary(db, "202509")["budget"])


def test_breakdown_rejects_an_unknown_dimension(db):
    with pytest.raises(ValueError):
        capital.breakdown(db, "202509", "agency")


def test_projects_can_be_filtered_by_borough(db):
    rows = capital.projects(db, "202509", borough="Brooklyn")
    assert rows and {r["borough"] for r in rows} == {"Brooklyn"}
    assert rows[0]["fms_id"] == "P2"


def test_trend_covers_every_period(db):
    rows = capital.trend(db)
    assert [r["period"] for r in rows] == ["202505", "202509"]
    assert rows[-1]["spend_pct"] > rows[0]["spend_pct"]


def test_star_schema_export_carries_a_bom_and_every_row(db):
    columns, rows = capital.star_schema_csv(db, "fact_capital_budget")
    body = capital.csv_bytes(columns, rows)
    assert body.startswith("\ufeff".encode("utf-8"))
    assert len(rows) == 9
    cols, brows = capital.star_schema_csv(db, "dim_borough")
    assert cols == ["borough", "borough_ar"]
    assert {r[0] for r in brows} >= {"Manhattan", "Brooklyn", "Bronx"}


def test_star_schema_rejects_an_unknown_table(db):
    with pytest.raises(KeyError):
        capital.star_schema_csv(db, "dim_nope")

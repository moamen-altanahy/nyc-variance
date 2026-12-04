import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import logic
from app.seed import read_lines

ROWS = [
    {"agency_code": "001", "agency_name": "Big overspend", "fiscal_year": "2020", "budget_musd": 1000.0, "actual_musd": 1200.0},
    {"agency_code": "002", "agency_name": "Small overspend", "fiscal_year": "2020", "budget_musd": 10.0, "actual_musd": 16.0},
    {"agency_code": "003", "agency_name": "On budget", "fiscal_year": "2020", "budget_musd": 100.0, "actual_musd": 103.0},
    {"agency_code": "004", "agency_name": "Saving", "fiscal_year": "2020", "budget_musd": 500.0, "actual_musd": 400.0},
]


def test_variance_sign_and_percent():
    m = logic.line_metrics(ROWS[0])
    assert m["variance_musd"] == -200.0
    assert m["variance_pct"] == -20.0
    assert m["utilisation_pct"] == 120.0
    assert m["status"] == "over"


def test_tolerance_boundary_is_inclusive():
    within = logic.line_metrics({"agency_code": "9", "agency_name": "x", "fiscal_year": "2020",
                                 "budget_musd": 100.0, "actual_musd": 105.0})
    assert within["variance_pct"] == -5.0
    assert within["status"] == "within"
    outside = logic.line_metrics({"agency_code": "9", "agency_name": "x", "fiscal_year": "2020",
                                  "budget_musd": 100.0, "actual_musd": 105.1})
    assert outside["status"] == "over"


def test_significance_ranks_amount_and_percent_together():
    lines = logic.rank_lines(ROWS)
    by_name = {l["agency_name"]: l for l in lines}
    # the biggest amount and the biggest percentage both score near the top
    assert by_name["Big overspend"]["significance"] < by_name["On budget"]["significance"]
    assert by_name["Small overspend"]["significance"] < by_name["On budget"]["significance"]
    assert by_name["On budget"]["significance"] == 100.0


def test_summary_totals():
    lines = logic.rank_lines(ROWS)
    s = logic.summary(lines)
    assert s["budget_musd"] == 1610.0
    assert s["actual_musd"] == 1719.0
    assert s["variance_musd"] == -109.0
    assert s["over_lines"] == 2
    assert s["under_lines"] == 1
    assert s["within_lines"] == 1


def test_note_validation():
    assert not logic.validate_note({"agency_code": "001", "fiscal_year": "2020", "body": "ab"})["ok"]
    assert logic.validate_note({"agency_code": "001", "fiscal_year": "2020", "body": "زيادة في عقود الصيانة"})["ok"]


def test_real_dataset():
    rows = read_lines()
    assert len(rows) == 321
    assert len({r["agency_code"] for r in rows}) == 55
    lines = logic.rank_lines(rows)
    s = logic.summary(lines)
    assert s["lines"] == 321
    assert s["budget_musd"] > 300000
    assert all(l["status"] in ("over", "under", "within") for l in lines)

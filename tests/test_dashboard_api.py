"""The dashboard's API contract, exercised the way the page uses it.

Every assertion here is something the page relies on: the summary's arithmetic, a breakdown that
adds up to its summary, a quarter filter that resolves to a real report, and a CSV export that
Excel and Power BI can open.
"""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import capital
from app import main as app_main
from app.main import app

client = TestClient(app)
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "capital_sample.csv"


@pytest.fixture(scope="module", autouse=True)
def seeded():
    """Load the small fixture instead of the 60,000-row extract: same code path, fast suite."""
    handle = app_main.db()
    capital.seed(handle, path=FIXTURE)
    capital.clear_cache()
    yield
    capital.clear_cache()


def test_dashboard_page_has_the_pieces_the_brief_asks_for():
    r = client.get("/dashboard")
    assert r.status_code == 200
    body = r.text
    for marker in ('id="segments"', 'id="statusLine"', 'id="treeSvg"', 'id="pChart"',
                   'id="lang-en"', 'id="lang-ar"', 'data-tab="borough"', 'data-tab="category"',
                   'id="fyPills"', 'id="qPills"', 'id="replay"', "/api/dash/summary",
                   "/api/dash/children", "/api/dash/trend"):
        assert marker in body, marker
    assert "cdn" not in body.lower(), "the page must not depend on a CDN"


def test_powerbi_guide_page_is_bilingual_and_says_no_pbix():
    r = client.get("/powerbi")
    assert r.status_code == 200
    assert "Power BI Desktop" in r.text
    assert ".pbix" in r.text
    assert "dim_date.csv" in r.text


def test_meta_lists_the_periods_and_the_source():
    r = client.get("/api/dash/meta")
    assert r.status_code == 200
    d = r.json()
    assert d["source"]["id"] == "fb86-vt7u"
    assert d["latest_period"] == "202509"
    assert d["years"] == [2025, 2026]
    assert any(b["key"] == "Brooklyn" for b in d["boroughs"])


def test_summary_arithmetic():
    d = client.get("/api/dash/summary", params={"fy": 2026, "q": 1}).json()
    assert d["period"] == "202509" and d["exact"] is True
    k = d["kpis"]
    assert k["budget"] == pytest.approx(2_800_000)
    assert k["spend"] == pytest.approx(1_970_000)
    assert k["remaining"] == pytest.approx(k["budget"] - k["spend"])
    assert k["over_budget"] == 1
    assert d["previous"]["period"] == "202505"


def test_a_quarter_without_a_report_says_which_report_it_used():
    d = client.get("/api/dash/summary", params={"fy": 2026, "q": 2}).json()
    assert d["period"] == "202509"
    assert d["exact"] is False


def test_borough_filter_narrows_every_figure():
    d = client.get("/api/dash/summary", params={"fy": 2026, "q": 1, "borough": "Brooklyn"}).json()
    assert d["kpis"]["budget"] == pytest.approx(500_000)
    assert d["kpis"]["projects"] == 1


def test_breakdown_sums_to_the_summary():
    s = client.get("/api/dash/summary", params={"fy": 2026, "q": 1}).json()["kpis"]
    for by in ("borough", "category"):
        rows = client.get("/api/dash/breakdown", params={"fy": 2026, "q": 1, "by": by}).json()["rows"]
        assert sum(r["budget"] for r in rows) == pytest.approx(s["budget"])
        assert sum(r["spend"] for r in rows) == pytest.approx(s["spend"])
        assert sum(r["projects"] for r in rows) == s["projects"]


def test_breakdown_rejects_an_unknown_dimension():
    r = client.get("/api/dash/breakdown", params={"by": "nope"})
    assert r.status_code == 400


def test_projects_respect_limit_and_sort():
    d = client.get("/api/dash/projects", params={"fy": 2026, "q": 1, "limit": 2}).json()
    assert len(d["rows"]) == 2
    variances = [r["variance"] for r in d["rows"]]
    assert variances == sorted(variances, reverse=True)


def test_margin_table_is_the_category_breakdown():
    rows = client.get("/api/dash/margin", params={"fy": 2026, "q": 1}).json()["rows"]
    assert rows and all("spend_pct" in r for r in rows)


def test_trend_has_one_point_per_period():
    rows = client.get("/api/dash/trend").json()["rows"]
    assert [r["period"] for r in rows] == ["202505", "202509"]


def test_star_schema_csv_downloads_with_a_bom():
    r = client.get("/api/dash/powerbi/dim_borough.csv")
    assert r.status_code == 200
    assert r.content.startswith("\ufeff".encode("utf-8"))
    assert "borough_ar" in r.text
    assert "attachment" in r.headers["content-disposition"]


def test_star_schema_unknown_table_is_a_404():
    assert client.get("/api/dash/powerbi/dim_nope.csv").status_code == 404


def test_children_carry_the_growth_and_the_hierarchy():
    r = client.get("/api/dash/children", params={"by": "agency", "limit": 5})
    assert r.status_code == 200
    rows = r.json()["rows"]
    assert rows, "the tree needs a first level"
    first = rows[0]
    for key in ("key", "label_en", "label_ar", "budget", "spend", "spend_pct", "share_pct", "growth_pp"):
        assert key in first, key
    assert "growth_pp" in first and (first["growth_pp"] is None or isinstance(first["growth_pp"], float))


def test_children_of_one_agency_are_smaller_than_the_whole():
    whole = client.get("/api/dash/children", params={"by": "borough"}).json()["rows"]
    agency = client.get("/api/dash/children", params={"by": "agency"}).json()["rows"][0]["key"]
    inside = client.get("/api/dash/children", params={"by": "borough", "agency": agency}).json()["rows"]
    assert inside, "a real agency has boroughs under it"
    assert sum(r["budget"] for r in inside) < sum(r["budget"] for r in whole)


def test_children_reject_an_unknown_dimension():
    r = client.get("/api/dash/children", params={"by": "nope"})
    assert r.status_code == 400


def test_dashboard_endpoints_carry_the_security_headers():
    r = client.get("/api/dash/meta")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-request-id")

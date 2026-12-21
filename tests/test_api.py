"""API tests: the contract the page uses, the headers, the section filter and the write budget."""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
# writes need the admin token, exactly as in production
AUTH = {"Authorization": "Bearer test-admin-token"}


def test_health_answers_with_headers():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.headers.get("x-request-id")
    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("x-frame-options") == "DENY"
    assert r.headers.get("referrer-policy") == "no-referrer"


def test_request_id_is_echoed_back():
    r = client.get("/api/health", headers={"x-request-id": "nyc-1"})
    assert r.headers["x-request-id"] == "nyc-1"


def test_section_returns_only_that_part():
    r = client.get("/api/variance", params={"section": "summary"})
    assert r.status_code == 200
    assert set(r.json()) == {"summary"}


def test_unknown_section_is_a_400():
    r = client.get("/api/variance", params={"section": "nope"})
    assert r.status_code == 400
    assert "unknown section" in r.json()["detail"]


def test_note_validation_rejects_an_empty_body():
    r = client.post("/api/notes", json={"agency_code": "040", "fiscal_year": "2024", "body": ""}, headers=AUTH)
    assert r.status_code == 400


def test_write_budget_answers_429():
    codes = [client.post("/api/notes", json={"agency_code": "040", "fiscal_year": "2024", "body": "n%d" % i}, headers=AUTH).status_code for i in range(21)]
    assert codes[-1] == 429


def test_status_says_whether_the_numbers_are_live_or_baked():
    body = client.get("/api/status").json()
    assert body.get("numbersSource") in ("live", "baked"), body.get("numbersSource")



def test_status_accepts_either_shape_of_the_numbers_file():
    import json as _json
    import urllib.request as _u

    from app import portfolio_kit as kit

    class _R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return _json.dumps({"ci": {"generated": True, "commit": "abc1234", "tests": {"total": 5}}}).encode()

    kit._NUMBERS_CACHE.update({"at": 0.0, "data": None, "source": "baked"})
    original = _u.urlopen
    _u.urlopen = lambda *a, **k: _R()
    try:
        body = client.get("/api/status").json()
    finally:
        _u.urlopen = original
        kit._NUMBERS_CACHE.update({"at": 0.0, "data": None, "source": "baked"})
    assert body["numbersSource"] == "live", body.get("numbersSource")
    assert body["ci"]["commit"] == "abc1234", body.get("ci")


def test_status_json_is_bare_and_readable_from_the_portfolio_origin():
    r = client.get("/status.json", headers={"Origin": "https://moamen-altanahy.github.io"})
    assert r.status_code == 200, r.status_code
    body = r.json()
    assert "tests" in body or body.get("generated") is False, body
    assert r.headers.get("access-control-allow-origin") == "https://moamen-altanahy.github.io", dict(r.headers)


def test_the_numbers_are_fetched_from_the_status_branch():
    from app import portfolio_kit as kit

    url = kit._numbers_url("status.json")
    assert "/status/status.json" in url, url
    assert url.startswith("https://raw.githubusercontent.com/"), url


def test_health_is_503_when_the_database_cannot_be_reached(monkeypatch):
    """A health check that says ok without opening a connection is worse than no health check."""
    from app import main as app_main

    class Dead:
        pg = True
        url = "postgresql://nobody:nobody@127.0.0.1:1/nothing"

        def query(self, *a, **k):
            raise RuntimeError("connection refused")

    monkeypatch.setattr(app_main, "_db", Dead())
    r = client.get("/api/health")
    assert r.status_code == 503, r.status_code
    body = r.json()
    assert body.get("status") == "degraded", body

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

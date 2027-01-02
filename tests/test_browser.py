"""The browser suite: the variance page an analyst opens, driven in a real Chromium.

The other suites talk HTTP. This one loads the served page, waits for the page's own fetch to fill
the KPIs, opens a variance line's detail, and asks for the download the page offers. It needs a
running server (BASE_URL, default http://127.0.0.1:3000) and is marked `browser` so the plain
coverage run does not try to start one.
"""
import os

import pytest

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:3000").rstrip("/")
HEADING = "Variance analysis"

pytestmark = pytest.mark.browser

sync_api = pytest.importorskip(
    "playwright.sync_api", reason="the browser suite needs the playwright package"
)


@pytest.fixture(scope="module")
def page():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=BASE)
        pg = context.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.failures = errors
        yield pg
        browser.close()


def test_the_page_renders_its_heading(page):
    response = page.goto("/", wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert HEADING in page.locator("h1").first.inner_text()


def test_the_kpis_are_filled_by_the_page(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("#kpis", state="attached", timeout=20000)
    for _ in range(100):
        text = page.locator("#kpis").inner_text().strip()
        if any(ch.isdigit() for ch in text):
            return
        page.wait_for_timeout(250)
    raise AssertionError(f"the KPIs stayed empty: {text!r}")


def test_the_download_button_produces_a_file(page):
    page.goto("/", wait_until="domcontentloaded")
    button = page.locator("#dl").first
    button.wait_for(state="visible", timeout=20000)
    # The button builds the CSV in the page, so the proof is a download event, not an href.
    with page.expect_download(timeout=20000) as caught:
        button.click()
    download = caught.value
    assert download.suggested_filename.endswith(".csv"), download.suggested_filename


def test_health_answers_for_the_browser(page):
    response = page.request.get("/api/health")
    assert response.status == 200


def test_the_dashboard_tree_expands_and_replays(page):
    page.goto("/dashboard", wait_until="domcontentloaded")
    page.wait_for_selector(".trow", timeout=20000)
    page.wait_for_timeout(1200)
    before = page.locator(".trow").count()
    assert before >= 2, "the tree needs a total and at least one line under it"
    page.locator(".trow").nth(1).click()
    page.wait_for_timeout(1200)
    assert page.locator(".trow").count() > before, "clicking a row opens the level under it"
    page.locator("#replay").click()
    page.wait_for_timeout(600)
    assert page.locator(".trow").count() >= before
    assert page.failures == [], "\n".join(page.failures)


def test_the_dashboard_switches_to_arabic_and_back(page):
    page.goto("/dashboard", wait_until="domcontentloaded")
    page.wait_for_selector(".trow", timeout=20000)
    page.locator("#lang-ar").click()
    page.wait_for_timeout(500)
    assert page.evaluate("document.documentElement.dir") == "rtl"
    page.locator("#lang-en").click()
    page.wait_for_timeout(500)
    assert page.evaluate("document.documentElement.dir") == "ltr"


def test_the_page_leaves_no_script_errors(page):
    page.goto("/", wait_until="domcontentloaded")
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert page.failures == [], "\n".join(page.failures)

def test_the_badge_never_claims_success_over_a_pending_section(page):
    """A green badge above a Pending row is the lie the standard exists to prevent."""
    page.goto("/status", wait_until="networkidle")
    page.wait_for_selector("#sections section", timeout=20000)
    page.wait_for_timeout(1500)
    pending = page.locator("#sections section.pending").count()
    badge = page.inner_text("#overall").strip()
    if pending:
        assert "All checks passing" not in badge, f"{pending} pending sections under badge {badge!r}"
        assert "pending" in badge.lower(), badge
    else:
        assert badge in ("All checks passing", "Degraded"), badge

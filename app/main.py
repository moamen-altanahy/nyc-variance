"""FastAPI app: budget-versus-actual variance analysis over the NYC MMR series."""
import csv
import io
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from . import i18n
from pydantic import BaseModel

from . import logic
from . import hardening
from . import demo
from . import capital
from . import portfolio_kit
from . import perf
from .db import Database, init_db
from .dashboard_ui import PAGE as DASHBOARD_PAGE
from .powerbi_ui import PAGE as POWERBI_PAGE
from .ui import PAGE
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI(title="تحليل الانحراف", docs_url="/docs", redoc_url=None)

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app, write_limiter=_WRITE_LIMITER, write_paths=("/api/notes",))
# JSON logs, the /status page, the error sink and the audit log
portfolio_kit.init(app, query=lambda sql, params=(): db().query(sql, params), execute=lambda sql, params=(): db().execute(sql, params), app_name='nyc-variance', name_ar='تحليل الانحراف', status_path='/api/status', perf=perf.report)
demo.install(app, query=lambda sql, params=(): db().query(sql, params), audit=lambda q, **kw: portfolio_kit.audit(lambda sql, p=(): db().execute(sql, p), **kw), app_name='nyc-variance', transaction=lambda: db().transaction())
app.add_middleware(GZipMiddleware, minimum_size=600)
# times every /api request in this process, so /api/status can publish a p95 the app measured
app.add_middleware(perf.TimingMiddleware)

# The budget and actual figures are a published dataset: the same rows come back for the same query
# until a deployment ships new data. A short public cache on the aggregate reads keeps repeat visits
# off the database and off the wire, which is the transfer this app was spending most of. The routes
# that carry live state (health, status, errors, audit, notes) are deliberately not in the list.
READ_CACHE = "public, max-age=60, stale-while-revalidate=300"
_CACHEABLE = ("/api/years", "/api/variance", "/api/variance.csv", "/api/agency/",
              "/api/dash/meta", "/api/dash/summary", "/api/dash/breakdown", "/api/dash/children")


@app.middleware("http")
async def cache_aggregate_reads(request, call_next):
    response = await call_next(request)
    path = request.url.path
    if (request.method == "GET" and response.status_code == 200
            and any(path == p or path.startswith(p) for p in _CACHEABLE)):
        response.headers.setdefault("Cache-Control", READ_CACHE)
    return response
_db = None


def db():
    global _db
    if _db is None:
        handle = Database()
        init_db(handle)
        _seed_if_empty(handle)
        _db = handle
    return _db


def _seed_if_empty(handle):
    """A fresh database is an empty app. Seed it once, at first use, when the flag says so."""
    import os as _os

    if _os.environ.get("SEED_ON_BOOT", "").lower() not in ("1", "true", "yes"):
        return
    try:
        row = handle.query("SELECT COUNT(*) AS n FROM budget_lines")[0]
    except Exception:
        return
    if int(row["n"] or 0) > 0:
        return
    from . import seed as _seed

    _seed.seed(handle)


def load_rows(year=None, q=None):
    sql = "SELECT * FROM budget_lines"
    params = []
    if year:
        sql += " WHERE fiscal_year = ?"
        params.append(year)
    sql += " ORDER BY agency_name"
    rows = db().query(sql, tuple(params))
    if q:
        needle = q.strip().lower()
        rows = [r for r in rows if needle in r["agency_name"].lower() or needle in r["agency_code"]]
    return rows


def _lang(request=None, lang=None):
    """The language a page opens in: English unless the visitor asked for Arabic."""
    if lang:
        return lang
    if request is not None:
        asked = request.query_params.get("lang") or request.cookies.get("lang")
        if asked:
            return asked
    return "en"


@app.get("/", response_class=HTMLResponse)
def index(request: Request, lang: str | None = None):
    return i18n.localize(PAGE, _lang(request, lang))


@app.get("/api/health")
def health():
    try:
        row = db().query("SELECT COUNT(*) AS n, MIN(fiscal_year) AS first_year, MAX(fiscal_year) AS last_year,"
                         " COUNT(DISTINCT agency_code) AS agencies FROM budget_lines")[0]
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"status": "degraded", "database_engine": None,
                             "error": str(exc)[:200]}, status_code=503)
    engine, host = _engine()
    return {"status": "ok", "lines": int(row["n"]), "agencies": int(row["agencies"]),
            "first_year": row["first_year"], "last_year": row["last_year"],
            "database_engine": engine, "database_host": host,
            "commit": __import__("os").environ.get("VERCEL_GIT_COMMIT_SHA") or __import__("os").environ.get("GIT_COMMIT") or None}


def _engine():
    """Name the engine and host the report reads, so a SQLite fallback cannot pass as Postgres."""
    import os as _os
    from urllib.parse import urlparse

    handle = db()
    if getattr(handle, "pg", False):
        try:
            return "postgres", (urlparse(handle.url).hostname or "")
        except Exception:
            return "postgres", ""
    return "sqlite", _os.path.basename(getattr(handle, "sqlite_path", "") or "")


@app.get("/api/years")
def years():
    rows = db().query("SELECT DISTINCT fiscal_year FROM budget_lines ORDER BY fiscal_year")
    return {"years": [r["fiscal_year"] for r in rows]}


@app.get("/api/variance")
def variance(year: str = "", q: str = "", sort: str = "significance", status: str = "", limit: int = 300, section: str = ""):
    rows = load_rows(year or None, q or None)
    lines = logic.rank_lines(rows)
    if status:
        lines = [l for l in lines if l["status"] == status]
    keys = {"significance": lambda l: l["significance"],
            "amount": lambda l: -abs(l["variance_musd"]),
            "pct": lambda l: -abs(l["variance_pct"]),
            "name": lambda l: l["agency_name"]}
    lines.sort(key=keys.get(sort, keys["significance"]))
    payload = {"year": year or "all", "summary": logic.summary(lines),
               "rows": lines[:max(1, min(limit, 500))], "total": len(lines)}
    try:
        return hardening.pick_section(payload, section)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _csv_response(rows, name, columns=None):
    cols = columns or []
    for r in rows:
        for k in r:
            if k not in cols and not isinstance(r[k], (dict, list)):
                cols.append(k)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in cols])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="%s"' % name})


@app.get("/api/variance.csv")
def variance_csv(year: str = "", q: str = "", sort: str = "significance", status: str = ""):
    d = variance(year, q, sort, status, 500)
    return _csv_response(d["rows"], "variance-%s.csv" % (year or "all"))


@app.get("/api/agency/{code}")
def agency(code: str):
    rows = db().query("SELECT * FROM budget_lines WHERE agency_code = ? ORDER BY fiscal_year", (code,))
    if not rows:
        raise HTTPException(status_code=404, detail="جهة غير موجودة")
    lines = logic.rank_lines(rows)
    notes = db().query("SELECT * FROM notes WHERE agency_code = ? ORDER BY created_at DESC", (code,))
    return {"agency_code": code, "agency_name": rows[0]["agency_name"],
            "series": logic.agency_series(lines, code), "notes": notes}


class NoteIn(BaseModel):
    agency_code: str
    fiscal_year: str
    body: str
    author: str = ""


@app.post("/api/notes")
def create_note(note: NoteIn):
    payload = note.model_dump()
    result = logic.validate_note(payload)
    if not result["ok"]:
        raise HTTPException(status_code=400, detail=result["errors"])
    note_id = uuid.uuid4().hex[:16]
    db().execute("INSERT INTO notes (id, agency_code, fiscal_year, body, author, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                 (note_id, payload["agency_code"], payload["fiscal_year"], result["body"],
                  (payload.get("author") or "").strip()[:40], datetime.now(timezone.utc).isoformat(timespec="seconds")))
    return {"ok": True, "id": note_id}


@app.get("/api/notes")
def list_notes(year: str = ""):
    sql = ("SELECT n.*, b.agency_name FROM notes n LEFT JOIN budget_lines b"
           " ON b.agency_code = n.agency_code AND b.fiscal_year = n.fiscal_year")
    params = ()
    if year:
        sql += " WHERE n.fiscal_year = ?"
        params = (year,)
    sql += " ORDER BY n.created_at DESC"
    return {"rows": db().query(sql, params)}


# ---------------------------------------------------------------- the capital dashboard

def _capital():
    """The capital fact table, loaded on first use in an environment that has never had it."""
    state = capital.ensure_seeded(db())
    if state["state"] not in ("ready", "seeded"):
        raise HTTPException(status_code=503, detail="the dataset is loading; try again in a moment")
    return db()


def _period(fy, q):
    row, rows, exact = capital.resolve_period(db(), fy, q)
    if row is None:
        raise HTTPException(status_code=503, detail="no reporting periods loaded")
    label = "FY%d Q%d" % (int(row["fiscal_year"]), int(row["fiscal_quarter"]))
    return row, exact, label


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request, lang: str | None = None):
    # The dashboard carries its own language switch in the header, so it does not use the shared
    # wrapper: that wrapper appends a second switch link after the header, which on this page is a
    # stray link outside the control row. `?lang=ar` sets the page's opening language instead.
    page = DASHBOARD_PAGE
    if str(_lang(request, lang)).lower().startswith("ar"):
        page = page.replace('var LANG = "en";', 'var LANG = "ar";')
    return page


@app.get("/powerbi", response_class=HTMLResponse)
def powerbi_guide(request: Request, lang: str | None = None):
    return i18n.localize(POWERBI_PAGE, _lang(request, lang))


@app.get("/api/dash/meta")
def dash_meta():
    handle = _capital()
    return capital.cached(("meta",), lambda: capital.meta(handle))


@app.get("/api/dash/summary")
def dash_summary(fy: int = 0, q: int = 0, borough: str = "", category: str = "", agency: str = "", phase: str = ""):
    handle = _capital()
    row, exact, label = _period(fy or None, q or None)
    period = row["period"]

    def build():
        kpis = capital.summary(handle, period, borough or None, category or None, agency or None, phase or None)
        prev = capital.previous_period(handle, period)
        prev_kpis = capital.summary(handle, prev, borough or None, category or None, agency or None, phase or None) if prev else None
        return {
            "period": period, "period_label": label, "period_end": row["period_end"], "exact": exact,
            "filters": {"fy": fy or None, "q": q or None, "borough": borough or None, "category": category or None},
            "kpis": kpis,
            "previous": {"period": prev,
                         "spend": prev_kpis["spend"] if prev_kpis else None,
                         "spend_pct": prev_kpis["spend_pct"] if prev_kpis else None},
        }

    return capital.cached(("summary", period, fy, q, borough, category, agency, phase), build)


@app.get("/api/dash/breakdown")
def dash_breakdown(fy: int = 0, q: int = 0, by: str = "borough", borough: str = "", category: str = "", agency: str = "", phase: str = "", limit: int = 12):
    handle = _capital()
    row, exact, label = _period(fy or None, q or None)
    period = row["period"]
    try:
        rows = capital.cached(("breakdown", period, fy, q, by, borough, category, agency, phase, limit),
                              lambda: capital.breakdown(handle, period, by, borough or None, category or None, agency or None, phase or None, limit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"by": by, "period": period, "period_label": label, "exact": exact, "rows": rows}


@app.get("/api/dash/children")
def dash_children(fy: int = 0, q: int = 0, by: str = "agency", borough: str = "", category: str = "",
                  agency: str = "", phase: str = "", limit: int = 24):
    handle = _capital()
    row, exact, label = _period(fy or None, q or None)
    period = row["period"]
    limit = max(1, min(int(limit), 60))
    try:
        rows = capital.cached(("children", period, fy, q, by, borough, category, agency, phase, limit),
                              lambda: capital.children(handle, period, by, borough or None, category or None,
                                                       agency or None, phase or None, limit))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {"by": by, "period": period, "period_label": label, "exact": exact, "rows": rows}


@app.get("/api/dash/projects")
def dash_projects(fy: int = 0, q: int = 0, borough: str = "", category: str = "", sort: str = "variance", limit: int = 25):
    handle = _capital()
    row, exact, label = _period(fy or None, q or None)
    period = row["period"]
    limit = max(1, min(int(limit), 200))
    rows = capital.cached(("projects", period, fy, q, borough, category, sort, limit),
                          lambda: capital.projects(handle, period, borough or None, category or None, sort, limit))
    return {"period": period, "period_label": label, "exact": exact, "rows": rows}


@app.get("/api/dash/margin")
def dash_margin(fy: int = 0, q: int = 0, borough: str = "", category: str = "", limit: int = 12):
    handle = _capital()
    row, exact, label = _period(fy or None, q or None)
    period = row["period"]
    rows = capital.cached(("margin", period, fy, q, borough, category, limit),
                          lambda: capital.margin_table(handle, period, borough or None, category or None, limit))
    return {"period": period, "period_label": label, "exact": exact, "rows": rows}


@app.get("/api/dash/trend")
def dash_trend(borough: str = "", category: str = "", agency: str = "", phase: str = ""):
    handle = _capital()
    rows = capital.cached(("trend", borough, category, agency, phase),
                          lambda: capital.trend(handle, borough or None, category or None, agency or None, phase or None))
    return {"rows": rows}


@app.get("/api/dash/powerbi/{name}.csv")
def dash_powerbi(name: str):
    handle = _capital()
    try:
        columns, rows = capital.star_schema_csv(handle, name)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown table; try fact_capital_budget, dim_date, dim_borough, dim_agency or dim_category")
    body = capital.csv_bytes(columns, rows)
    return Response(body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="%s.csv"' % name})

"""FastAPI app: budget-versus-actual variance analysis over the NYC MMR series."""
import csv
import io
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

from . import logic
from . import hardening
from . import demo
from . import portfolio_kit
from . import perf
from .db import Database, init_db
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


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE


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

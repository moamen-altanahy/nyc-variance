"""Capital budget vs spend: the fact table, its dimensions and the queries behind the dashboard.

One source, one grain, nothing invented. Every number on the dashboard comes from a SQL
aggregate over `cap_fact` (NYC Open Data, dataset fb86-vt7u), read through the API in
`main.py`. The dashboard never ships a data file to the browser: the page asks the API, the
API asks Postgres.

Periods are reporting periods, not calendar quarters: the City publishes the capital dashboard
roughly every four months, so a fiscal quarter the City did not publish in resolves to the
latest report on or before the end of that quarter. `resolve_period` does that and says so in
its return value, so the page can print "as of <period>" instead of pretending.
"""
from __future__ import annotations

import csv
import gzip
import io
import os
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FACT_GZ = ROOT / "data" / "capital_budget_fact.csv.gz"

FACT_COLUMNS = ["fms_id", "project_name", "agency", "borough", "category", "phase", "period",
                "fiscal_year", "fiscal_quarter", "budget_usd", "spend_usd"]

SOURCE = {
    "name_en": "NYC Open Data - Capital Projects Dashboard: Citywide Budget and Schedule",
    "name_ar": "بيانات نيويورك المفتوحة - لوحة المشروعات الرأسمالية: الموازنة والجدول الزمني",
    "id": "fb86-vt7u",
    "url": "https://data.cityofnewyork.us/City-Government/Capital-Projects-Dashboard-Citywide-Budget-and-Sc/gyhf-rsr3",
    "csv": "https://data.cityofnewyork.us/resource/fb86-vt7u.csv",
    "retrieved": "2026-12-30",
    "rows": 62354,
}

BOROUGH_AR = {
    "Bronx": "ذا برونكس",
    "Brooklyn": "بروكلين",
    "Manhattan": "مانهاتن",
    "Queens": "كوينز",
    "Staten Island": "ستاتن آيلاند",
    "Citywide": "على مستوى المدينة",
    "Unspecified": "غير محدد",
}

CATEGORY_AR = {
    "ROUTINE RECONSTRUCTION": "إعادة إنشاء دورية",
    "MISCELLANEOUS RECONSTRUCTION": "إعادة إنشاء متفرقة",
    "NEIGHBORHOOD PARKS AND PLAYGROUNDS": "حدائق وملاعب الأحياء",
    "Neighborhood Parks, Playgrounds and Ballfields": "حدائق وملاعب وملاعب الأحياء",
    "ESSENTIAL RECONSTRUCTION OF FACILITIES": "إعادة إنشاء أساسية للمرافق",
    "LARGE, MAJOR AND REGIONAL PARK RECONSTRUCTION": "إعادة إنشاء الحدائق الكبرى والإقليمية",
    "PRIMARY STREET RECONSTRUCTION": "إعادة إنشاء الشوارع الرئيسية",
    "POLICE FACILITIES": "مرافق الشرطة",
    "PLANT UPGRADING AND RECONSTRUCTION": "تطوير وإعادة إنشاء المحطات",
    "MISCELLANEOUS ENERGY EFFICIENCY AND SUSTAINABILITY": "كفاءة الطاقة والاستدامة",
    "NEW FACILITIES AND RENOVATIONS": "مرافق جديدة وتجديدات",
    "SEWER RECONSTRUCTION": "إعادة إنشاء شبكات الصرف",
    "WATER MAIN RECONSTRUCTION": "إعادة إنشاء خطوط المياه",
    "BRIDGE RECONSTRUCTION": "إعادة إنشاء الكباري",
    "SCHOOL BUILDINGS": "المباني المدرسية",
    "FIRE FACILITIES": "مرافق الإطفاء",
    "ECONOMIC DEVELOPMENT": "التنمية الاقتصادية",
    "HOSPITALS": "المستشفيات",
    "LIBRARIES": "المكتبات",
    "SOCIAL SERVICE BUILDINGS": "مباني الخدمات الاجتماعية",
    "CULTURAL FACILITIES": "المرافق الثقافية",
    "EQUIPMENT": "المعدات",
    "Other": "أخرى",
}

PHASE_AR = {
    "Construction": "إنشاء",
    "Design": "تصميم",
    "Design Build": "تصميم وتنفيذ",
    "Procurement": "مشتريات",
    "Construction Procurement": "مشتريات الإنشاء",
    "Pre-Design": "قبل التصميم",
    "Pending": "بالانتظار",
    "Completed": "مكتمل",
    "Close-out": "إغلاق",
    "Funding Agreement": "اتفاق تمويل",
    "Unspecified": "غير محدد",
}

# one small cache: the fact table is append-only per reporting period, so a read that is a few
# minutes old is the same read. Keyed by the whole query, dropped whenever the process restarts.
_CACHE_TTL = 300.0
_cache: dict = {}
_cache_lock = threading.Lock()


def _cached(key, fn):
    now = time.time()
    with _cache_lock:
        hit = _cache.get(key)
        if hit and now - hit[0] < _CACHE_TTL:
            return hit[1]
    value = fn()
    with _cache_lock:
        _cache[key] = (now, value)
    return value


def cached(key, fn):
    """Public wrapper: a read that is the same read for a few minutes."""
    return _cached(key, fn)


def clear_cache():
    with _cache_lock:
        _cache.clear()


# ---------------------------------------------------------------- building the extract


def fiscal(period):
    """NYC fiscal year runs July-June: 202305 is FY2023 Q4, 202309 is FY2024 Q1."""
    year, month = int(period[:4]), int(period[4:6])
    if month >= 7:
        return year + 1, (month - 7) // 3 + 1
    return year, (month - 1) // 3 + 3


def build_facts(raw_text):
    """Turn the City's CSV into the fact table: one row per project per reporting period.

    The source repeats a project across budget lines, and occasionally repeats a budget line
    itself. A repeated line keeps its highest reported value, then the project's lines are
    summed, so a line reported twice is never counted twice.
    """
    rows = list(csv.DictReader(io.StringIO(raw_text)))
    lines = {}
    for r in rows:
        fms = (r.get("fms_id") or "").strip()
        period = (r.get("reporting_period") or "").strip()
        if not fms or not period:
            continue
        budget = float(r.get("total_budget") or 0)
        spend = float(r.get("spend_to_date") or 0)
        key = (fms, period, (r.get("budget_line") or "").strip())
        prev = lines.get(key)
        if prev is None:
            lines[key] = {"budget": budget, "spend": spend, "row": r}
        else:
            prev["budget"] = max(prev["budget"], budget)
            prev["spend"] = max(prev["spend"], spend)

    facts = {}
    for (fms, period, _line), v in lines.items():
        row = v["row"]
        key = (fms, period)
        f = facts.get(key)
        if f is None:
            facts[key] = {
                "fms_id": fms,
                "project_name": (row.get("fms_project_name") or "").strip()[:160],
                "agency": (row.get("managing_agency") or "").strip() or "Unspecified",
                "borough": (row.get("borough") or "").strip() or "Unspecified",
                "category": (row.get("ten_year_plan_category") or "").strip() or "Unspecified",
                "phase": (row.get("current_phase") or "").strip().strip("()") or "Unspecified",
                "period": period,
                "budget_usd": v["budget"],
                "spend_usd": v["spend"],
                "_biggest": v["budget"],
            }
        else:
            f["budget_usd"] += v["budget"]
            f["spend_usd"] += v["spend"]
            if v["budget"] > f["_biggest"]:
                f["_biggest"] = v["budget"]
                f["borough"] = (row.get("borough") or "").strip() or f["borough"]
                f["category"] = (row.get("ten_year_plan_category") or "").strip() or f["category"]
                f["agency"] = (row.get("managing_agency") or "").strip() or f["agency"]
                f["project_name"] = (row.get("fms_project_name") or "").strip()[:160] or f["project_name"]
                f["phase"] = (row.get("current_phase") or "").strip().strip("()") or f["phase"]

    out = []
    for f in facts.values():
        fy, fq = fiscal(f["period"])
        out.append({
            "fms_id": f["fms_id"],
            "project_name": f["project_name"],
            "agency": f["agency"],
            "borough": f["borough"],
            "category": f["category"],
            "phase": f["phase"],
            "period": f["period"],
            "fiscal_year": fy,
            "fiscal_quarter": fq,
            "budget_usd": round(f["budget_usd"], 2),
            "spend_usd": round(f["spend_usd"], 2),
        })
    out.sort(key=lambda r: (r["period"], r["fms_id"]))
    return rows, out


# ---------------------------------------------------------------- seeding


def fact_rows(path=None):
    """Read the committed extract. The gzip keeps the repository small; the rows are identical."""
    path = Path(path or FACT_GZ)
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)
    else:
        with open(path, encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)


def seed(db, path=None):
    """Load the fact table and its dimensions once. Safe to call on every boot."""
    rows = []
    for r in fact_rows(path):
        # the fiscal year and quarter are derived from the reporting period, never trusted from
        # the file: one definition of when a fiscal year starts, in one place
        fy, fq = fiscal(r["period"])
        rows.append((r["fms_id"], r["project_name"], r["agency"], r["borough"], r["category"],
                     r["phase"], r["period"], fy, fq,
                     float(r["budget_usd"]), float(r["spend_usd"])))
    if not rows:
        return {"state": "empty", "loaded": 0}
    db.execute("DELETE FROM cap_fact")
    db.bulk_load("cap_fact", FACT_COLUMNS, rows)
    db.execute("DELETE FROM dim_date")
    periods = sorted({(r[6], r[7], r[8]) for r in rows})
    db.bulk_load("dim_date", ["period", "fiscal_year", "fiscal_quarter", "period_end"],
                 [(p, fy, q, _period_end(p)) for p, fy, q in periods])
    clear_cache()
    return {"state": "seeded", "loaded": len(rows), "periods": len(periods)}


def ensure_seeded(db):
    """Called by the dashboard routes: a deployment that has no fact rows loads them, once.

    On Postgres the load takes an advisory lock, so two cold instances cannot both insert the
    same 60,000 rows; the second one returns "busy" and the page retries.
    """
    n = db.query("SELECT COUNT(*) AS n FROM cap_fact")[0]["n"]
    if int(n or 0) > 0:
        return {"state": "ready", "rows": int(n)}
    if not FACT_GZ.exists():
        return {"state": "missing", "rows": 0}
    locked = True
    if getattr(db, "pg", False):
        locked = bool(db.query("SELECT pg_try_advisory_lock(915301) AS ok")[0]["ok"])
        if not locked:
            # another instance is loading the same rows: wait for it rather than answer half a table
            for _ in range(20):
                time.sleep(0.5)
                n = db.query("SELECT COUNT(*) AS n FROM cap_fact")[0]["n"]
                if int(n or 0) > 0:
                    return {"state": "ready", "rows": int(n)}
            return {"state": "busy", "rows": 0}
    try:
        return seed(db)
    finally:
        if getattr(db, "pg", False) and locked:
            db.execute("SELECT pg_advisory_unlock(915301)")


def _period_end(period):
    import calendar

    year, month = int(period[:4]), int(period[4:6])
    return "%04d-%02d-%02d" % (year, month, calendar.monthrange(year, month)[1])


# ---------------------------------------------------------------- period resolution


def periods(db):
    return db.query("SELECT period, fiscal_year, fiscal_quarter, period_end FROM dim_date ORDER BY period")


def resolve_period(db, fy=None, quarter=None):
    """The reporting period a fiscal year and quarter mean.

    The City publishes a few times a year, so most quarters have no report of their own. A
    quarter resolves to the latest report published on or before that quarter's end, and the
    answer carries `exact: false` when it had to step back, so the page can say which report
    the numbers are from.
    """
    rows = periods(db)
    if not rows:
        return None, []
    if fy:
        want_end = _quarter_end(int(fy), int(quarter or 4))
        candidates = [r for r in rows if r["period_end"] <= want_end]
        chosen = candidates[-1] if candidates else rows[0]
        exact = bool(quarter) and chosen["fiscal_year"] == int(fy) and chosen["fiscal_quarter"] == int(quarter)
        return chosen, rows, exact
    return rows[-1], rows, True


def _quarter_end(fy, q):
    import calendar

    # NYC fiscal year: Q1 Jul-Sep, Q2 Oct-Dec, Q3 Jan-Mar, Q4 Apr-Jun
    months = {1: (fy - 1, 9), 2: (fy - 1, 12), 3: (fy, 3), 4: (fy, 6)}
    year, month = months.get(q, (fy, 6))
    return "%04d-%02d-%02d" % (year, month, calendar.monthrange(year, month)[1])


# ---------------------------------------------------------------- queries


def _where(period, borough=None, category=None, agency=None, phase=None):
    sql = " WHERE period = ?"
    params = [period]
    for column, value in (("borough", borough), ("category", category), ("agency", agency), ("phase", phase)):
        if value:
            sql += " AND " + column + " = ?"
            params.append(value)
    return sql, params


def _num(value):
    return float(value or 0)


def summary(db, period, borough=None, category=None, agency=None, phase=None):
    where, params = _where(period, borough, category, agency, phase)
    row = db.query(
        "SELECT COUNT(*) AS projects, SUM(budget_usd) AS budget, SUM(spend_usd) AS spend,"
        " SUM(CASE WHEN spend_usd > budget_usd AND budget_usd > 0 THEN 1 ELSE 0 END) AS over_budget,"
        " SUM(CASE WHEN spend_usd = 0 THEN 1 ELSE 0 END) AS not_started"
        + " FROM cap_fact" + where, tuple(params))[0]
    budget, spend = _num(row["budget"]), _num(row["spend"])
    return {
        "projects": int(row["projects"] or 0),
        "budget": round(budget, 2),
        "spend": round(spend, 2),
        "remaining": round(budget - spend, 2),
        "spend_pct": round(spend / budget * 100, 2) if budget else 0.0,
        "over_budget": int(row["over_budget"] or 0),
        "not_started": int(row["not_started"] or 0),
    }


def previous_period(db, period):
    row = db.query("SELECT period FROM dim_date WHERE period < ? ORDER BY period DESC LIMIT 1", (period,))
    return row[0]["period"] if row else None


def breakdown(db, period, by="borough", borough=None, category=None, agency=None, phase=None, limit=12):
    """Budget, spend and variance for one dimension, largest budget first, the tail as Other."""
    if by not in ("borough", "category", "phase", "agency"):
        raise ValueError("by must be borough, category, phase or agency")
    where, params = _where(period, borough, category, agency, phase)
    rows = db.query(
        "SELECT %s AS key, SUM(budget_usd) AS budget, SUM(spend_usd) AS spend, COUNT(*) AS projects"
        " FROM cap_fact%s GROUP BY %s ORDER BY SUM(budget_usd) DESC" % (by, where, by), tuple(params))
    total = sum(_num(r["budget"]) for r in rows)
    out = []
    for r in rows:
        budget, spend = _num(r["budget"]), _num(r["spend"])
        out.append({
            "key": r["key"],
            "label_en": r["key"],
            "label_ar": {"borough": BOROUGH_AR, "category": CATEGORY_AR, "phase": PHASE_AR}.get(by, {}).get(r["key"], r["key"]),
            "budget": round(budget, 2),
            "spend": round(spend, 2),
            "variance": round(budget - spend, 2),
            "spend_pct": round(spend / budget * 100, 2) if budget else 0.0,
            "share_pct": round(budget / total * 100, 2) if total else 0.0,
            "projects": int(r["projects"] or 0),
        })
    if len(out) > limit:
        head, tail = out[:limit - 1], out[limit - 1:]
        budget = sum(r["budget"] for r in tail)
        spend = sum(r["spend"] for r in tail)
        head.append({
            "key": "__other__", "label_en": "Other", "label_ar": CATEGORY_AR["Other"],
            "budget": round(budget, 2), "spend": round(spend, 2),
            "variance": round(budget - spend, 2),
            "spend_pct": round(spend / budget * 100, 2) if budget else 0.0,
            "share_pct": round(budget / total * 100, 2) if total else 0.0,
            "projects": sum(r["projects"] for r in tail),
        })
        out = head
    return out


def children(db, period, by, borough=None, category=None, agency=None, phase=None, limit=24):
    """One level of the tree: the grouping plus each row's change on the previous period."""
    rows = breakdown(db, period, by, borough, category, agency, phase, limit=limit)
    prev = previous_period(db, period)
    before = {}
    if prev:
        before = {r["key"]: r["spend_pct"] for r in
                  breakdown(db, prev, by, borough, category, agency, phase, limit=10000)}
    for r in rows:
        p = before.get(r["key"])
        r["prev_spend_pct"] = p
        r["growth_pp"] = round(r["spend_pct"] - p, 2) if p is not None else None
    return rows


def projects(db, period, borough=None, category=None, sort="variance", limit=25):
    where, params = _where(period, borough, category)
    order = {
        "variance": "ORDER BY (budget_usd - spend_usd) DESC",
        "spend": "ORDER BY spend_usd DESC",
        "budget": "ORDER BY budget_usd DESC",
        "name": "ORDER BY project_name ASC",
    }.get(sort, "ORDER BY (budget_usd - spend_usd) DESC")
    rows = db.query(
        "SELECT fms_id, project_name, agency, borough, category, phase, budget_usd, spend_usd"
        " FROM cap_fact" + where + " " + order + " LIMIT ?", tuple(params) + (int(limit),))
    out = []
    for r in rows:
        budget, spend = _num(r["budget_usd"]), _num(r["spend_usd"])
        out.append({
            "fms_id": r["fms_id"],
            "project_name": r["project_name"],
            "agency": r["agency"],
            "borough": r["borough"],
            "borough_ar": BOROUGH_AR.get(r["borough"], r["borough"]),
            "category": r["category"],
            "category_ar": CATEGORY_AR.get(r["category"], r["category"]),
            "phase": r["phase"],
            "budget": round(budget, 2),
            "spend": round(spend, 2),
            "variance": round(budget - spend, 2),
            "spend_pct": round(spend / budget * 100, 2) if budget else 0.0,
        })
    return out


def trend(db, borough=None, category=None, agency=None, phase=None):
    """Every reporting period for the selected slice, so the page can draw the columns."""
    clauses, values = [], []
    for column, value in (("borough", borough), ("category", category), ("agency", agency), ("phase", phase)):
        if value:
            clauses.append(column + " = ?")
            values.append(value)
    where = (" WHERE " + " AND ".join(clauses)) if clauses else ""
    rows = db.query(
        "SELECT period, fiscal_year, fiscal_quarter, SUM(budget_usd) AS budget, SUM(spend_usd) AS spend"
        " FROM cap_fact" + where + " GROUP BY period, fiscal_year, fiscal_quarter ORDER BY period", tuple(values))
    return [{
        "period": r["period"],
        "fiscal_year": int(r["fiscal_year"]),
        "fiscal_quarter": int(r["fiscal_quarter"]),
        "budget": round(_num(r["budget"]), 2),
        "spend": round(_num(r["spend"]), 2),
        "spend_pct": round(_num(r["spend"]) / _num(r["budget"]) * 100, 2) if _num(r["budget"]) else 0.0,
    } for r in rows]


def margin_table(db, period, borough=None, category=None, limit=10):
    """The table under the drill panel: each category's budget, spend and unspent margin."""
    return breakdown(db, period, "category", borough=borough, category=category, limit=limit)


def meta(db):
    rows = periods(db)
    latest = rows[-1] if rows else None
    total = summary(db, latest["period"]) if latest else {"budget": 0, "spend": 0, "projects": 0}
    return {
        "source": SOURCE,
        "latest_period": latest["period"] if latest else None,
        "latest_label": _label(latest) if latest else None,
        "periods": [{"period": r["period"], "fiscal_year": int(r["fiscal_year"]),
                     "fiscal_quarter": int(r["fiscal_quarter"]), "period_end": r["period_end"],
                     "label": _label(r)} for r in rows],
        "years": sorted({int(r["fiscal_year"]) for r in rows}),
        "quarters": sorted({int(r["fiscal_quarter"]) for r in rows}),
        "boroughs": [{"key": k, "ar": v} for k, v in BOROUGH_AR.items() if k != "Unspecified"],
        "totals": total,
    }


def _label(row):
    return "FY%d Q%d" % (int(row["fiscal_year"]), int(row["fiscal_quarter"]))


# ---------------------------------------------------------------- star schema export


def star_schema_csv(db, name):
    """The Power BI Desktop export, built from the same tables the dashboard reads.

    One file per table, no reshaping: dim_date, dim_borough, dim_agency, dim_category and
    fact_capital_budget, with the fact carrying the dimension keys.
    """
    if name == "dim_date":
        rows = db.query("SELECT period, period_end, fiscal_year, fiscal_quarter FROM dim_date ORDER BY period")
        return ["period", "period_end", "fiscal_year", "fiscal_quarter", "label"], [
            [r["period"], r["period_end"], r["fiscal_year"], r["fiscal_quarter"], _label(r)] for r in rows]
    if name == "dim_borough":
        rows = db.query("SELECT DISTINCT borough FROM cap_fact ORDER BY borough")
        return ["borough", "borough_ar"], [[r["borough"], BOROUGH_AR.get(r["borough"], r["borough"])] for r in rows]
    if name == "dim_agency":
        rows = db.query("SELECT DISTINCT agency FROM cap_fact ORDER BY agency")
        return ["agency"], [[r["agency"]] for r in rows]
    if name == "dim_category":
        rows = db.query("SELECT DISTINCT category FROM cap_fact ORDER BY category")
        return ["category", "category_ar"], [[r["category"], CATEGORY_AR.get(r["category"], r["category"])] for r in rows]
    if name in ("fact_capital_budget", "fact"):
        rows = db.query(
            "SELECT fms_id, project_name, agency, borough, category, phase, period, fiscal_year,"
            " fiscal_quarter, budget_usd, spend_usd FROM cap_fact ORDER BY period, fms_id")
        return ["fms_id", "project_name", "agency", "borough", "category", "phase", "period",
                "fiscal_year", "fiscal_quarter", "budget_usd", "spend_usd"], [
            [r["fms_id"], r["project_name"], r["agency"], r["borough"], r["category"], r["phase"],
             r["period"], r["fiscal_year"], r["fiscal_quarter"], r["budget_usd"], r["spend_usd"]] for r in rows]
    raise KeyError(name)


def csv_bytes(columns, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(columns)
    w.writerows(rows)
    # a BOM so Excel and Power BI read the Arabic column headers and values correctly
    return ("\ufeff" + buf.getvalue()).encode("utf-8")

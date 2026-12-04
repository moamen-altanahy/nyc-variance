"""Variance logic. Pure functions: no HTTP, no database.

The question a budget analyst actually asks is not "which line is over?" but "which lines
matter?" - so every line gets a variance in dollars, a variance in percent, and a
significance score that ranks the two together instead of picking one.
"""

TOLERANCE_PCT = 5.0


def line_metrics(row):
    """Variance for one agency-year. Positive variance means spending under budget."""
    budget = float(row["budget_musd"])
    actual = float(row["actual_musd"])
    variance = round(budget - actual, 3)
    pct = round(variance / budget * 100, 2) if budget else 0.0
    if abs(pct) <= TOLERANCE_PCT:
        status = "within"
    elif variance > 0:
        status = "under"
    else:
        status = "over"
    return {
        "agency_code": row["agency_code"],
        "agency_name": row["agency_name"],
        "fiscal_year": row["fiscal_year"],
        "budget_musd": round(budget, 3),
        "actual_musd": round(actual, 3),
        "variance_musd": variance,
        "variance_pct": pct,
        "utilisation_pct": round(actual / budget * 100, 2) if budget else 0.0,
        "status": status,
        "units_compared": int(row.get("units_compared") or 0),
    }


def rank_lines(rows):
    """Add a significance score: the average of the rank by size and the rank by percent.

    A line that is 2% over on a huge budget and a line that is 60% over on a tiny one both
    deserve attention, and neither ranking alone surfaces both. 0 = most significant.
    """
    lines = [line_metrics(r) for r in rows]
    by_amount = sorted(lines, key=lambda l: abs(l["variance_musd"]), reverse=True)
    by_pct = sorted(lines, key=lambda l: abs(l["variance_pct"]), reverse=True)
    amount_rank = {id(l): i for i, l in enumerate(by_amount)}
    pct_rank = {id(l): i for i, l in enumerate(by_pct)}
    n = max(len(lines) - 1, 1)
    for l in lines:
        score = 0.5 * (amount_rank[id(l)] / n) + 0.5 * (pct_rank[id(l)] / n)
        l["significance"] = round(score * 100, 1)
        l["rank_amount"] = amount_rank[id(l)] + 1
        l["rank_pct"] = pct_rank[id(l)] + 1
    return lines


def summary(lines):
    budget = sum(l["budget_musd"] for l in lines)
    actual = sum(l["actual_musd"] for l in lines)
    variance = budget - actual
    over = [l for l in lines if l["status"] == "over"]
    under = [l for l in lines if l["status"] == "under"]
    return {
        "lines": len(lines),
        "budget_musd": round(budget, 3),
        "actual_musd": round(actual, 3),
        "variance_musd": round(variance, 3),
        "variance_pct": round(variance / budget * 100, 2) if budget else 0.0,
        "utilisation_pct": round(actual / budget * 100, 2) if budget else 0.0,
        "over_lines": len(over),
        "under_lines": len(under),
        "within_lines": len([l for l in lines if l["status"] == "within"]),
        "worst_over": min(lines, key=lambda l: l["variance_musd"]) if lines else None,
        "biggest_saving": max(lines, key=lambda l: l["variance_musd"]) if lines else None,
    }


def agency_series(lines, agency_code):
    rows = sorted([l for l in lines if l["agency_code"] == agency_code], key=lambda l: l["fiscal_year"])
    return rows


def validate_note(payload):
    errors = []
    body = (payload.get("body") or "").strip()
    if len(body) < 3:
        errors.append("الملاحظة قصيرة جداً")
    if len(body) > 800:
        errors.append("الملاحظة أطول من 800 حرف")
    if not payload.get("agency_code"):
        errors.append("الجهة مطلوبة")
    if not payload.get("fiscal_year"):
        errors.append("السنة المالية مطلوبة")
    return {"ok": not errors, "errors": errors, "body": body}

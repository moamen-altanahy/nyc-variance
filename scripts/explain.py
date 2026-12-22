"""What the index on the variance query is worth, measured rather than asserted.

The variance list asks for one fiscal year in agency-name order. This proves the index answers that
from an index instead of reading and sorting the whole table: it copies budget_lines into a
temporary table, grows it to a size where the difference is visible, times the query the app runs
with the index and again without it, and writes both numbers to docs/benchmark.json.

Everything happens inside one transaction that is rolled back at the end, so the real table is never
touched and no index on it is dropped. On SQLite (local runs, most tests) it writes nothing and says
so: EXPLAIN plans are a Postgres answer.

    DATABASE_URL=postgresql://... python scripts/explain.py --out docs/benchmark.json
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path

LABEL = "the variance list for one fiscal year, in agency order"
QUERY = "SELECT * FROM budget_lines WHERE fiscal_year = %s ORDER BY agency_name"  # psycopg placeholders
INDEX_NAME = "bench_year_agency_idx"
INDEX_DDL = "CREATE INDEX %s ON bench_lines (fiscal_year, agency_name)" % INDEX_NAME
TARGET_ROWS = int(os.environ.get("BENCH_ROWS", "200000"))
REPEATS = int(os.environ.get("BENCH_REPEATS", "5"))


def _timings(cur, query: str, params) -> tuple[list[float], str]:
    """Median execution time over a few runs, and the plan node the database chose."""
    samples, plan = [], ""
    for _ in range(REPEATS):
        cur.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + query, params)
        row = cur.fetchone()
        detail = row["QUERY PLAN"] if isinstance(row, dict) else row[0]
        if isinstance(detail, str):
            detail = json.loads(detail)
        entry = detail[0]
        samples.append(float(entry["Execution Time"]))
        if not plan:
            plan = _first_scan(entry["Plan"])
    return samples, plan


def _first_scan(node: dict) -> str:
    node_type = node.get("Node Type", "")
    if "Scan" in node_type:
        return node_type
    for child in node.get("Plans", []) or []:
        found = _first_scan(child)
        if found:
            return found
    return node_type


def main() -> int:
    out = Path("docs/benchmark.json")
    for i, arg in enumerate(sys.argv):
        if arg == "--out" and i + 1 < len(sys.argv):
            out = Path(sys.argv[i + 1])

    url = os.environ.get("DATABASE_URL", "")
    if not url.startswith(("postgres://", "postgresql://")):
        print("not Postgres: the index benchmark needs EXPLAIN, so nothing was measured here")
        return 0

    import psycopg
    from psycopg.rows import dict_row

    con = psycopg.connect(url, row_factory=dict_row)
    try:
        cur = con.cursor()
        cur.execute("SELECT count(*) AS n FROM budget_lines")
        seeded = int(cur.fetchone()["n"])
        if seeded == 0:
            print("budget_lines is empty: run the seed first, nothing was measured")
            return 0

        cur.execute("CREATE TEMP TABLE bench_lines ON COMMIT DROP AS SELECT * FROM budget_lines")
        rows = seeded
        while rows < TARGET_ROWS:
            cur.execute("INSERT INTO bench_lines SELECT * FROM bench_lines")
            rows *= 2
        cur.execute("ANALYZE bench_lines")

        # the year the query will ask for: the one with the most rows, so both plans return real data
        cur.execute("SELECT fiscal_year, count(*) AS n FROM bench_lines GROUP BY 1 ORDER BY n DESC LIMIT 1")
        year = cur.fetchone()["fiscal_year"]
        bench_query = QUERY.replace("budget_lines", "bench_lines")

        cur.execute(INDEX_DDL)
        cur.execute("ANALYZE bench_lines")
        with_index, plan_with = _timings(cur, bench_query, (year,))
        cur.execute("DROP INDEX %s" % INDEX_NAME)
        cur.execute("ANALYZE bench_lines")
        without_index, plan_without = _timings(cur, bench_query, (year,))

        result = {
            "label": LABEL,
            "query": QUERY,
            "index": "budget_lines (fiscal_year, agency_name)",
            "year": year,
            "rows": rows,
            "seededRows": seeded,
            "repeats": REPEATS,
            "withIndexMs": round(statistics.median(with_index), 2),
            "withoutIndexMs": round(statistics.median(without_index), 2),
            "speedup": (round(statistics.median(without_index) / statistics.median(with_index), 1)
                        if statistics.median(with_index) else None),
            "planWithIndex": plan_with,
            "planWithoutIndex": plan_without,
            "measuredAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "measuredOn": "PostgreSQL, temporary copy of the budget_lines table, rolled back",
        }
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2))
        return 0
    finally:
        con.rollback()
        con.close()


if __name__ == "__main__":
    raise SystemExit(main())

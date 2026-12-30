"""Rebuild the dashboard's fact table from the City's own CSV.

Source: NYC Open Data, "Capital Projects Dashboard - Citywide Budget and Schedule"
(fb86-vt7u). One row per project per reporting period, budget and spend to date summed
across the project's budget lines. See data/SOURCE.md.

    python scripts/extract_capital.py                      # download and rebuild
    python scripts/extract_capital.py --from-raw cap.csv    # rebuild from a saved download
"""
import argparse
import csv
import gzip
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.capital import FACT_COLUMNS, build_facts  # noqa: E402

SOURCE_URL = "https://data.cityofnewyork.us/resource/fb86-vt7u.csv?$limit=100000&$order=reporting_period"
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "data", "capital_budget_fact.csv.gz")


def fetch(url=SOURCE_URL):
    with urllib.request.urlopen(url, timeout=240) as fh:
        return fh.read().decode("utf-8")


def write_gz(rows, path=OUT):
    with gzip.open(path, "wt", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FACT_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-raw", help="a saved copy of the source CSV, to rebuild offline")
    args = ap.parse_args()
    raw = open(args.from_raw, encoding="utf-8").read() if args.from_raw else fetch()
    source_rows, facts = build_facts(raw)
    path = write_gz(facts)
    latest = max(r["period"] for r in facts)
    latest_rows = [r for r in facts if r["period"] == latest]
    budget = sum(r["budget_usd"] for r in latest_rows)
    spend = sum(r["spend_usd"] for r in latest_rows)
    print("source rows:   %d" % len(source_rows))
    print("fact rows:     %d  (%d projects, %d periods) -> %s" % (
        len(facts), len({r['fms_id'] for r in facts}), len({r['period'] for r in facts}),
        os.path.relpath(path, HERE)))
    print("latest period: %s  %d projects  budget $%.1fB  spend $%.1fB (%.1f%%)" % (
        latest, len(latest_rows), budget / 1e9, spend / 1e9, (spend / budget * 100) if budget else 0))
    return 0


if __name__ == "__main__":
    sys.exit(main())

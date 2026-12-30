"""Build a static mirror of the dashboard for GitHub Pages.

The live app is the canonical one; this exists because the Vercel build slot can be rate-limited,
and a design nobody can open is not a design. It takes the same page, inlines a snapshot of the
data aggregated from the committed fact table, and shims fetch() so every interaction - tabs,
the tree, drill, search, replay, year and quarter, language, the motion - works with no server.

    python scripts/build_static.py --out dist/dashboard-static.html
"""
import argparse
import calendar
import csv as _csv
import gzip
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from app.capital import BOROUGH_AR, CATEGORY_AR, PHASE_AR, SOURCE, fiscal  # noqa: E402
from app.dashboard_ui import PAGE  # noqa: E402

FACT = os.path.join(ROOT, "data", "capital_budget_fact.csv.gz")
LIVE = "https://nyc-variance.vercel.app"

BANNER = """
<div id="staticBanner" style="position:relative;z-index:5;background:linear-gradient(90deg,rgba(244,124,45,.16),rgba(54,155,131,.12));
  border-bottom:1px solid rgba(236,207,117,.35);padding:9px 22px;font:12.5px/1.5 'Segoe UI',Tahoma,sans-serif;color:#eccf75;
  display:flex;gap:14px;flex-wrap:wrap;align-items:center;justify-content:space-between">
  <span><b>Static snapshot</b> of the live dashboard, built %(when)s from the same database.
  Every control works; the numbers do not change because nothing is being written.</span>
  <a href="%(live)s/dashboard" style="color:#f47c2d;text-decoration:none;border-bottom:1px dotted rgba(244,124,45,.6)">Open the API-backed version &rarr;</a>
</div>
"""

DIMS = ("agency", "borough", "category", "phase")


def period_end(period):
    y, m = int(period[:4]), int(period[4:6])
    return "%04d-%02d-%02d" % (y, m, calendar.monthrange(y, m)[1])


def label(p, fy, fq):
    return "FY%d Q%d" % (fy, fq)


def build_snapshot():
    """One row per (period, agency, borough, category, phase): the leaves the page aggregates."""
    periods = {}
    tables = {d: {} for d in DIMS}
    cells = {}
    with gzip.open(FACT, "rt", encoding="utf-8", newline="") as fh:
        for r in _csv.DictReader(fh):
            p = r["period"]
            if p not in periods:
                fy, fq = fiscal(p)
                periods[p] = {"period": p, "fiscal_year": fy, "fiscal_quarter": fq,
                              "period_end": period_end(p), "label": label(p, fy, fq)}
            keys = []
            for d in DIMS:
                key = r[d]
                tables[d].setdefault(key, None)
                keys.append(key)
            cell = cells.get((p,) + tuple(keys))
            if cell is None:
                cell = cells[(p,) + tuple(keys)] = [0.0, 0.0, 0, 0, 0]
            b, s = float(r["budget_usd"]), float(r["spend_usd"])
            cell[0] += b
            cell[1] += s
            cell[2] += 1
            if s > b and b > 0:
                cell[3] += 1
            if s == 0:
                cell[4] += 1

    order = sorted(periods)
    pidx = {p: i for i, p in enumerate(order)}
    dim_index = {}
    dim_rows = {}
    for d in DIMS:
        keys = sorted(tables[d])
        dim_index[d] = {k: i for i, k in enumerate(keys)}
        ar = {"borough": BOROUGH_AR, "category": CATEGORY_AR, "phase": PHASE_AR}.get(d, {})
        dim_rows[d] = [[k, k, ar.get(k, k)] for k in keys]

    flat = []
    for (p, a, b, c, f), cell in cells.items():
        flat.append([pidx[p], dim_index["agency"][a], dim_index["borough"][b],
                     dim_index["category"][c], dim_index["phase"][f],
                     round(cell[0], 2), round(cell[1], 2), cell[2], cell[3], cell[4]])
    flat.sort(key=lambda r: (r[0], r[1], r[2], r[3], r[4]))

    return {
        "generated": date.today().isoformat(),
        "source": SOURCE,
        "periods": [periods[p] for p in order],
        "dims": dim_rows,
        "cells": flat,
    }


SHIM = r"""
<script>
/* The static mirror: the page asks for /api/dash/*, and this answers from the snapshot in the file,
   with the same shapes the API returns. Nothing else about the page changes. */
window.SNAPSHOT = %(snapshot)s;
(function(){
  var S = window.SNAPSHOT;
  var periods = S.periods;
  var byPeriod = {};
  for(var i=0;i<S.cells.length;i++){
    var c = S.cells[i];
    (byPeriod[c[0]] = byPeriod[c[0]] || []).push(c);
  }
  function quarterEnd(fy, q){
    var months = {1:[fy-1,9],2:[fy-1,12],3:[fy,3],4:[fy,6]};
    var m = months[q] || [fy,6], y = m[0], mo = m[1];
    var last = new Date(y, mo, 0).getDate();
    return y + "-" + String(mo).padStart(2,"0") + "-" + String(last).padStart(2,"0");
  }
  function resolve(fy, q){
    if(!fy) return {row: periods[periods.length-1], exact: true};
    var end = quarterEnd(fy, q || 4), chosen = null;
    for(var i=0;i<periods.length;i++){ if(periods[i].period_end <= end) chosen = periods[i]; }
    if(!chosen) chosen = periods[0];
    var exact = !!q && chosen.fiscal_year === fy && chosen.fiscal_quarter === q;
    return {row: chosen, exact: exact};
  }
  function cellKey(filters){
    var out = {};
    for(var d in filters){ if(filters[d]) out[d] = S.dims[d].reduce(function(a,r,i){ return r[0]===filters[d] ? i : a; }, -1); }
    return out;
  }
  function agg(pIdx, filters){
    var f = cellKey(filters), list = byPeriod[pIdx] || [];
    var sum = {budget:0, spend:0, projects:0, over:0, ns:0};
    for(var i=0;i<list.length;i++){
      var c = list[i];
      if(f.agency !== undefined && c[1] !== f.agency) continue;
      if(f.borough !== undefined && c[2] !== f.borough) continue;
      if(f.category !== undefined && c[3] !== f.category) continue;
      if(f.phase !== undefined && c[4] !== f.phase) continue;
      sum.budget += c[5]; sum.spend += c[6]; sum.projects += c[7]; sum.over += c[8]; sum.ns += c[9];
    }
    return sum;
  }
  function kpis(pIdx, filters){
    var a = agg(pIdx, filters);
    return {budget: Math.round(a.budget*100)/100, spend: Math.round(a.spend*100)/100,
      remaining: Math.round((a.budget-a.spend)*100)/100,
      spend_pct: a.budget ? Math.round(a.spend/a.budget*10000)/100 : 0,
      projects: a.projects, over_budget: a.over, not_started: a.ns};
  }
  function group(pIdx, dim, filters, limit){
    var col = {agency:1, borough:2, category:3, phase:4}[dim];
    if(!col) return [];
    var f = cellKey(filters), list = byPeriod[pIdx] || [], acc = {};
    for(var i=0;i<list.length;i++){
      var c = list[i];
      if(f.agency !== undefined && c[1] !== f.agency) continue;
      if(f.borough !== undefined && c[2] !== f.borough) continue;
      if(f.category !== undefined && c[3] !== f.category) continue;
      if(f.phase !== undefined && c[4] !== f.phase) continue;
      var k = c[col];
      var cell = acc[k] || (acc[k] = [0,0,0,0,0]);
      cell[0] += c[5]; cell[1] += c[6]; cell[2] += c[7]; cell[3] += c[8]; cell[4] += c[9];
    }
    var total = 0;
    for(var kk in acc) total += acc[kk][0];
    var rows = Object.keys(acc).map(function(k){
      var cell = acc[k], lab = S.dims[dim][Number(k)];
      return {key: lab[0], label_en: lab[1], label_ar: lab[2],
        budget: Math.round(cell[0]*100)/100, spend: Math.round(cell[1]*100)/100,
        variance: Math.round((cell[0]-cell[1])*100)/100,
        spend_pct: cell[0] ? Math.round(cell[1]/cell[0]*10000)/100 : 0,
        share_pct: total ? Math.round(cell[0]/total*10000)/100 : 0,
        projects: cell[2], over_budget: cell[3], not_started: cell[4]};
    });
    rows.sort(function(a,b){ return b.budget - a.budget; });
    if(limit && rows.length > limit){
      var head = rows.slice(0, limit-1), tail = rows.slice(limit-1);
      var tb = 0, ts = 0, tp = 0;
      tail.forEach(function(r){ tb += r.budget; ts += r.spend; tp += r.projects; });
      head.push({key:"__other__", label_en:"Other", label_ar:"أخرى",
        budget: Math.round(tb*100)/100, spend: Math.round(ts*100)/100,
        variance: Math.round((tb-ts)*100)/100,
        spend_pct: tb ? Math.round(ts/tb*10000)/100 : 0,
        share_pct: total ? Math.round(tb/total*10000)/100 : 0,
        projects: tp, over_budget: 0, not_started: 0});
      rows = head;
    }
    return rows;
  }
  function params(url){
    var q = url.split("?")[1] || "", out = {};
    q.split("&").forEach(function(kv){ if(!kv) return; var p = kv.split("=");
      out[decodeURIComponent(p[0])] = decodeURIComponent(p[1] || ""); });
    return out;
  }
  function filtersOf(p){
    var f = {};
    ["agency","borough","category","phase"].forEach(function(d){ if(p[d]) f[d] = p[d]; });
    return f;
  }
  function answer(url){
    var path = url.split("?")[0], p = params(url), filters = filtersOf(p);
    var r = resolve(Number(p.fy) || null, Number(p.q) || null);
    var pi = r.row ? periods.indexOf(r.row) : periods.length-1;
    if(path.indexOf("/api/dash/meta") === 0){
      var last = periods[periods.length-1];
      return {source: S.source, latest_period: last.period, latest_label: last.label,
        periods: periods,
        years: Array.from(new Set(periods.map(function(x){ return x.fiscal_year; }))).sort(),
        quarters: [1,2,3,4],
        totals: kpis(periods.length-1, {})};
    }
    if(path.indexOf("/api/dash/summary") === 0){
      var k = kpis(pi, filters);
      var pk = pi > 0 ? kpis(pi-1, filters) : null;
      return {period: r.row.period, period_label: r.row.label, period_end: r.row.period_end, exact: r.exact,
        filters: filters, kpis: k,
        previous: {period: pi > 0 ? periods[pi-1].period : null,
                   spend: pk ? pk.spend : null, spend_pct: pk ? pk.spend_pct : null}};
    }
    if(path.indexOf("/api/dash/children") === 0){
      var by = p.by || "agency", limit = Number(p.limit) || 8;
      var rows = group(pi, by, filters, limit);
      var before = pi > 0 ? group(pi-1, by, filters, 10000) : [];
      var map = {};
      before.forEach(function(x){ map[x.key] = x.spend_pct; });
      rows.forEach(function(x){
        var prev = map[x.key];
        x.prev_spend_pct = (prev === undefined ? null : prev);
        x.growth_pp = (prev === undefined ? null : Math.round((x.spend_pct - prev)*100)/100);
      });
      return {by: by, period: r.row.period, period_label: r.row.label, exact: r.exact, rows: rows};
    }
    if(path.indexOf("/api/dash/breakdown") === 0){
      var byd = p.by || "agency";
      return {by: byd, period: r.row.period, period_label: r.row.label, exact: r.exact,
        rows: group(pi, byd, filters, Number(p.limit) || 9)};
    }
    if(path.indexOf("/api/dash/trend") === 0){
      return {rows: periods.map(function(x, i){
        var kk = kpis(i, filters);
        return {period: x.period, fiscal_year: x.fiscal_year, fiscal_quarter: x.fiscal_quarter,
          budget: kk.budget, spend: kk.spend, spend_pct: kk.spend_pct};
      })};
    }
    return {};
  }
  var real = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function(url, opts){
    var u = String(url);
    if(u.indexOf("/api/dash/") === 0){
      return Promise.resolve(new Response(JSON.stringify(answer(u)), {status:200, headers:{"content-type":"application/json"}}));
    }
    return real ? real(url, opts) : Promise.reject(new Error("offline"));
  };
})();
</script>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "dist", "dashboard-static.html"))
    args = ap.parse_args()
    snap = build_snapshot()
    page = PAGE
    # the mirror lives on GitHub Pages, where the app's own routes do not exist
    page = page.replace('href="/powerbi"', 'href="%s/powerbi"' % LIVE)
    page = page.replace('href="/status"', 'href="%s/status"' % LIVE)
    page = page.replace('href="/"', 'href="%s/"' % LIVE)
    page = page.replace('href="/api/dash/powerbi/fact_capital_budget.csv"',
                        'href="%s/api/dash/powerbi/fact_capital_budget.csv"' % LIVE)
    shim = SHIM % {"snapshot": json.dumps(snap, separators=(",", ":"), ensure_ascii=False)}
    page = page.replace("<body>", "<body>" + BANNER % {"when": snap["generated"], "live": LIVE} + shim, 1)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("wrote %s (%.1f KB, %d periods, %d cells)" % (
        args.out, os.path.getsize(args.out) / 1024, len(snap["periods"]), len(snap["cells"])))


if __name__ == "__main__":
    main()

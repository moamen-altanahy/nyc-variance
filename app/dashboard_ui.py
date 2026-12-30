"""The dashboard page: one HTML string, no build step, no CDN.

Dark, dense, and built for a screen someone is being shown: a radial gauge against the budget
target, KPI tiles, a drill panel by borough and by category, a trend line, and a table that
follows whichever bar was clicked. Arabic and English, right-to-left when Arabic. Every figure
comes from /api/dash/*, which reads Postgres; the page ships no data of its own.
"""

PAGE = r"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>لوحة الموازنة الرأسمالية — تحليل الانحراف</title>
<meta name="description" content="Capital budget against spend to date, by borough and by category, from New York City's own capital projects reporting.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='14' fill='%230b1120' stroke='%2322d3ee' stroke-width='3'/%3E%3C/svg%3E">
<style>
  :root{
    --bg:#070b14; --bg2:#0b1120; --panel:#0f172a; --panel2:#131e35; --line:#1e2a44;
    --ink:#e8eefc; --muted:#8ea0bf; --dim:#5d7095;
    --accent:#22d3ee; --accent2:#3b82f6; --good:#34d399; --warn:#fbbf24; --bad:#fb7185;
    --gauge: 27.7;
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    background:
      radial-gradient(1200px 600px at 80% -10%, rgba(34,211,238,.10), transparent 60%),
      radial-gradient(900px 500px at 0% 100%, rgba(59,130,246,.10), transparent 55%),
      var(--bg);
    color:var(--ink);
    font-family:"Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,-apple-system,sans-serif;
    font-variant-numeric:tabular-nums;
    min-height:100vh;
  }
  a{color:inherit}
  .wrap{max-width:1360px;margin:0 auto;padding:18px 16px 40px}
  header.top{display:flex;gap:14px;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;margin-bottom:14px}
  .brand{display:flex;gap:12px;align-items:center}
  .pulse{width:10px;height:10px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 0 rgba(34,211,238,.6);animation:pulse 2.4s infinite}
  @keyframes pulse{0%{box-shadow:0 0 0 0 rgba(34,211,238,.55)}70%{box-shadow:0 0 0 12px rgba(34,211,238,0)}100%{box-shadow:0 0 0 0 rgba(34,211,238,0)}}
  .brand h1{margin:0;font-size:19px;letter-spacing:.2px}
  .brand p{margin:3px 0 0;font-size:12px;color:var(--muted)}
  .tools{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  .seg{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden;background:var(--panel)}
  .seg button{background:transparent;border:0;color:var(--muted);padding:7px 14px;font:inherit;font-size:12.5px;cursor:pointer;transition:.18s}
  .seg button.on{background:linear-gradient(135deg,var(--accent2),var(--accent));color:#04121c;font-weight:700}
  .chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:6px 12px;font-size:12px;color:var(--muted);text-decoration:none;transition:.18s}
  .chip:hover{border-color:var(--accent);color:var(--ink)}
  .filters{display:flex;gap:10px;align-items:end;flex-wrap:wrap;margin-bottom:14px}
  .field{display:flex;flex-direction:column;gap:5px}
  .field label{font-size:11px;color:var(--dim);letter-spacing:.3px}
  select{background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:10px;padding:9px 12px;font:inherit;font-size:13px;min-width:118px;cursor:pointer}
  select:focus{outline:2px solid rgba(34,211,238,.5);outline-offset:1px}
  .asof{font-size:12px;color:var(--muted);padding:9px 12px;border:1px dashed var(--line);border-radius:10px}
  .asof b{color:var(--accent);font-weight:600}
  .grid{display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}
  @media(min-width:900px){
    .grid{grid-template-columns:300px minmax(0,1.25fr) minmax(0,1fr);grid-template-areas:"kpi gauge drill" "kpi trend phase" "table table table"}
    .kpis{grid-area:kpi}.gauge-card{grid-area:gauge}.drill-card{grid-area:drill}.trend-card{grid-area:trend}.phase-card{grid-area:phase}.table-card{grid-area:table}
  }
  .card{background:linear-gradient(180deg,rgba(19,30,53,.92),rgba(15,23,42,.92));border:1px solid var(--line);border-radius:16px;padding:14px;box-shadow:0 18px 40px -28px rgba(0,0,0,.9)}
  .card h2{margin:0 0 10px;font-size:12px;letter-spacing:.6px;text-transform:uppercase;color:var(--dim);font-weight:600}
  .kpis{display:grid;grid-template-columns:1fr 1fr;gap:10px;align-content:start}
  .kpi{border:1px solid var(--line);border-radius:12px;padding:10px 11px;background:rgba(11,17,32,.6);transition:.25s}
  .kpi:hover{border-color:#2b3c60;transform:translateY(-1px)}
  .kpi .k{font-size:10.5px;color:var(--dim);letter-spacing:.4px}
  .kpi .v{font-size:17px;font-weight:700;margin-top:5px;letter-spacing:-.2px}
  .kpi .s{font-size:10.5px;color:var(--muted);margin-top:3px}
  .kpi.accent .v{color:var(--accent)}
  .kpi.good .v{color:var(--good)}
  .kpi.bad .v{color:var(--bad)}
  .kpi.warn .v{color:var(--warn)}
  .gauge-card{display:flex;flex-direction:column;align-items:center}
  .gauge-wrap{position:relative;width:100%;max-width:340px}
  .gauge-wrap svg{width:100%;height:auto;display:block;overflow:visible}
  .gauge-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none;padding-top:6px}
  .gauge-value{font-size:40px;font-weight:800;letter-spacing:-1.4px;line-height:1;background:linear-gradient(135deg,#e8eefc,#7dd3fc);-webkit-background-clip:text;background-clip:text;color:transparent}
  .gauge-value small{font-size:16px;font-weight:600;letter-spacing:0;color:var(--accent);-webkit-text-fill-color:var(--accent)}
  .gauge-label{font-size:11.5px;color:var(--muted);margin-top:8px;text-align:center;max-width:180px;line-height:1.5}
  .gauge-foot{display:flex;gap:16px;flex-wrap:wrap;justify-content:center;margin-top:8px;font-size:11.5px;color:var(--muted)}
  .gauge-foot b{color:var(--ink);font-weight:600}
  .tabs{display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap}
  .tabs button{background:rgba(11,17,32,.6);border:1px solid var(--line);color:var(--muted);border-radius:9px;padding:6px 11px;font:inherit;font-size:12px;cursor:pointer;transition:.18s}
  .tabs button.on{background:rgba(34,211,238,.14);border-color:rgba(34,211,238,.55);color:var(--accent)}
  .bars{display:flex;flex-direction:column;gap:9px}
  .bar{display:grid;grid-template-columns:minmax(74px,1fr) minmax(0,2.1fr) 54px;gap:8px;align-items:center;cursor:pointer;border-radius:8px;padding:3px 2px;transition:.18s}
  .bar:hover{background:rgba(34,211,238,.06)}
  .bar.sel{background:rgba(34,211,238,.10);box-shadow:inset 0 0 0 1px rgba(34,211,238,.35)}
  .bar .name{font-size:11.5px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .bar .track{position:relative;height:16px;border-radius:6px;background:rgba(148,163,184,.12);overflow:hidden}
  .bar .fill{position:absolute;inset-block:0;inset-inline-start:0;border-radius:6px;background:linear-gradient(90deg,rgba(59,130,246,.85),rgba(34,211,238,.85));width:0;transition:width .8s cubic-bezier(.22,1,.36,1)}
  .bar .spend{position:absolute;inset-block:0;inset-inline-start:0;border-radius:6px;background:linear-gradient(90deg,rgba(251,191,36,.85),rgba(52,211,153,.9));width:0;transition:width .8s cubic-bezier(.22,1,.36,1) .12s}
  .bar .pct{font-size:11px;color:var(--ink);text-align:end}
  .legend{display:flex;gap:14px;font-size:10.5px;color:var(--dim);margin-top:10px}
  .legend i{display:inline-block;width:9px;height:9px;border-radius:3px;margin-inline-end:5px}
  .trend-card{min-height:150px}
  .phase-card .bars{gap:7px}
  .phase-card .bar{grid-template-columns:minmax(64px,1fr) minmax(0,1.7fr) 46px}
  .axis{display:flex;justify-content:space-between;font-size:10px;color:var(--dim);margin-top:6px;direction:ltr}
  @media(max-width:700px){
    th,td{padding:7px 8px;font-size:11.5px}
    #tbl td:nth-child(2),#tbl th:nth-child(2),#tbl td:nth-child(4),#tbl th:nth-child(4){display:none}
    .gauge-value{font-size:34px}
  }
  .table-card{grid-column:1/-1}
  .scroll{overflow:auto;max-height:420px;border-radius:10px;border:1px solid var(--line)}
  table{width:100%;border-collapse:collapse;font-size:12.5px}
  th,td{padding:9px 11px;text-align:start;white-space:nowrap;border-bottom:1px solid rgba(30,42,68,.7)}
  thead th{position:sticky;top:0;background:#101a2e;color:var(--dim);font-size:11px;font-weight:600;letter-spacing:.3px;z-index:1}
  tbody tr{transition:.15s}
  tbody tr:hover{background:rgba(34,211,238,.05)}
  td.num{text-align:end;font-variant-numeric:tabular-nums}
  .tag{display:inline-block;padding:2px 8px;border-radius:999px;font-size:10.5px;border:1px solid transparent}
  .t-low{background:rgba(251,191,36,.12);color:var(--warn);border-color:rgba(251,191,36,.3)}
  .t-mid{background:rgba(59,130,246,.12);color:#93c5fd;border-color:rgba(59,130,246,.3)}
  .t-ok{background:rgba(52,211,153,.12);color:var(--good);border-color:rgba(52,211,153,.3)}
  .t-over{background:rgba(251,113,133,.12);color:var(--bad);border-color:rgba(251,113,133,.3)}
  footer{margin-top:18px;font-size:11px;color:var(--dim);display:flex;gap:14px;flex-wrap:wrap;justify-content:space-between}
  footer a{color:var(--muted);text-decoration:none;border-bottom:1px dotted var(--line)}
  .loading{opacity:.45;transition:.2s}
  .fade{animation:fade .45s ease both}
  @keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  .empty{padding:22px;text-align:center;color:var(--dim);font-size:12.5px}
  .sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
  [dir="rtl"] .bar .pct{text-align:start}
</style>
</head>
<body>
<div class="wrap">
  <header class="top">
    <div class="brand">
      <span class="pulse" aria-hidden="true"></span>
      <div>
        <h1 id="t-title">Capital budget against spend</h1>
        <p id="t-sub">NYC Open Data · Capital Projects Dashboard · budget and spend to date, as reported</p>
      </div>
    </div>
    <div class="tools">
      <div class="seg" role="group" aria-label="Language">
        <button id="lang-ar" type="button">عربي</button>
        <button id="lang-en" class="on" type="button">English</button>
      </div>
      <a class="chip" href="/status" id="t-status">System status</a>
      <a class="chip" href="/powerbi" id="t-pbi">Power BI data</a>
      <a class="chip" href="/" id="t-home">Report</a>
    </div>
  </header>

  <section class="filters" aria-label="Filters">
    <div class="field"><label id="t-fy" for="fy">Fiscal year</label><select id="fy"></select></div>
    <div class="field"><label id="t-q" for="q">Quarter</label><select id="q"></select></div>
    <div class="field"><label id="t-boro" for="borough">Borough</label><select id="borough"></select></div>
    <span class="asof" id="asof"></span>
  </section>

  <main class="grid">
    <section class="card kpis" id="kpis" aria-live="polite"></section>

    <section class="card gauge-card">
      <h2 id="t-gauge">Spend against budget</h2>
      <div class="gauge-wrap">
        <svg viewBox="0 0 320 300" role="img" aria-labelledby="gauge-title">
          <title id="gauge-title">Spend against budget</title>
          <defs>
            <linearGradient id="gArc" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0%" stop-color="#3b82f6"/><stop offset="55%" stop-color="#22d3ee"/><stop offset="100%" stop-color="#34d399"/>
            </linearGradient>
            <filter id="gGlow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>
          <path id="track" fill="none" stroke="#1b2740" stroke-width="18" stroke-linecap="round"/>
          <path id="target" fill="none" stroke="#fbbf24" stroke-width="3" stroke-linecap="round" opacity=".85"/>
          <path id="value" fill="none" stroke="url(#gArc)" stroke-width="18" stroke-linecap="round" filter="url(#gGlow)"/>
          <g id="ticks"></g>
          <line id="needle" x1="160" y1="168" x2="160" y2="86" stroke="#e8eefc" stroke-width="2.5" stroke-linecap="round" opacity=".9"/>
          <circle cx="160" cy="168" r="5.5" fill="#e8eefc"/>
        </svg>
        <div class="gauge-center">
          <div class="gauge-value"><span id="gv">0</span><small>%</small></div>
          <div class="gauge-label" id="t-gauge-label">of the total budget spent by the report date</div>
        </div>
      </div>
      <div class="gauge-foot">
        <span id="t-target-label">Target</span> <b>100%</b>
        <span id="t-prev-label">Previous report</span> <b id="gprev">—</b>
      </div>
    </section>

    <section class="card drill-card">
      <h2 id="t-drill">Drill-through</h2>
      <div class="tabs" role="tablist">
        <button type="button" class="on" data-by="borough" id="t-by-boro" role="tab">Borough</button>
        <button type="button" data-by="category" id="t-by-cat" role="tab">Category</button>
      </div>
      <div class="bars" id="bars"></div>
      <div class="legend">
        <span><i style="background:linear-gradient(90deg,#3b82f6,#22d3ee)"></i><span id="t-legend-budget">Budget</span></span>
        <span><i style="background:linear-gradient(90deg,#fbbf24,#34d399)"></i><span id="t-legend-spend">Spend</span></span>
      </div>
    </section>

    <section class="card trend-card">
      <h2 id="t-trend">Spend across reports</h2>
      <svg id="trend" viewBox="0 0 620 130" preserveAspectRatio="none" style="width:100%;height:130px" role="img" aria-label="Spend share over reporting periods">
        <defs><linearGradient id="tFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="rgba(34,211,238,.35)"/><stop offset="100%" stop-color="rgba(34,211,238,0)"/>
        </linearGradient></defs>
        <path id="trend-area" fill="url(#tFill)" d=""/>
        <path id="trend-line" fill="none" stroke="#22d3ee" stroke-width="2.5" stroke-linejoin="round" d=""/>
        <g id="trend-dots"></g>
      </svg>
      <div class="axis" id="trend-axis"></div>
    </section>

    <section class="card phase-card">
      <h2 id="t-phase">Project phases</h2>
      <div class="bars" id="phaseBars"></div>
    </section>

    <section class="card table-card">
      <h2 id="t-table">Table</h2>
      <div class="tabs" role="tablist">
        <button type="button" class="on" data-table="projects" id="t-tab-projects" role="tab">Largest project variances</button>
        <button type="button" data-table="margin" id="t-tab-margin" role="tab">Category margin</button>
      </div>
      <div class="scroll"><table id="tbl"><thead></thead><tbody></tbody></table></div>
    </section>
  </main>

  <footer>
    <span>Moamen Altanahy · <a href="https://data.cityofnewyork.us/City-Government/Capital-Projects-Dashboard-Citywide-Budget-and-Sc/gyhf-rsr3" target="_blank" rel="noopener" id="t-source">Source</a></span>
    <span id="t-foot">Every figure on this page is read from the project's PostgreSQL database through its own API.</span>
  </footer>
</div>

<script>
(function(){
  "use strict";
  var LANG = "en";
  var state = { fy:null, q:null, borough:"", by:"borough", table:"projects", meta:null, selected:null };

  var T = {
    ar: {
      title:"الموازنة الرأسمالية مقابل المصروف",
      sub:"بيانات نيويورك المفتوحة · لوحة المشروعات الرأسمالية · الموازنة والمصروف حتى تاريخ التقرير",
      status:"حالة النظام", pbi:"بيانات Power BI", home:"التقرير",
      fy:"السنة المالية", q:"الربع", boro:"الحي", all:"الكل",
      gauge:"المصروف من الموازنة", gaugeLabel:"من الموازنة الكلية مصروف حتى تاريخ التقرير",
      targetLabel:"الهدف", prevLabel:"التقرير السابق", drill:"التفصيل",
      byBoro:"الأحياء", byCat:"الفئات", legendBudget:"الموازنة", legendSpend:"المصروف",
      trend:"المصروف عبر التقارير", table:"الجدول", phase:"مراحل المشروعات",
      tabProjects:"أكبر فروق المشروعات", tabMargin:"هامش الفئات",
      kBudget:"الموازنة", kSpend:"المصروف", kRemaining:"المتبقي", kProjects:"المشروعات",
      kOver:"تجاوزت الموازنة", kNotStarted:"لم يبدأ صرفها",
      colProject:"المشروع", colAgency:"الجهة", colBoro:"الحي", colCat:"الفئة", colPhase:"المرحلة",
      colBudget:"الموازنة", colSpend:"المصروف", colVar:"الفرق", colPct:"نسبة الصرف",
      colShare:"الحصة", colCount:"عدد",
      asOf:"حتى تقرير", asOfExact:"تقرير", noReport:"لا يوجد تقرير في هذا الربع؛ الأرقام من",
      foot:"كل رقم في هذه الصفحة يقرأ من قاعدة بيانات PostgreSQL عبر واجهة البرمجة الخاصة بالمشروع.",
      source:"المصدر", loading:"جارٍ التحميل…", empty:"لا توجد بيانات لهذا الاختيار.",
      kpiFoot:"مشروعًا", pctBudget:"من الموازنة", spendDelta:"مقارنة بالتقرير السابق"
    },
    en: {
      title:"Capital budget against spend",
      sub:"NYC Open Data · Capital Projects Dashboard · budget and spend to date, as reported",
      status:"System status", pbi:"Power BI data", home:"Report",
      fy:"Fiscal year", q:"Quarter", boro:"Borough", all:"All",
      gauge:"Spend against budget", gaugeLabel:"of the total budget spent by the report date",
      targetLabel:"Target", prevLabel:"Previous report", drill:"Drill-through",
      byBoro:"Borough", byCat:"Category", legendBudget:"Budget", legendSpend:"Spend",
      trend:"Spend across reports", table:"Table", phase:"Project phases",
      tabProjects:"Largest project variances", tabMargin:"Category margin",
      kBudget:"Budget", kSpend:"Spent", kRemaining:"Remaining", kProjects:"Projects",
      kOver:"Over budget", kNotStarted:"Not started",
      colProject:"Project", colAgency:"Agency", colBoro:"Borough", colCat:"Category", colPhase:"Phase",
      colBudget:"Budget", colSpend:"Spent", colVar:"Variance", colPct:"Spent %",
      colShare:"Share", colCount:"Count",
      asOf:"as of report", asOfExact:"report", noReport:"No report in this quarter; figures are from",
      foot:"Every figure on this page is read from the project's PostgreSQL database through its own API.",
      source:"Source", loading:"Loading…", empty:"No data for this selection.",
      kpiFoot:"projects", pctBudget:"of budget", spendDelta:"vs previous report"
    }
  };
  function t(k){ return (T[LANG] && T[LANG][k]) || k; }

  var el = function(id){ return document.getElementById(id); };
  function money(v){
    if (v === null || v === undefined) return "—";
    var abs = Math.abs(v);
    if (abs >= 1e9) return "$" + (v/1e9).toFixed(abs >= 1e10 ? 1 : 2) + "B";
    if (abs >= 1e6) return "$" + (v/1e6).toFixed(abs >= 1e7 ? 0 : 1) + "M";
    if (abs >= 1e3) return "$" + (v/1e3).toFixed(0) + "K";
    return "$" + v.toFixed(0);
  }
  function pct(v){ return (v===null||v===undefined) ? "—" : (Math.round(v*10)/10) + "%"; }
  // Latin digits in both languages: Arabic-Indic digits next to "$160.1B" read as two systems
  function num(v){ return (v||0).toLocaleString("en-US"); }
  function esc(s){ return String(s===null||s===undefined?"":s).replace(/[&<>"]/g, function(c){ return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]; }); }

  function get(url){
    return fetch(url, {headers:{"accept":"application/json"}}).then(function(r){
      if(!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }

  // ---------- gauge geometry: a 250-degree arc from lower-left to lower-right
  var START = 215, SWEEP = 290, CX = 160, CY = 168, R = 118;
  function polar(deg){
    var rad = (deg - 90) * Math.PI / 180;
    return [CX + R * Math.cos(rad), CY + R * Math.sin(rad)];
  }
  function arcPath(fromDeg, toDeg){
    var a = polar(fromDeg), b = polar(toDeg);
    var large = Math.abs(toDeg - fromDeg) > 180 ? 1 : 0;
    return "M" + a[0].toFixed(2) + " " + a[1].toFixed(2) + " A" + R + " " + R + " 0 " + large + " 1 " + b[0].toFixed(2) + " " + b[1].toFixed(2);
  }
  var gaugeReady = false;
  function drawGauge(value){
    if(!gaugeReady){
      el("track").setAttribute("d", arcPath(START, START + SWEEP));
      el("target").setAttribute("d", arcPath(START + SWEEP - 2, START + SWEEP));
      var ticks = el("ticks"), html = "";
      for (var i = 0; i <= 10; i++){
        var deg = START + SWEEP * (i/10), p1 = polar(deg), p2 = polar(deg);
        var inner = [CX + (R-16) * Math.cos((deg-90)*Math.PI/180), CY + (R-16) * Math.sin((deg-90)*Math.PI/180)];
        html += '<line x1="'+inner[0].toFixed(1)+'" y1="'+inner[1].toFixed(1)+'" x2="'+p2[0].toFixed(1)+'" y2="'+p2[1].toFixed(1)+'" stroke="#2a3a5c" stroke-width="1.5"/>';
      }
      ticks.innerHTML = html;
      gaugeReady = true;
    }
    var v = Math.max(0, Math.min(value, 100));
    el("value").setAttribute("d", arcPath(START, START + Math.max(SWEEP * v/100, 0.4)));
    el("needle").setAttribute("transform", "rotate(" + (START + SWEEP * v/100) + " " + CX + " " + CY + ")");
    countTo(el("gv"), v, 1);
  }

  var countTimers = {};
  function countTo(node, target, decimals){
    if(!node) return;
    var key = node.id || Math.random();
    if(countTimers[key]) cancelAnimationFrame(countTimers[key]);
    var start = parseFloat((node.dataset.value||"0")) || 0, t0 = performance.now(), dur = 700;
    function step(now){
      var p = Math.min((now - t0)/dur, 1), e = 1 - Math.pow(1-p, 3);
      var val = start + (target - start) * e;
      node.textContent = val.toFixed(decimals);
      if(p < 1) countTimers[key] = requestAnimationFrame(step);
      else node.dataset.value = String(target);
    }
    countTimers[key] = requestAnimationFrame(step);
  }

  function kpiCard(k, v, s, cls){
    return '<div class="kpi '+(cls||'')+'"><div class="k">'+esc(k)+'</div><div class="v">'+v+'</div><div class="s">'+esc(s||'')+'</div></div>';
  }

  function renderKpis(s){
    var h = "";
    h += kpiCard(t("kBudget"), money(s.budget), num(s.projects) + " " + t("kpiFoot"));
    h += kpiCard(t("kSpend"), money(s.spend), pct(s.spend_pct) + " " + t("pctBudget"), "accent");
    h += kpiCard(t("kRemaining"), money(s.remaining), pct(100 - s.spend_pct) + " " + t("pctBudget"));
    h += kpiCard(t("kOver"), num(s.over_budget), t("kpiFoot"), s.over_budget ? "bad" : "good");
    h += kpiCard(t("kNotStarted"), num(s.not_started), t("kpiFoot"), s.not_started ? "warn" : "good");
    h += kpiCard(t("kProjects"), num(s.projects), t("kpiFoot"), "good");
    el("kpis").innerHTML = h;
    el("kpis").classList.remove("fade"); void el("kpis").offsetWidth; el("kpis").classList.add("fade");
  }

  function renderBars(rows, target, dimension){
    var node = el(target || "bars");
    if(!rows || !rows.length){ node.innerHTML = '<div class="empty">'+esc(t("empty"))+'</div>'; return; }
    var max = Math.max.apply(null, rows.map(function(r){ return r.budget; }).concat([1]));
    var html = rows.map(function(r){
      var w = Math.max(r.budget/max*100, 1.5), sw = Math.min(r.spend/max*100, 100);
      var sel = "";
      if(dimension === "borough" && state.borough === r.key) sel = " sel";
      if(dimension === "category" && state.selected && state.selected.key === r.key) sel = " sel";
      var label = LANG === "ar" ? r.label_ar : r.label_en;
      var clickable = r.key !== "__other__";
      return '<div class="bar'+sel+(clickable?"":" static")+'" data-key="'+esc(r.key)+'" title="'+esc(label)+' — '+money(r.budget)+' / '+money(r.spend)+'">'+
        '<span class="name">'+esc(label)+'</span>'+
        '<span class="track"><span class="fill" style="width:'+w.toFixed(2)+'%"></span><span class="spend" style="width:'+sw.toFixed(2)+'%"></span></span>'+
        '<span class="pct">'+pct(r.spend_pct)+'</span></div>';
    }).join("");
    node.innerHTML = html;
    if(!dimension) return;
    Array.prototype.forEach.call(node.querySelectorAll(".bar"), function(row){
      row.addEventListener("click", function(){
        var key = row.getAttribute("data-key");
        if(key === "__other__") return;
        if(dimension === "borough"){
          // drilling a borough filters the whole page and moves the panel to the categories
          // inside it, which is what a drill-through is for
          state.borough = (state.borough === key) ? "" : key;
          el("borough").value = state.borough;
          state.selected = null;
          state.by = "category";
          Array.prototype.forEach.call(document.querySelectorAll("[data-by]"), function(b){
            b.classList.toggle("on", b.getAttribute("data-by") === "category");
          });
        } else {
          state.selected = (state.selected && state.selected.key === key) ? null : {key:key, by:dimension};
        }
        refresh(true);
      });
    });
  }

  function renderTrend(rows){
    if(!rows.length) return;
    var max = Math.max.apply(null, rows.map(function(r){ return r.spend_pct; }).concat([1]));
    var W = 620, H = 130, pad = 10;
    var pts = rows.map(function(r,i){
      var x = pad + (W - pad*2) * (rows.length === 1 ? 0.5 : i/(rows.length-1));
      var y = H - pad - (H - pad*2) * (r.spend_pct/max);
      return [x,y];
    });
    var line = pts.map(function(p,i){ return (i? "L":"M") + p[0].toFixed(1) + " " + p[1].toFixed(1); }).join(" ");
    var area = line + " L" + pts[pts.length-1][0].toFixed(1) + " " + (H-pad) + " L" + pts[0][0].toFixed(1) + " " + (H-pad) + " Z";
    el("trend-line").setAttribute("d", line);
    el("trend-area").setAttribute("d", area);
    var len = el("trend-line").getTotalLength ? el("trend-line").getTotalLength() : 1000;
    el("trend-line").style.strokeDasharray = len; el("trend-line").style.strokeDashoffset = len;
    el("trend-line").style.transition = "stroke-dashoffset 1s ease";
    requestAnimationFrame(function(){ el("trend-line").style.strokeDashoffset = 0; });
    el("trend-axis").innerHTML = rows.map(function(r){
      return "<span>" + esc(r.period) + "</span>";
    }).join("");
    el("trend-dots").innerHTML = pts.map(function(p,i){
      var last = i === pts.length-1;
      return '<circle cx="'+p[0].toFixed(1)+'" cy="'+p[1].toFixed(1)+'" r="'+(last?4:2.6)+'" fill="'+(last?"#22d3ee":"#3b82f6")+'" opacity="'+(last?1:.75)+'"/>';
    }).join("");
  }

  function renderTable(kind, rows){
    var head, body;
    if(kind === "margin"){
      head = [t("colCat"), t("colBudget"), t("colSpend"), t("colVar"), t("colPct"), t("colShare")];
      body = rows.map(function(r){
        return "<tr><td>"+esc(LANG==="ar"?r.label_ar:r.label_en)+"</td>"+
          '<td class="num">'+money(r.budget)+"</td>"+
          '<td class="num">'+money(r.spend)+"</td>"+
          '<td class="num">'+money(r.variance)+"</td>"+
          '<td class="num">'+badge(r.spend_pct)+"</td>"+
          '<td class="num">'+pct(r.share_pct)+"</td></tr>";
      }).join("");
    } else {
      head = [t("colProject"), t("colAgency"), t("colBoro"), t("colPhase"), t("colBudget"), t("colSpend"), t("colVar"), t("colPct")];
      body = rows.map(function(r){
        return "<tr><td>"+esc(r.project_name || r.fms_id)+"</td>"+
          "<td>"+esc(r.agency)+"</td>"+
          "<td>"+esc(LANG==="ar"?r.borough_ar:r.borough)+"</td>"+
          "<td>"+esc(r.phase)+"</td>"+
          '<td class="num">'+money(r.budget)+"</td>"+
          '<td class="num">'+money(r.spend)+"</td>"+
          '<td class="num">'+money(r.variance)+"</td>"+
          '<td class="num">'+badge(r.spend_pct)+"</td></tr>";
      }).join("");
    }
    el("tbl").querySelector("thead").innerHTML = "<tr>" + head.map(function(h){ return "<th>"+esc(h)+"</th>"; }).join("") + "</tr>";
    el("tbl").querySelector("tbody").innerHTML = body || '<tr><td colspan="'+head.length+'"><div class="empty">'+esc(t("empty"))+"</div></td></tr>";
    var card = el("tbl").closest(".table-card");
    card.classList.remove("fade"); void card.offsetWidth; card.classList.add("fade");
  }

  function badge(p){
    var cls = p > 100 ? "t-over" : (p >= 60 ? "t-ok" : (p >= 25 ? "t-mid" : "t-low"));
    return '<span class="tag '+cls+'">'+pct(p)+"</span>";
  }

  function query(){
    var p = [];
    if(state.fy) p.push("fy=" + state.fy);
    if(state.q) p.push("q=" + state.q);
    if(state.borough) p.push("borough=" + encodeURIComponent(state.borough));
    if(state.selected && state.selected.by === "category") p.push("category=" + encodeURIComponent(state.selected.key));
    return p.length ? "?" + p.join("&") : "";
  }

  function refresh(animate){
    var q = query();
    var card = el("kpis");
    if(animate){ card.classList.add("loading"); }
    Promise.all([
      get("/api/dash/summary" + q),
      get("/api/dash/breakdown" + q + (q ? "&" : "?") + "by=" + state.by),
      get("/api/dash/trend" + q),
      get("/api/dash/" + (state.table === "margin" ? "margin" : "projects") + q),
      get("/api/dash/breakdown" + q + (q ? "&" : "?") + "by=phase&limit=7")
    ]).then(function(res){
      var s = res[0], bars = res[1], trend = res[2], table = res[3];
      renderKpis(s.kpis);
      drawGauge(s.kpis.spend_pct);
      el("gprev").textContent = s.previous && s.previous.spend_pct !== null && s.previous.spend_pct !== undefined
        ? pct(s.previous.spend_pct) + " · " + (s.previous.period || "") : "—";
      renderBars(bars.rows, "bars", state.by);
      renderBars(res[4].rows, "phaseBars", null);
      renderTrend(trend.rows);
      renderTable(state.table, table.rows);
      var asof = el("asof");
      var label = s.period_label || s.period;
      asof.innerHTML = (s.exact === false ? esc(t("noReport")) + " " : esc(t("asOf")) + " ") + "<b>" + esc(label) + "</b>";
      card.classList.remove("loading");
    }).catch(function(err){
      card.classList.remove("loading");
      el("bars").innerHTML = '<div class="empty">' + esc(err.message) + "</div>";
    });
  }

  function fillSelects(meta){
    var fy = el("fy"), q = el("q"), b = el("borough");
    fy.innerHTML = meta.years.map(function(y){ return '<option value="'+y+'">'+y+"</option>"; }).join("");
    q.innerHTML = '<option value="">'+esc(t("all"))+"</option>" + meta.quarters.map(function(x){ return '<option value="'+x+'">Q'+x+"</option>"; }).join("");
    b.innerHTML = '<option value="">'+esc(t("all"))+"</option>" + meta.boroughs.map(function(x){ return '<option value="'+esc(x.key)+'">'+esc(LANG==="ar"?x.ar:x.key)+"</option>"; }).join("");
    var latest = meta.periods[meta.periods.length-1];
    fy.value = String(latest.fiscal_year);
    q.value = String(latest.fiscal_quarter);
    state.fy = latest.fiscal_year; state.q = latest.fiscal_quarter;
  }

  function applyLang(){
    document.documentElement.lang = LANG;
    document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
    el("t-title").textContent = t("title");
    el("t-sub").textContent = t("sub");
    el("t-status").textContent = t("status");
    el("t-pbi").textContent = t("pbi");
    el("t-home").textContent = t("home");
    el("t-fy").textContent = t("fy");
    el("t-q").textContent = t("q");
    el("t-boro").textContent = t("boro");
    el("t-gauge").textContent = t("gauge");
    el("t-gauge-label").textContent = t("gaugeLabel");
    el("t-target-label").textContent = t("targetLabel");
    el("t-prev-label").textContent = t("prevLabel");
    el("t-drill").textContent = t("drill");
    el("t-by-boro").textContent = t("byBoro");
    el("t-by-cat").textContent = t("byCat");
    el("t-legend-budget").textContent = t("legendBudget");
    el("t-legend-spend").textContent = t("legendSpend");
    el("t-trend").textContent = t("trend");
    el("t-phase").textContent = t("phase");
    el("t-table").textContent = t("table");
    el("t-tab-projects").textContent = t("tabProjects");
    el("t-tab-margin").textContent = t("tabMargin");
    el("t-source").textContent = t("source");
    el("t-foot").textContent = t("foot");
    el("lang-ar").classList.toggle("on", LANG === "ar");
    el("lang-en").classList.toggle("on", LANG === "en");
    if(state.meta) fillSelects(state.meta);
    refresh(true);
  }

  el("lang-ar").addEventListener("click", function(){ if(LANG!=="ar"){ LANG="ar"; applyLang(); } });
  el("lang-en").addEventListener("click", function(){ if(LANG!=="en"){ LANG="en"; applyLang(); } });
  el("fy").addEventListener("change", function(){ state.fy = this.value ? parseInt(this.value,10) : null; refresh(true); });
  el("q").addEventListener("change", function(){ state.q = this.value ? parseInt(this.value,10) : null; refresh(true); });
  el("borough").addEventListener("change", function(){ state.borough = this.value; state.selected = null; refresh(true); });
  Array.prototype.forEach.call(document.querySelectorAll("[data-by]"), function(btn){
    btn.addEventListener("click", function(){
      state.by = btn.getAttribute("data-by"); state.selected = null;
      Array.prototype.forEach.call(document.querySelectorAll("[data-by]"), function(b){ b.classList.toggle("on", b === btn); });
      refresh(true);
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-table]"), function(btn){
    btn.addEventListener("click", function(){
      state.table = btn.getAttribute("data-table");
      Array.prototype.forEach.call(document.querySelectorAll("[data-table]"), function(b){ b.classList.toggle("on", b === btn); });
      refresh(true);
    });
  });

  get("/api/dash/meta").then(function(meta){
    state.meta = meta;
    fillSelects(meta);
    refresh(false);
  }).catch(function(err){
    el("kpis").innerHTML = '<div class="empty">' + esc(err.message) + "</div>";
  });
})();
</script>
</body>
</html>
"""

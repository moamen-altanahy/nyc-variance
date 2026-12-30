"""The dashboard page: one HTML string, no build step, no CDN.

Built to the reference clip: a segmented ring gauge with a tick ring and no needle, the headline
status sentence beside the brand, a tree of KPI rows instead of tiles, a profile panel on the
right with the period-by-period columns and three callouts, primary tabs under the brand, the
header controls in the clip's order, and the author line in the footer. Arabic and English, right
to left when Arabic. Every figure comes from /api/dash/*, which reads Postgres.
"""

PAGE = r"""<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NYC capital budget dashboard</title>
<meta name="description" content="Capital budget against spend to date, by agency, borough, category and phase, from New York City's own capital projects reporting.">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Ccircle cx='16' cy='16' r='13' fill='%2305100c' stroke='%23e8b978' stroke-width='3'/%3E%3C/svg%3E">
<style>
  :root{
    /* sampled from the reference clip's own frames, not judged by eye */
    --bg:#001419; --bg2:#002325; --panel:#001217; --panel2:#03292b; --card:#0f3635;
    --line:rgba(54,155,131,.26); --ink:#ffffff; --muted:#837d65; --dim:#5f6f66;
    --gold:#eccf75; --gold2:#f7e6ae; --orange:#f47c2d; --teal:#369b83; --teal2:#43c2a8; --red:#e2725b;
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    background:
      radial-gradient(900px 520px at 12% 8%, rgba(0,50,53,.85), transparent 62%),
      radial-gradient(800px 500px at 92% 90%, rgba(0,45,48,.65), transparent 60%),
      radial-gradient(600px 400px at 70% 0%, rgba(54,155,131,.10), transparent 65%),
      var(--bg);
    color:var(--ink);
    font-family:"Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,-apple-system,sans-serif;
    font-variant-numeric:tabular-nums;
    min-height:100vh;
    background-attachment:fixed;
  }
  body:before{
    content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
    background-image:radial-gradient(rgba(54,155,131,.10) 1px, transparent 1px);
    background-size:26px 26px;opacity:.5;
    mask-image:radial-gradient(70% 60% at 50% 40%, #000 30%, transparent 100%);
  }
  .app{position:relative;z-index:1;max-width:1400px;margin:0 auto;padding:20px 22px 30px}
  a{color:inherit;text-decoration:none}

  /* ---------- header ---------- */
  header.top{display:flex;gap:18px;align-items:center;justify-content:space-between;flex-wrap:wrap;margin-bottom:4px}
  @media(min-width:1080px){header.top{flex-wrap:nowrap}}
  .brand{display:flex;gap:16px;align-items:center}
  .mark{line-height:.95;font-weight:800;letter-spacing:.14em;font-size:19px;border-inline-end:1px solid rgba(232,185,120,.25);padding-inline-end:16px}
  .mark span{display:block}
  .mark span:first-child{color:var(--ink)}
  .mark span:last-child{color:var(--gold)}
  .head .crumb{font-size:11.5px;color:var(--muted);margin-bottom:3px;max-width:330px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .head .status{font-size:19px;font-weight:700;letter-spacing:-.2px;white-space:nowrap}
  .head .status b{color:var(--gold)}
  .tools{display:flex;gap:6px;align-items:center;flex-wrap:wrap}
  @media(min-width:1080px){.tools{flex-wrap:nowrap}}
  .pills{display:inline-flex;background:rgba(10,26,21,.85);border:1px solid var(--line);border-radius:999px;padding:3px;gap:2px}
  .pills button{background:transparent;border:0;color:var(--muted);font:inherit;font-size:11.5px;padding:5px 9px;border-radius:999px;cursor:pointer;transition:.18s}
  .pills button.on{background:linear-gradient(180deg,var(--gold2),var(--gold));color:#1b1305;font-weight:700}
  .search{display:flex;align-items:center;gap:7px;background:rgba(0,18,23,.85);border:1px solid var(--line);border-radius:999px;padding:6px 12px;min-width:130px;max-width:150px}
  .search input{background:transparent;border:0;color:var(--ink);font:inherit;font-size:12.5px;width:100%;outline:none}
  .search input::placeholder{color:var(--dim)}
  .btn{background:rgba(0,18,23,.85);border:1px solid var(--line);color:var(--muted);font:inherit;font-size:11.5px;padding:6px 11px;border-radius:999px;cursor:pointer;transition:.18s}
  .btn:hover{border-color:rgba(232,185,120,.45);color:var(--ink)}
  .lang{display:inline-flex;border:1px solid var(--line);border-radius:999px;overflow:hidden;background:rgba(10,26,21,.85)}
  .lang button{background:transparent;border:0;color:var(--muted);font:inherit;font-size:12px;padding:7px 12px;cursor:pointer;transition:.18s}
  .lang button.on{background:rgba(232,185,120,.16);color:var(--gold2);font-weight:600}

  /* ---------- tabs ---------- */
  nav.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:14px 0 12px}
  nav.tabs button{background:transparent;border:1px solid transparent;color:var(--muted);font:inherit;font-size:13px;padding:6px 14px;border-radius:999px;cursor:pointer;transition:.18s}
  nav.tabs button:hover{color:var(--ink)}
  nav.tabs button.on{background:linear-gradient(180deg,var(--gold2),var(--gold));color:#1b1305;font-weight:700}

  /* ---------- layout ---------- */
  .grid{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
  @media(min-width:1080px){
    .grid{grid-template-columns:minmax(340px,1.28fr) minmax(300px,.98fr) minmax(300px,.94fr);align-items:stretch}
  }
  .card{background:linear-gradient(180deg,rgba(3,41,43,.55),var(--panel));border:1px solid var(--line);border-radius:16px;padding:16px;box-shadow:0 24px 50px -34px #000}

  /* ---------- gauge ---------- */
  .gauge-card{display:flex;flex-direction:column;align-items:center;padding-top:10px}
  .gauge{position:relative;width:100%;max-width:400px;aspect-ratio:1/1}
  .gauge svg{width:100%;height:100%;overflow:visible}
  .gauge-center{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;pointer-events:none}
  .gval{font-size:44px;font-weight:800;letter-spacing:-1.6px;line-height:1}
  .gof{font-size:12px;color:var(--muted);margin-top:6px}
  .gfoot{margin-top:4px;text-align:center}
  .gfoot .amount{font-size:20px;font-weight:800;color:var(--ink)}
  .gfoot .cap{font-size:11.5px;color:var(--muted);margin-top:3px}

  /* ---------- the tree ---------- */
  .tree{display:flex;flex-direction:column;gap:9px}
  .node{position:relative;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 10px;text-align:start;
        background:linear-gradient(180deg,rgba(15,54,53,.92),rgba(6,42,42,.92));border:1px solid var(--line);
        border-radius:10px;padding:6px 11px;cursor:pointer;transition:transform .16s,border-color .16s,box-shadow .16s;color:inherit;font:inherit}
  .node:hover{border-color:rgba(232,185,120,.4);transform:translateY(-1px)}
  .node.sel{border-color:rgba(232,185,120,.75);box-shadow:0 0 0 1px rgba(232,185,120,.25),0 12px 26px -18px rgba(232,185,120,.7)}
  .node .nlabel{font-size:11.5px;color:var(--muted);grid-column:1/2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .node .npct{font-size:11px;color:var(--ink);grid-column:2/3;text-align:end}
  .node .nval{font-size:16px;font-weight:700;grid-column:1/2;unicode-bidi:isolate}
  .num,.pnums b,#gAmount,.status b,.npct,.node .nval{unicode-bidi:isolate}
  .node .nbar{grid-column:1/3;height:4px;border-radius:4px;background:rgba(95,124,114,.25);overflow:hidden;margin-top:4px}
  .node .nbar i{display:block;height:100%;width:0;border-radius:4px;background:linear-gradient(90deg,var(--orange),var(--gold));transition:width .9s cubic-bezier(.22,1,.36,1)}
  .node.over .nbar i{background:linear-gradient(90deg,#b8542c,var(--red))}
  .chip{position:absolute;inset-inline-end:-6px;top:-10px;background:linear-gradient(180deg,rgba(24,54,42,.98),rgba(13,33,25,.98));
        border:1px solid rgba(232,185,120,.55);border-radius:10px;padding:6px 9px;font-size:10.5px;color:var(--muted);
        box-shadow:0 10px 24px -14px #000;pointer-events:none;opacity:0;transform:translateY(4px);transition:.18s}
  .node.sel .chip{opacity:1;transform:none}
  .chip b{display:block;color:var(--ink);font-size:13px;margin-top:1px}
  .more{font-size:11.5px;color:var(--dim);text-align:center;padding:2px}

  /* ---------- profile ---------- */
  .profile{display:flex;flex-direction:column;gap:10px}
  @media(min-width:1080px){.profile{align-self:stretch;justify-content:flex-start}}
  .pcrumb{font-size:11px;color:var(--dim)}
  .ptitle{font-size:15px;font-weight:700;margin:0}
  .pbig{display:flex;align-items:baseline;gap:10px}
  .pbig .v{font-size:38px;font-weight:800;letter-spacing:-1.4px}
  .pbig .u{font-size:11.5px;color:var(--muted)}
  .spark{display:flex;align-items:flex-end;gap:2px;height:26px}
  .spark i{flex:1;background:rgba(95,124,114,.35);border-radius:1px;min-height:3px}
  .spark i.on{background:linear-gradient(180deg,var(--gold),var(--orange))}
  .pnums{display:grid;grid-template-columns:1fr 1fr;gap:8px 10px}
  .pnums div{display:flex;flex-direction:column;gap:2px}
  .pnums b{font-size:15px;font-weight:700}
  .pnums span{font-size:10.5px;color:var(--dim)}
  .pnums b.neg{color:var(--red)}
  .pnums b.pos{color:var(--teal2)}
  .pcharthead{display:flex;justify-content:space-between;font-size:10.5px;color:var(--dim);margin-top:2px}
  .pcharthead i{font-style:normal;color:var(--gold)}
  svg.pchart{width:100%;height:150px;display:block}
  .pnote{font-size:11.5px;color:var(--muted);line-height:1.65;margin:0}
  .ptop{margin-top:auto;border-top:1px solid rgba(26,58,46,.9);padding-top:10px;display:flex;flex-direction:column;gap:6px}
  .ptop h3{margin:0 0 2px;font-size:10.5px;letter-spacing:.5px;color:var(--dim);font-weight:600;text-transform:uppercase}
  .ptop div{display:flex;justify-content:space-between;gap:8px;font-size:11.5px;color:var(--muted)}
  .ptop div b{color:var(--ink);font-weight:600;unicode-bidi:isolate}

  footer.foot{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;margin-top:22px;font-size:11px;color:var(--dim)}
  footer.foot .who b{display:block;color:var(--ink);font-size:12.5px;font-weight:700}
  footer.foot a{border-bottom:1px dotted var(--line);color:var(--muted)}
  .fade{animation:fade .45s ease both}
  @keyframes fade{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
  .empty{padding:18px;text-align:center;color:var(--dim);font-size:12px}
  .skel{opacity:.45;transition:.2s}
  @media(max-width:700px){
    .app{padding:12px 10px 20px}
    .head .status{font-size:15px}
    .head .crumb{font-size:10px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:190px}
    .mark{font-size:15px;padding-inline-end:10px}
    .brand{gap:10px}
    .card{padding:12px}
    .gauge{max-width:238px}
    .gval{font-size:32px}
    .gof{font-size:11px;margin-top:3px}
    .gfoot .amount{font-size:17px}
    .gfoot .cap{font-size:10.5px}
    .node{padding:7px 10px}
    .node .nval{font-size:15px}
    .tree{max-height:330px;overflow:auto;-webkit-overflow-scrolling:touch}
    .pbig .v{font-size:30px}
    .pcharthead,.pnote{font-size:10px}
  }
  .treecard{align-self:start;max-height:560px;overflow:auto;overscroll-behavior:contain}
  @media(max-width:1079px){.treecard{max-height:none}}
  .treehead{display:flex;justify-content:space-between;align-items:center;font-size:10.5px;color:var(--dim);margin-bottom:6px;gap:10px}
  .treehead .dotBest,.treehead .dotWorst{display:inline-block;width:7px;height:7px;border-radius:50%;margin-inline-end:3px}
  .dotBest{background:#eccf75}
  .dotWorst{background:#f47c2d}
  .treesvg{display:block;width:100%;overflow:visible;transition:opacity .25s}
  .treesvg.skel{opacity:.35}
  .trow{cursor:pointer;transition:opacity .45s ease,transform .45s ease}
  .tnode{fill:#0b2621;stroke:rgba(120,150,138,.20);stroke-width:1;transition:fill .2s,stroke .2s}
  .trow:hover .tnode{fill:#103430;stroke:rgba(232,185,120,.45)}
  .tnode.sel{fill:#123a33;stroke:rgba(244,124,45,.9)}
  .tnode.over{stroke:rgba(244,124,45,.45)}
  .tlab{fill:#eaf3ee;font-size:12.5px;pointer-events:none}
  .tpct{fill:#eccf75;font-size:13px;font-weight:700;pointer-events:none}
  .tsub,.tval{fill:#8ba79d;font-size:10.5px;pointer-events:none}
  .tconn{stroke:rgba(139,167,157,.5);stroke-width:1;fill:none}
  .tcaret{fill:#8ba79d;pointer-events:none}
</style>
</head>
<body>
<div class="app">
  <header class="top">
    <div class="brand">
      <div class="mark"><span id="mark1">NYC</span><span id="mark2">CAPITAL</span></div>
      <div class="head">
        <div class="crumb" id="crumb">Capital budget · projects</div>
        <div class="status" id="statusLine">Loading…</div>
      </div>
    </div>
    <div class="tools">
      <div class="pills" id="fyPills"></div>
      <div class="pills" id="qPills"></div>
      <label class="search"><input id="q" type="search" autocomplete="off" placeholder="Search the tree"><span aria-hidden="true">⌕</span></label>
      <button class="btn" id="replay" type="button">Replay</button>
      <button class="btn" id="reset" type="button">Reset</button>
      <a class="btn" id="export" href="/api/dash/powerbi/fact_capital_budget.csv">Export</a>
      <div class="lang" role="group" aria-label="Language">
        <button id="lang-ar" type="button">عربي</button>
        <button id="lang-en" class="on" type="button">English</button>
      </div>
    </div>
  </header>

  <nav class="tabs" id="tabs" role="tablist">
    <button type="button" data-tab="agency" class="on">Agency</button>
    <button type="button" data-tab="borough">Borough</button>
    <button type="button" data-tab="category">Category</button>
    <button type="button" data-tab="phase">Phase</button>
  </nav>

  <main class="grid">
    <section class="card gauge-card">
      <div class="gauge">
        <svg viewBox="0 0 320 320" role="img" aria-labelledby="gtitle">
          <title id="gtitle">Spend against budget target</title>
          <defs>
            <linearGradient id="seg" x1="0" y1="1" x2="1" y2="0">
              <stop offset="0%" stop-color="#e07a3c"/><stop offset="60%" stop-color="#e8b978"/><stop offset="100%" stop-color="#f5dcb0"/>
            </linearGradient>
            <radialGradient id="core" cx="50%" cy="45%" r="55%">
              <stop offset="0%" stop-color="#123528"/><stop offset="100%" stop-color="#061711"/>
            </radialGradient>
            <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
            </filter>
          </defs>
          <g id="ticks"></g>
          <g id="segments"></g>
          <circle cx="160" cy="160" r="86" fill="url(#core)" stroke="rgba(232,185,120,.18)"/>
        </svg>
        <div class="gauge-center">
          <div class="gval"><span id="gv">0</span>%</div>
          <div class="gof" id="gof">of target</div>
        </div>
      </div>
      <div class="gfoot">
        <div class="amount" id="gAmount">—</div>
        <div class="cap" id="gCap">—</div>
      </div>
    </section>

    <section class="card treecard">
      <div class="treehead" id="treeHead"></div>
      <svg class="treesvg" id="treeSvg" role="tree" aria-label="Budget tree" preserveAspectRatio="xMidYMin meet"></svg>
    </section>

    <aside class="card profile">
      <div class="pcrumb" id="pCrumb">—</div>
      <h2 class="ptitle" id="pTitle">Spent to date</h2>
      <div class="pbig"><span class="v" id="pPct">0%</span><span class="u" id="pOf">of target</span></div>
      <div class="spark" id="pSpark"></div>
      <div class="pnums">
        <div><b id="pActual">—</b><span id="lActual">Actual</span></div>
        <div><b id="pTarget">—</b><span id="lTarget">Target</span></div>
        <div><b id="pGap">—</b><span id="lGap">Gap</span></div>
        <div><b id="pGrowth">—</b><span id="lGrowth">Growth</span></div>
      </div>
      <div class="pcharthead"><span id="lPeriods">Period by period</span><span><i id="lGold">gold line is the target</i></span></div>
      <svg class="pchart" id="pChart" viewBox="0 0 300 132" preserveAspectRatio="none" role="img" aria-label="Spend share per reporting period"></svg>
      <div class="ptop" id="pTop"></div>
      <p class="pnote" id="pNote">—</p>
    </aside>
  </main>

  <footer class="foot">
    <div class="who"><b>Moamen Altanahy</b><span id="lRole">Capital budget analysis · NYC Open Data</span></div>
    <div>
      <a href="https://data.cityofnewyork.us/City-Government/Capital-Projects-Dashboard-Citywide-Budget-and-Sc/gyhf-rsr3" target="_blank" rel="noopener" id="lSource">Source</a>
      · <a href="/powerbi" id="lPbi">Power BI data</a>
      · <a href="/status" id="lStatus">System status</a>
      · <a href="/" id="lHome">Report</a>
    </div>
  </footer>
</div>

<script>
(function(){
  "use strict";
  var LANG = "en";
  var S = { fy:null, q:null, tab:"agency", key:null, meta:null, rows:[], summary:null, trend:[], filter:"" };

  var T = {
    ar:{
      mark1:"نيويورك", mark2:"رأسمالية",
      crumb:"الموازنة الرأسمالية · المشروعات",
      loading:"جارٍ التحميل…",
      behind:"متأخر عن الهدف بـ", ahead:"متجاوز الهدف بـ", onTarget:"مطابق للهدف",
      ofTarget:"من الهدف", spent:"المصروف حتى تاريخ التقرير",
      whole:"المجموع الكلي", search:"ابحث في الشجرة", reset:"إعادة", export:"تصدير",
      tabAgency:"الجهة", tabBorough:"الحي", tabCategory:"الفئة", tabPhase:"المرحلة",
      actual:"المصروف", target:"الموازنة", gap:"الفرق", growth:"التغير عن التقرير السابق",
      periods:"الفترة بالفترة", gold:"الخط الذهبي هو الهدف",
      note:"{name}: {pct}% من الموازنة. أفضل تقرير هو {best} بنسبة {bestpct}%.",
      noData:"لا توجد بيانات لهذا الاختيار.",
      role:"تحليل الموازنة الرأسمالية · بيانات نيويورك المفتوحة",
      source:"المصدر", pbi:"بيانات Power BI", status:"حالة النظام", home:"التقرير",
      projects:"مشروعًا", all:"الكل", other:"أخرى",
      replay:"إعادة العرض", levels:"المستويات", best:"الأفضل", worst:"الأضعف",
      bestIs:"أفضل بند هو", worstIs:"وأضعف بند هو", changeOn:"التغير عن التقرير السابق",
      largest:"أكبر البنود", left:"متبقٍ", over:"زيادة"
    },
    en:{
      mark1:"NYC", mark2:"CAPITAL",
      crumb:"Capital budget · projects",
      loading:"Loading…",
      behind:"Behind target by", ahead:"Ahead of target by", onTarget:"On target",
      ofTarget:"of target", spent:"Spent to date",
      whole:"Whole company", search:"Search the tree", reset:"Reset", export:"Export",
      tabAgency:"Agency", tabBorough:"Borough", tabCategory:"Category", tabPhase:"Phase",
      actual:"Actual", target:"Target", gap:"Gap", growth:"Change on last report",
      periods:"Period by period", gold:"gold line is the target",
      note:"{name}: {pct}% of the budget. Best report is {best} at {bestpct}%.",
      noData:"No data for this selection.",
      role:"Capital budget analysis · NYC Open Data",
      source:"Source", pbi:"Power BI data", status:"System status", home:"Report",
      projects:"projects", all:"All", other:"Other",
      replay:"Replay", levels:"Levels", best:"best", worst:"worst",
      bestIs:"Best line is", worstIs:"weakest is", changeOn:"Change on last report",
      largest:"Largest lines", left:"left", over:"over"
    }
  };
  function t(k){ return (T[LANG] && T[LANG][k]) || k; }
  function el(id){ return document.getElementById(id); }
  function money(v){
    if(v===null||v===undefined) return "—";
    var a=Math.abs(v), s=v<0?"-":"";
    if(a>=1e9) return s+"$"+(a/1e9).toFixed(a>=1e10?1:2)+"B";
    if(a>=1e6) return s+"$"+(a/1e6).toFixed(a>=1e7?0:1)+"M";
    if(a>=1e3) return s+"$"+(a/1e3).toFixed(0)+"K";
    return s+"$"+a.toFixed(0);
  }
  function pct(v){ return (v===null||v===undefined)?"—":(Math.round(v*10)/10)+"%"; }
  function esc(s){ return String(s===null||s===undefined?"":s).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c];}); }
  function get(u){ return fetch(u,{headers:{accept:"application/json"}}).then(function(r){ if(!r.ok) throw new Error("HTTP "+r.status); return r.json(); }); }

  // ---------- gauge: a segmented ring with a tick ring, no needle
  var SEGMENTS = 40, RING_R = 124, TICK_R = 152, SEG_R = 112;
  var gaugeBuilt = false;
  function buildGauge(){
    if(gaugeBuilt) return;
    var ticks="", segs="";
    for(var i=0;i<72;i++){
      var deg=i*5, rad=(deg-90)*Math.PI/180;
      var x1=160+TICK_R*Math.cos(rad), y1=160+TICK_R*Math.sin(rad);
      var x2=160+(TICK_R-7)*Math.cos(rad), y2=160+(TICK_R-7)*Math.sin(rad);
      ticks+='<line x1="'+x1.toFixed(1)+'" y1="'+y1.toFixed(1)+'" x2="'+x2.toFixed(1)+'" y2="'+y2.toFixed(1)+'" stroke="rgba(139,167,157,.28)" stroke-width="1"/>';
    }
    for(var s=0;s<SEGMENTS;s++){
      var a0=-90+ s*(360/SEGMENTS) + 1.5, a1=-90 + (s+1)*(360/SEGMENTS) - 1.5;
      var p0=[160+SEG_R*Math.cos(a0*Math.PI/180),160+SEG_R*Math.sin(a0*Math.PI/180)];
      var p1=[160+SEG_R*Math.cos(a1*Math.PI/180),160+SEG_R*Math.sin(a1*Math.PI/180)];
      segs+='<path class="seg" data-i="'+s+'" d="M'+p0[0].toFixed(2)+' '+p0[1].toFixed(2)+' A'+SEG_R+' '+SEG_R+' 0 0 1 '+p1[0].toFixed(2)+' '+p1[1].toFixed(2)+'" stroke="rgba(120,150,138,.16)" stroke-width="20" fill="none" stroke-linecap="butt"/>';
    }
    el("ticks").innerHTML = ticks;
    el("segments").innerHTML = segs;
    gaugeBuilt = true;
  }
  var gaugeRaf = null;
  function setSegments(value){
    var on = Math.round(SEGMENTS * Math.max(0, Math.min(value, 100)) / 100);
    var segs = el("segments").querySelectorAll(".seg");
    for(var i=0;i<segs.length;i++){
      segs[i].setAttribute("stroke", i < on ? "url(#seg)" : "rgba(120,150,138,.16)");
    }
  }
  function drawGauge(value){
    buildGauge();
    var v = Math.max(0, Math.min(value, 100));
    // the clip sweeps the ring to its value; a per-segment transition reads as a step
    if(gaugeRaf) cancelAnimationFrame(gaugeRaf);
    var t0 = performance.now(), from = parseFloat(el("gv").dataset.v || "0") || 0;
    function step(now){
      var p = Math.min((now - t0) / 900, 1), e = 1 - Math.pow(1 - p, 3);
      setSegments(from + (v - from) * e);
      if(p < 1) gaugeRaf = requestAnimationFrame(step);
    }
    gaugeRaf = requestAnimationFrame(step);
    countTo(el("gv"), v, 1);
  }
  var timers = {};
  function countTo(node, target, dec){
    if(!node) return;
    var k = node.id;
    if(timers[k]) cancelAnimationFrame(timers[k]);
    var start = parseFloat(node.dataset.v||"0")||0, t0=performance.now();
    function step(now){
      var p=Math.min((now-t0)/700,1), e=1-Math.pow(1-p,3), val=start+(target-start)*e;
      node.textContent=val.toFixed(dec);
      if(p<1) timers[k]=requestAnimationFrame(step); else node.dataset.v=String(target);
    }
    timers[k]=requestAnimationFrame(step);
  }

  // ---------- tree: SVG rows with connector lines, expandable four levels deep
  var DIM_ORDER = ["agency","borough","category","phase"];
  var ROWH = 46, INDENT = 18, PADX = 6;

  function dims(){
    var out = [S.tab];
    DIM_ORDER.forEach(function(d){ if(d !== S.tab) out.push(d); });
    return out;
  }
  function nodeId(filters){
    var k = Object.keys(filters).sort().map(function(x){ return x+":"+filters[x]; });
    return k.length ? k.join("/") : "root";
  }
  function makeRoot(){
    var k = S.summary ? S.summary.kpis : {budget:0,spend:0,spend_pct:0,projects:0};
    return {id:"root", depth:0, dim:null, key:null, filters:{}, label:t("whole"),
      actual:k.spend, target:k.budget, pct:k.spend_pct, gap:k.spend-k.budget,
      growth:null, projects:k.projects, children:null, expanded:true, best:null, worst:null};
  }
  function nodeFromRow(r, depth, dim, filters){
    var f = {};
    Object.keys(filters).forEach(function(x){ f[x] = filters[x]; });
    f[dim] = r.key;
    return {id:nodeId(f), depth:depth, dim:dim, key:r.key, filters:f,
      label:(LANG==="ar" ? r.label_ar : r.label_en),
      actual:r.spend, target:r.budget, pct:r.spend_pct, gap:r.spend - r.budget,
      growth:(r.growth_pp === undefined ? null : r.growth_pp), share:r.share_pct,
      projects:r.projects, children:null, expanded:false, best:null, worst:null};
  }
  function computeBestWorst(n){
    var kids = (n.children||[]).filter(function(c){ return c.target > 0; });
    if(!kids.length){ n.best = null; n.worst = null; return; }
    var byPct = kids.slice().sort(function(a,b){ return b.pct - a.pct; });
    n.best = byPct[0]; n.worst = byPct[byPct.length-1];
  }
  function animatePct(node, target){
    if(!node) return;
    var start = parseFloat(node.dataset.v||"0")||0, t0 = performance.now();
    function step(now){
      var p = Math.min((now-t0)/700, 1), e = 1-Math.pow(1-p,3), v = start + (target-start)*e;
      node.textContent = (Math.round(v*10)/10) + "%";
      if(p < 1) requestAnimationFrame(step); else node.dataset.v = String(target);
    }
    requestAnimationFrame(step);
  }
  function pathLabel(n){
    var names = [];
    var cur = n;
    while(cur && cur.depth > 0){ names.unshift(cur.label); cur = cur.parent; }
    return names.length ? names.join(" · ") : t("whole");
  }
  function filterQs(n){
    var p = [];
    Object.keys(n.filters).forEach(function(k){ p.push(k+"="+encodeURIComponent(n.filters[k])); });
    return p.length ? "&"+p.join("&") : "";
  }
  function baseQuery(){
    var p = [];
    if(S.fy) p.push("fy="+S.fy);
    if(S.q) p.push("q="+S.q);
    return p.length ? "?"+p.join("&") : "";
  }
  function loadChildren(n, limit){
    var dim = dims()[n.depth];
    if(!dim) return Promise.resolve([]);
    return get("/api/dash/children"+baseQuery()+"&by="+dim+"&limit="+(limit||8)+filterQs(n)).then(function(res){
      var kids = res.rows.map(function(r){ return nodeFromRow(r, n.depth+1, dim, n.filters); });
      kids.forEach(function(k){ k.parent = n; });
      n.children = kids;
      computeBestWorst(n);
      return kids;
    });
  }

  function visibleRows(){
    var expandAll = !!S.filter;
    var rows = [];
    function walk(n){
      rows.push(n);
      if((n.expanded || expandAll) && n.children) n.children.forEach(walk);
    }
    walk(S.tree.root);
    if(!S.filter) return rows;
    var keep = {}, needle = S.filter.toLowerCase();
    function mark(n){
      var hit = n.label.toLowerCase().indexOf(needle) >= 0;
      var childHit = false;
      (n.children||[]).forEach(function(c){ if(mark(c)) childHit = true; });
      if(hit || childHit) keep[n.id] = true;
      return hit || childHit;
    }
    mark(S.tree.root);
    return rows.filter(function(n){ return keep[n.id]; });
  }

  function renderTreeSvg(animate){
    var svg = el("treeSvg"), host = svg.parentNode;
    var W = Math.max(260, Math.floor(host.clientWidth) - 4);
    var rows = visibleRows();
    var H = rows.length * (ROWH + 6) + 6;
    svg.setAttribute("viewBox", "0 0 "+W+" "+H);
    svg.setAttribute("width", W);
    svg.setAttribute("height", H);
    svg.style.height = H + "px";
    var rtl = (LANG === "ar");
    var conns = [], body = [], y = 4, pos = {};

    rows.forEach(function(n, i){
      var d = Math.min(n.depth, 4);
      var w = W - PADX*2 - d*INDENT;
      var x = rtl ? (W - PADX - w - d*INDENT) : (PADX + d*INDENT);
      var sel = (S.sel && S.sel.id === n.id) ? " sel" : "";
      var over = (n.pct > 100) ? " over" : "";
      var hasKids = n.depth < 3 && n.key !== "__other__";
      var lx = rtl ? (x + w - 12) : (x + 12);
      var px = rtl ? (x + 12) : (x + w - 12);
      var anchor = rtl ? "end" : "start";
      var anchor2 = rtl ? "start" : "end";
      var grow = (n.growth === null || n.growth === undefined) ? "—" :
        ((n.growth >= 0 ? "+" : "") + (Math.round(n.growth*10)/10) + "pp");
      var gapTxt = money(Math.abs(n.gap)) + (n.gap > 0 ? " " + t("over") : " " + t("left"));
      var maxChars = Math.max(8, Math.floor((w - 108) / 6.2));
      var shown = n.label.length > maxChars ? n.label.slice(0, maxChars - 1) + "…" : n.label;
      var badge = "";
      if(S.sel && S.sel.best && S.sel.best.id === n.id) badge = '<circle cx="'+(rtl?x+8:x+w-8)+'" cy="'+(y+9)+'" r="3.4" fill="#eccf75"/>';
      if(S.sel && S.sel.worst && S.sel.worst.id === n.id) badge = '<circle cx="'+(rtl?x+8:x+w-8)+'" cy="'+(y+9)+'" r="3.4" fill="#f47c2d"/>';
      var caret = hasKids
        ? '<path class="tcaret" d="'+(n.expanded
            ? "M"+(rtl?x+w-14:x+6)+" "+(y+ROWH/2-2)+" l6 6 l-6 6 z"
            : "M"+(rtl?x+w-16:x+6)+" "+(y+ROWH/2-4)+" l6 6 l-6 -6 z")+'" transform="'+(rtl?'scale(-1,1)':'')+'"/>'
        : "";
      var barW = Math.max(0, w - 24);
      var barFill = Math.min(Math.max(n.pct,0),100)/100 * barW;
      body.push('<g class="trow" data-id="'+esc(n.id)+'" style="opacity:0;transform:translateX('+(rtl?'10':'-10')+'px)">'+
        '<rect class="tnode'+sel+over+'" x="'+x.toFixed(1)+'" y="'+y+'" width="'+w.toFixed(1)+'" height="'+ROWH+'" rx="10"/>'+
        '<text class="tlab" x="'+lx+'" y="'+(y+17)+'" text-anchor="'+anchor+'">'+esc(shown)+'</text>'+
        '<text class="tpct" x="'+px+'" y="'+(y+17)+'" text-anchor="'+anchor2+'">'+pct(n.pct)+'</text>'+
        '<text class="tsub" x="'+lx+'" y="'+(y+32)+'" text-anchor="'+anchor+'">'+money(n.actual)+' / '+money(n.target)+'</text>'+
        '<text class="tval" x="'+px+'" y="'+(y+32)+'" text-anchor="'+anchor2+'">'+esc(gapTxt)+' · '+grow+'</text>'+
        '<rect x="'+(x+12)+'" y="'+(y+38)+'" width="'+barW.toFixed(1)+'" height="3" rx="1.5" fill="rgba(120,150,138,.22)"/>'+
        '<rect x="'+(x+12)+'" y="'+(y+38)+'" width="'+barFill.toFixed(1)+'" height="3" rx="1.5" fill="url(#tbar)"/>'+
        badge + caret + '</g>');
      pos[n.id] = {x:x, w:w, y:y, d:d};
      y += ROWH + 6;
    });

    // connector lines: one vertical spine per parent, a stub into each child
    rows.forEach(function(n){
      if(!(n.expanded || S.filter) || !n.children) return;
      var shown = n.children.filter(function(c){ return pos[c.id]; });
      if(!shown.length) return;
      var p = pos[n.id], first = pos[shown[0].id], last = pos[shown[shown.length-1].id];
      var cx = rtl ? (W - PADX - p.d*INDENT - INDENT/2) : (PADX + p.d*INDENT + INDENT/2);
      conns.push('<path class="tconn" d="M'+cx+' '+(p.y + ROWH)+' V'+(last.y + ROWH/2)+'"/>');
      shown.forEach(function(c){
        var cp = pos[c.id];
        var edge = rtl ? (cp.x + cp.w) : cp.x;
        conns.push('<path class="tconn" d="M'+cx+' '+(cp.y + ROWH/2)+' H'+edge+'"/>');
      });
    });

    svg.innerHTML = '<defs><linearGradient id="tbar" x1="0" y1="0" x2="1" y2="0">'+
      '<stop offset="0%" stop-color="#f47c2d"/><stop offset="100%" stop-color="#eccf75"/></linearGradient></defs>'+
      conns.join("") + body.join("");

    Array.prototype.forEach.call(svg.querySelectorAll(".trow"), function(g, i){
      g.addEventListener("click", function(){ pick(g.getAttribute("data-id")); });
      var delay = animate ? Math.min(i*34, 420) : 0;
      setTimeout(function(){
        g.style.transitionDelay = "0ms";
        g.style.opacity = "1";
        g.style.transform = "translateX(0)";
      }, animate ? delay + 20 : 0);
    });

    var head = el("treeHead");
    if(head){
      var depthNow = Math.max.apply(null, rows.map(function(n){ return n.depth; }));
      head.innerHTML = '<span>'+esc(t("levels"))+' '+(depthNow+1)+'</span><span><i class="dotBest"></i>'+esc(t("best"))+' <i class="dotWorst"></i>'+esc(t("worst"))+'</span>';
    }
  }

  function pick(id){
    var n = S.tree.index[id];
    if(!n) return;
    S.sel = n;
    if(n.depth < 3 && n.key !== "__other__"){
      if(n.children){ n.expanded = !n.expanded; renderTreeSvg(true); afterPick(); }
      else {
        n.expanded = true;
        loadChildren(n).then(function(){
          n.children.forEach(function(k){ S.tree.index[k.id] = k; });
          renderTreeSvg(true); afterPick();
        });
      }
    } else {
      renderTreeSvg(false); afterPick();
    }
  }
  function afterPick(){
    renderStatus();
    loadTrend().then(renderProfile).catch(function(){ renderProfile(); });
  }

  // ---------- profile
  function renderProfile(){
    var n = S.sel || S.tree.root;
    var label = S.summary ? S.summary.period_label : "";
    el("pCrumb").textContent = pathLabel(n) + " · " + label;
    el("pTitle").textContent = t("spent");
    animatePct(el("pPct"), n.pct);
    el("pOf").textContent = t("ofTarget");
    el("pActual").textContent = money(n.actual);
    el("pTarget").textContent = money(n.target);
    el("pGap").textContent = money(n.gap);
    el("pGap").className = n.gap > 0 ? "neg" : "pos";
    var growth = n.growth;
    if(growth === null || growth === undefined){
      var tr = S.trend || [];
      growth = tr.length > 1 ? (tr[tr.length-1].spend_pct - tr[tr.length-2].spend_pct) : null;
    }
    el("pGrowth").textContent = (growth === null || growth === undefined) ? "—" :
      ((growth >= 0 ? "+" : "") + (Math.round(growth*10)/10) + "pp");
    el("pGrowth").className = (growth === null || growth === undefined) ? "" : (growth >= 0 ? "pos" : "neg");

    var trend = S.trend || [];
    var maxPct = Math.max.apply(null, trend.map(function(r){ return r.spend_pct; }).concat([1]));
    el("pSpark").innerHTML = trend.map(function(r, i){
      var h = Math.max(3, Math.round(26 * (r.spend_pct / maxPct)));
      var on = i === trend.length-1 ? " on" : "";
      return '<i class="'+on+'" style="height:'+h+'px"></i>';
    }).join("");

    drawChart(trend);
    var top = (n.children || []).slice(0, 4);
    el("pTop").innerHTML = '<h3>' + esc(t("largest")) + '</h3>' +
      top.map(function(r){
        return '<div><span>' + esc(r.label) + '</span><b>' + money(r.actual) + ' · ' + pct(r.pct) + '</b></div>';
      }).join("");
    el("pNote").textContent = sentence(n);
  }

  function sentence(n){
    var left = n.target - n.actual;
    var head = n.label + ": " + pct(n.pct) + " " + t("ofTarget") + ", " +
      (left > 0 ? t("behind") + " " + money(left) : t("ahead") + " " + money(Math.abs(left)));
    var bw = "";
    if(n.best && n.worst && n.best.id !== n.worst.id){
      bw = ". " + t("bestIs") + " " + n.best.label + " (" + pct(n.best.pct) + "), " +
        t("worstIs") + " " + n.worst.label + " (" + pct(n.worst.pct) + ")";
    }
    var g = n.growth;
    if(g === null || g === undefined){
      var tr = S.trend || [];
      g = tr.length > 1 ? (tr[tr.length-1].spend_pct - tr[tr.length-2].spend_pct) : null;
    }
    var gt = (g === null || g === undefined) ? "" : ". " + t("changeOn") + " " +
      ((g >= 0 ? "+" : "") + (Math.round(g*10)/10) + "pp");
    return head + bw + gt + ".";
  }

  function drawChart(trend){
    var W=300, H=132, pad=8, base=H-16, top=10;
    var n = Math.max(trend.length,1);
    var bw = Math.min(20, (W - pad*2) / n * 0.66);
    var step = (W - pad*2) / n;
    var parts = [];
    var yTarget = top + (base-top) * (1 - 100/100);
    parts.push('<line x1="'+pad+'" y1="'+yTarget.toFixed(1)+'" x2="'+(W-pad)+'" y2="'+yTarget.toFixed(1)+'" stroke="rgba(232,185,120,.55)" stroke-width="1" stroke-dasharray="4 4"/>');
    var bars = [];
    trend.forEach(function(r,i){
      var h = Math.max(2, (base-top) * Math.min(r.spend_pct,100)/100);
      var x = pad + step*i + (step-bw)/2;
      var lit = i === trend.length-1;
      bars.push({x:x, h:h, fill: lit ? "url(#seg)" : "rgba(54,155,131,.65)"});
      var lab = r.period.slice(4) + "/" + r.period.slice(2,4);
      parts.push('<text x="'+(x+bw/2).toFixed(1)+'" y="'+(H-3)+'" text-anchor="middle" font-size="7" fill="#5f6f66">'+lab+'</text>');
    });
    el("pChart").innerHTML = parts.join("") + '<g id="pBars"></g>';
    var g = el("pBars"), t0 = performance.now();
    function grow(now){
      var p = Math.min((now - t0) / 800, 1), e = 1 - Math.pow(1 - p, 3);
      g.innerHTML = bars.map(function(b){
        var h = Math.max(0.5, b.h * e);
        return '<rect x="'+b.x.toFixed(1)+'" y="'+(base-h).toFixed(1)+'" width="'+bw.toFixed(1)+'" height="'+h.toFixed(1)+'" rx="2" fill="'+b.fill+'"/>';
      }).join("");
      if(p < 1) requestAnimationFrame(grow);
    }
    requestAnimationFrame(grow);
  }

  function renderStatus(){
    var n = S.sel || (S.tree ? S.tree.root : null);
    if(!n) return;
    var gap = n.target - n.actual;
    var line;
    if(Math.abs(gap) < 1) line = t("onTarget");
    else line = (gap > 0 ? t("behind") : t("ahead")) + ' <b>' + money(Math.abs(gap)) + '</b>';
    el("statusLine").innerHTML = line;
    el("crumb").textContent = t("crumb") + " · " + pathLabel(n) + " · " + (S.summary ? S.summary.period_label : "");
    el("gAmount").textContent = money(n.actual);
    el("gCap").textContent = t("spent") + " · " + (S.summary ? S.summary.period_label : "");
  }

  function loadTrend(){
    var n = S.sel || S.tree.root;
    return get("/api/dash/trend"+baseQuery()+filterQs(n)).then(function(res){ S.trend = res.rows; });
  }

  function refresh(animate){
    var qs = baseQuery();
    el("treeSvg").classList.add("skel");
    Promise.all([
      get("/api/dash/summary"+qs),
      get("/api/dash/children"+qs+(qs?"&":"?")+"by="+S.tab+"&limit=8"),
      get("/api/dash/trend"+qs)
    ]).then(function(res){
      S.summary = res[0];
      S.trend = res[2].rows;
      S.tree = {root: makeRoot(), index:{}};
      var kids = res[1].rows.map(function(r){ return nodeFromRow(r, 1, S.tab, {}); });
      kids.forEach(function(k){ k.parent = S.tree.root; S.tree.index[k.id] = k; });
      S.tree.root.children = kids;
      computeBestWorst(S.tree.root);
      S.tree.index["root"] = S.tree.root;
      if(S.trend.length > 1){
        S.tree.root.growth = Math.round((S.trend[S.trend.length-1].spend_pct - S.trend[S.trend.length-2].spend_pct)*10)/10;
      }
      S.sel = S.tree.root;
      renderStatus();
      drawGauge(S.summary.kpis.spend_pct);
      renderTreeSvg(animate !== false);
      renderProfile();
      el("treeSvg").classList.remove("skel");
    }).catch(function(err){
      el("treeSvg").classList.remove("skel");
      el("statusLine").textContent = err.message;
    });
  }

  function replay(){
    if(el("gv")){ el("gv").dataset.v = "0"; }
    el("pPct").dataset.v = "0";
    el("gv").textContent = "0";
    el("pPct").textContent = "0%";
    drawGauge(S.summary ? S.summary.kpis.spend_pct : 0);
    renderTreeSvg(true);
    renderProfile();
  }

  function buildPills(meta){
    var years = meta.years.filter(function(y){ return y >= 2025; });
    el("fyPills").innerHTML = years.map(function(y){
      return '<button type="button" data-fy="'+y+'" class="'+(y===S.fy?"on":"")+'">'+y+'</button>';
    }).join("");
    Array.prototype.forEach.call(el("fyPills").querySelectorAll("button"), function(b){
      b.addEventListener("click", function(){
        S.fy = parseInt(b.getAttribute("data-fy"),10); S.sel = null;
        buildPills(S.meta); refresh(true);
      });
    });
    var qs = ["", "1","2","3","4"];
    el("qPills").innerHTML = qs.map(function(x){
      var label = x === "" ? t("all") : "Q"+x;
      var on = (S.q === null && x === "") || String(S.q) === x;
      return '<button type="button" data-q="'+x+'" class="'+(on?"on":"")+'">'+label+'</button>';
    }).join("");
    Array.prototype.forEach.call(el("qPills").querySelectorAll("button"), function(b){
      b.addEventListener("click", function(){
        var v = b.getAttribute("data-q");
        S.q = v === "" ? null : parseInt(v,10); S.sel = null;
        buildPills(S.meta); refresh(true);
      });
    });
  }

  function applyLang(){
    document.documentElement.lang = LANG;
    document.documentElement.dir = LANG === "ar" ? "rtl" : "ltr";
    el("mark1").textContent = t("mark1");
    el("mark2").textContent = t("mark2");
    el("gof").textContent = t("ofTarget");
    el("pOf").textContent = t("ofTarget");
    el("lActual").textContent = t("actual");
    el("lTarget").textContent = t("target");
    el("lGap").textContent = t("gap");
    el("lGrowth").textContent = t("growth");
    el("lPeriods").textContent = t("periods");
    el("lGold").textContent = t("gold");
    el("lRole").textContent = t("role");
    el("lSource").textContent = t("source");
    el("lPbi").textContent = t("pbi");
    el("lStatus").textContent = t("status");
    el("lHome").textContent = t("home");
    el("q").placeholder = t("search");
    el("reset").textContent = t("reset");
    el("replay").textContent = t("replay");
    el("export").textContent = t("export");
    var labels = {agency:"tabAgency", borough:"tabBorough", category:"tabCategory", phase:"tabPhase"};
    Array.prototype.forEach.call(document.querySelectorAll("#tabs button"), function(b){
      b.textContent = t(labels[b.getAttribute("data-tab")]);
    });
    el("lang-ar").classList.toggle("on", LANG==="ar");
    el("lang-en").classList.toggle("on", LANG==="en");
    if(S.meta) buildPills(S.meta);
    if(S.tree){ renderStatus(); renderTreeSvg(false); renderProfile(); }
  }

  el("lang-ar").addEventListener("click", function(){ if(LANG!=="ar"){ LANG="ar"; applyLang(); } });
  el("lang-en").addEventListener("click", function(){ if(LANG!=="en"){ LANG="en"; applyLang(); } });
  el("replay").addEventListener("click", replay);
  Array.prototype.forEach.call(document.querySelectorAll("#tabs button"), function(b){
    b.addEventListener("click", function(){
      S.tab = b.getAttribute("data-tab"); S.sel = null;
      Array.prototype.forEach.call(document.querySelectorAll("#tabs button"), function(x){ x.classList.toggle("on", x===b); });
      refresh(true);
    });
  });
  el("q").addEventListener("input", function(){
    S.filter = this.value.trim();
    if(!S.tree) return;
    if(S.filter && S.tree.root.children && S.tree.root.children.length < 20){
      var old = {};
      S.tree.root.children.forEach(function(k){ old[k.id] = k; });
      loadChildren(S.tree.root, 60).then(function(kids){
        kids.forEach(function(k){
          var before = old[k.id];
          if(before){ k.children = before.children; k.expanded = before.expanded; }
          S.tree.index[k.id] = k;
        });
        renderTreeSvg(false);
      });
      return;
    }
    renderTreeSvg(false);
  });
  el("reset").addEventListener("click", function(){
    S.sel = null; S.filter = ""; el("q").value = "";
    var latest = S.meta.periods[S.meta.periods.length-1];
    S.fy = latest.fiscal_year; S.q = latest.fiscal_quarter;
    buildPills(S.meta); refresh(true);
  });

  get("/api/dash/meta").then(function(meta){
    S.meta = meta;
    var latest = meta.periods[meta.periods.length-1];
    S.fy = latest.fiscal_year; S.q = latest.fiscal_quarter;
    applyLang();
    buildPills(meta);
    refresh(true);
  }).catch(function(err){
    el("statusLine").textContent = err.message;
  });
})();
</script>
</body>
</html>
"""

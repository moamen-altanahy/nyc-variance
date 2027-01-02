PAGE = """<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%230f766e'/%3E%3Ctext x='16' y='22' font-size='17' font-family='Arial' font-weight='700' text-anchor='middle' fill='white'%3EM%3C/text%3E%3C/svg%3E">
<title>تحليل الانحراف — الموازنة مقابل الفعلي</title>
<style>
  :root { --ink:#141c2b; --muted:#5b6b82; --line:#dde4ee; --bg:#f5f7fb; --card:#fff; --brand:#1f4b99; --brand2:#2f6fd0; --over:#b23a2a; --under:#1a7f4b; --mid:#8a6d1f; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:"Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,sans-serif; background:var(--bg); color:var(--ink); }
  header { background:linear-gradient(135deg,var(--brand),var(--brand2)); color:#fff; padding:18px 16px 14px; }
  header h1 { margin:0; font-size:20px; }
  header p { margin:6px 0 0; font-size:12.5px; opacity:.92; line-height:1.6; }
  main { padding:14px; max-width:1100px; margin:0 auto; }
  .bar { display:flex; gap:8px; align-items:center; flex-wrap:wrap; margin-bottom:12px; }
  select, input, button { font-family:inherit; font-size:14px; }
  select, input[type=text], input[type=search] { padding:9px 10px; border:1px solid var(--line); border-radius:10px; background:#fff; color:var(--ink); }
  button { padding:9px 14px; border-radius:10px; border:1px solid var(--brand); background:var(--brand); color:#fff; cursor:pointer; }
  button.ghost { background:#fff; color:var(--brand); }
  .grid { display:grid; grid-template-columns:repeat(2,1fr); gap:10px; margin-bottom:12px; }
  @media (min-width:760px) { .grid { grid-template-columns:repeat(4,1fr); } }
  .card { background:var(--card); border:1px solid var(--line); border-radius:14px; padding:12px; }
  .card .k { font-size:11.5px; color:var(--muted); }
  .card .v { font-size:19px; font-weight:700; margin-top:6px; }
  .card .s { font-size:11.5px; color:var(--muted); margin-top:4px; }
  table { width:100%; border-collapse:collapse; background:#fff; border:1px solid var(--line); border-radius:12px; overflow:hidden; font-size:13px; }
  th, td { padding:9px 10px; text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; }
  th { background:#eef2f9; font-size:12px; color:var(--muted); font-weight:600; }
  tbody tr { cursor:pointer; }
  tbody tr:hover { background:#f7faff; }
  .scroll { overflow-x:auto; }
  .tag { display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; }
  .t-over { background:#fdeceb; color:var(--over); }
  .t-under { background:#e9f7ef; color:var(--under); }
  .t-within { background:#f7f2e2; color:var(--mid); }
  .muted { color:var(--muted); font-size:12.5px; line-height:1.7; }
  .tabs { display:flex; gap:6px; margin-bottom:12px; overflow-x:auto; }
  .tabs button { background:#fff; color:var(--muted); border:1px solid var(--line); white-space:nowrap; }
  .tabs button.on { background:var(--brand); color:#fff; border-color:var(--brand); }
  .hide { display:none; }
  .panel { background:#fff; border:1px solid var(--line); border-radius:14px; padding:12px; margin-bottom:12px; }
  .panel h3 { margin:0 0 8px; font-size:15px; }
  .note { border-bottom:1px dashed var(--line); padding:8px 0; font-size:13px; }
  .note b { color:var(--brand); }
  textarea { width:100%; min-height:64px; padding:9px; border:1px solid var(--line); border-radius:10px; font-family:inherit; font-size:14px; }
  .row { display:flex; gap:8px; flex-wrap:wrap; }
  .row > * { flex:1; min-width:140px; }
  footer { padding:18px 14px 28px; text-align:center; color:var(--muted); font-size:11.5px; line-height:1.8; }
  #toast { position:fixed; inset-inline:0; bottom:16px; display:flex; justify-content:center; pointer-events:none; z-index:9; }
  #toast div { background:#141c2b; color:#fff; padding:10px 16px; border-radius:10px; font-size:13px; opacity:0; transition:opacity .2s; }
  #toast div.on { opacity:.95; }
  @media (max-width:640px) {
    #tbl thead, #series thead { display:none; }
    #tbl, #tbl tbody, #tbl tr, #tbl td, #series, #series tbody, #series tr, #series td { display:block; width:100%; }
    #tbl tr, #series tr { border:1px solid var(--line); border-radius:12px; margin-bottom:8px; background:#fff; padding:8px 10px; }
    #tbl td, #series td { border:none; padding:4px 0; white-space:normal; display:flex; justify-content:space-between; gap:10px; align-items:center; }
    #tbl td::before, #series td::before { content:attr(data-label); color:var(--muted); font-size:11.5px; }
    #tbl td:first-child, #series td:first-child { font-weight:700; font-size:14.5px; border-bottom:1px solid var(--line); padding-bottom:6px; margin-bottom:4px; }
    #tbl td:first-child::before, #series td:first-child::before { content:""; }
  }

  .barfill { height:6px; border-radius:4px; background:#eef2f9; margin-top:4px; overflow:hidden; }
  .barfill i { display:block; height:100%; }
</style>
</head>
<body>
<header>
  <h1>تحليل الانحراف: الموازنة مقابل الفعلي</h1>
  <p>موازنة وحدات الإنفاق في مدينة نيويورك مقابل ما أُنفق فعلاً، مع ترتيب الانحرافات بالمبلغ والنسبة معاً حتى لا يضيع الانحراف الكبير وسط الصغار.</p>
</header>
<main>
  <div class="bar">
    <select id="year"><option value="">كل السنوات</option></select>
    <select id="sort">
      <option value="significance">ترتيب: الأهمية المركّبة</option>
      <option value="amount">ترتيب: المبلغ</option>
      <option value="pct">ترتيب: النسبة</option>
      <option value="name">ترتيب: الاسم</option>
    </select>
    <select id="status">
      <option value="">كل الحالات</option>
      <option value="over">تجاوز الموازنة</option>
      <option value="under">أقل من الموازنة</option>
      <option value="within">داخل الحدود</option>
    </select>
    <input type="search" id="q" placeholder="ابحث باسم الجهة">
    <button class="ghost" type="button" id="dl">تنزيل التقرير (CSV)</button>
  </div>

  <div class="tabs">
    <button data-tab="table" class="on">جدول الانحرافات</button>
    <button data-tab="notes">ملاحظات المحلل</button>
  </div>

  <div id="tab-table">
    <section class="grid" id="kpis"></section>
    <div id="detail" class="panel hide"></div>
    <div class="scroll"><table id="tbl"></table></div>
    <p class="muted" id="hint"></p>
  </div>

  <div id="tab-notes" class="hide">
    <div id="notes"></div>
  </div>
</main>
<footer>
  البيانات: <span id="src">…</span><br>
  الانحراف = الموازنة المعدّلة − المصروف الفعلي (بالموازنة الموجبة يعني توفير). الحالة "داخل الحدود" عند ±5%.
</footer>
<script>document.getElementById("dl").onclick=function(){var p=new URLSearchParams({year:document.getElementById("year").value,sort:document.getElementById("sort").value,status:document.getElementById("status").value,q:document.getElementById("q").value});location.href="/api/variance.csv?"+p.toString();};</script>
<div id="toast"><div></div></div>
<script>
var state = { year: "", sort: "significance", status: "", q: "", tab: "table", selected: null };
function fmt(n) { return (n || 0).toLocaleString("en-US", { maximumFractionDigits: 1 }); }
function money(n) { return '<span dir="ltr">' + fmt(n) + "</span>"; }
function musd(n) { return '<span dir="ltr">$' + fmt(n) + "M</span>"; }
function smusd(n) { return '<span dir="ltr">' + (n >= 0 ? "+" : "") + fmt(n) + "M</span>"; }
function spct(n) { return '<span dir="ltr">' + (n >= 0 ? "+" : "") + n + "%</span>"; }
function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
function toast(m) { var t = document.querySelector("#toast div"); t.textContent = m; t.classList.add("on"); setTimeout(function () { t.classList.remove("on"); }, 2600); }
function params() {
  var p = new URLSearchParams();
  if (state.year) p.set("year", state.year);
  if (state.q) p.set("q", state.q);
  if (state.status) p.set("status", state.status);
  p.set("sort", state.sort);
  return p.toString();
}
function badge(s) {
  if (s === "over") return '<span class="tag t-over">تجاوز</span>';
  if (s === "under") return '<span class="tag t-under">توفير</span>';
  return '<span class="tag t-within">داخل الحدود</span>';
}

async function loadTable() {
  var d = await (await fetch("/api/variance?" + params())).json();
  var s = d.summary;
  document.querySelector("#kpis").innerHTML = [
    ["عدد السطور", s.lines, "جهة × سنة مالية"],
    ["الموازنة", musd(s.budget_musd), "المعدّلة"],
    ["الفعلي", musd(s.actual_musd), '<span dir="ltr">' + s.utilisation_pct + "%</span> استهلاك"],
    ["الانحراف", smusd(s.variance_musd), spct(s.variance_pct) + " · تجاوزات: " + s.over_lines]
  ].map(function (r) {
    return '<div class="card"><div class="k">' + r[0] + '</div><div class="v">' + r[1] + '</div><div class="s">' + r[2] + '</div></div>';
  }).join("");

  document.querySelector("#tbl").innerHTML =
    "<thead><tr><th>الجهة</th><th>السنة</th><th>الموازنة</th><th>الفعلي</th><th>الانحراف</th><th>الانحراف %</th><th>الأهمية</th><th>الحالة</th></tr></thead><tbody>" +
    d.rows.map(function (r) {
      var pct = Math.min(Math.abs(r.variance_pct), 100);
      var color = r.status === "over" ? "var(--over)" : (r.status === "under" ? "var(--under)" : "var(--mid)");
      return '<tr data-code="' + r.agency_code + '" data-year="' + r.fiscal_year + '">' +
        '<td data-label="الجهة">' + esc(r.agency_name) + '</td><td data-label="السنة">' + r.fiscal_year + '</td>' +
        '<td data-label="الموازنة">' + musd(r.budget_musd) + '</td><td data-label="الفعلي">' + musd(r.actual_musd) + '</td>' +
        '<td data-label="الانحراف">' + smusd(r.variance_musd) + '</td>' +
        '<td data-label="الانحراف %">' + spct(r.variance_pct) + '<div class="barfill"><i style="width:' + pct + '%;background:' + color + '"></i></div></td>' +
        '<td data-label="الأهمية">' + '<span dir="ltr">' + r.significance + '</span></td><td data-label="الحالة">' + badge(r.status) + '</td></tr>';
    }).join("") + "</tbody>";
  document.querySelector("#hint").textContent = "اضغط على أي سطر لعرض سلسلة الجهة عبر السنوات وإضافة ملاحظة. السطور المعروضة: " + d.rows.length + " من " + d.total + ".";
  Array.prototype.forEach.call(document.querySelectorAll("#tbl tbody tr"), function (tr) {
    tr.onclick = function () { openAgency(tr.dataset.code, tr.dataset.year); };
  });
}

async function openAgency(code, year) {
  state.selected = { code: code, year: year };
  var d = await (await fetch("/api/agency/" + encodeURIComponent(code))).json();
  var el = document.querySelector("#detail");
  el.classList.remove("hide");
  el.innerHTML = '<h3>' + esc(d.agency_name) + " — " + esc(code) + "</h3>" +
    '<div class="scroll"><table id="series"><thead><tr><th>السنة</th><th>الموازنة</th><th>الفعلي</th><th>الانحراف</th><th>الانحراف %</th><th>وحدات مقارنة</th><th>الحالة</th></tr></thead><tbody>' +
    d.series.map(function (r) {
      return '<tr><td data-label="السنة">' + r.fiscal_year + '</td><td data-label="الموازنة">' + musd(r.budget_musd) + '</td><td data-label="الفعلي">' + musd(r.actual_musd) + '</td><td data-label="الانحراف">' + smusd(r.variance_musd) + '</td><td data-label="الانحراف %">' + spct(r.variance_pct) + '</td><td data-label="وحدات مقارنة">' + r.units_compared + '</td><td data-label="الحالة">' + badge(r.status) + '</td></tr>';
    }).join("") + "</tbody></table></div>" +
    '<div style="margin-top:10px"><textarea id="note" placeholder="سبب الانحراف في هذه الجهة..."></textarea>' +
    '<div class="row" style="margin-top:6px"><button id="savenote">حفظ الملاحظة</button></div></div>' +
    '<div id="agencynotes" style="margin-top:10px">' + (d.notes.length ? d.notes.map(function (n) {
      return '<div class="note"><b>' + esc(n.fiscal_year) + "</b> — " + esc(n.body) + "</div>";
    }).join("") : '<p class="muted">لا ملاحظات على هذه الجهة بعد.</p>') + "</div>";
  document.querySelector("#savenote").onclick = async function () {
    var body = document.querySelector("#note").value;
    var r = await fetch("/api/notes", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ agency_code: code, fiscal_year: year, body: body }) });
    var res = await r.json();
    if (!r.ok) { toast((res.detail || ["تعذر الحفظ"]).join(" · ")); return; }
    toast("تم حفظ الملاحظة"); openAgency(code, year);
  };
  el.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function loadNotes() {
  var p = new URLSearchParams(); if (state.year) p.set("year", state.year);
  var d = await (await fetch("/api/notes?" + p.toString())).json();
  document.querySelector("#notes").innerHTML = d.rows.length
    ? d.rows.map(function (n) { return '<div class="panel"><b>' + esc(n.agency_name || n.agency_code) + "</b> · " + esc(n.fiscal_year) + '<div class="note">' + esc(n.body) + "</div></div>"; }).join("")
    : '<div class="panel muted">لا ملاحظات محفوظة بعد. افتح جهة من الجدول وأضف ملاحظة.</div>';
}

document.querySelectorAll(".tabs button").forEach(function (b) {
  b.onclick = function () {
    document.querySelectorAll(".tabs button").forEach(function (x) { x.classList.remove("on"); });
    b.classList.add("on");
    state.tab = b.dataset.tab;
    document.querySelector("#tab-table").classList.toggle("hide", state.tab !== "table");
    document.querySelector("#tab-notes").classList.toggle("hide", state.tab !== "notes");
    if (state.tab === "notes") loadNotes();
  };
});
document.querySelector("#year").onchange = function (e) { state.year = e.target.value; loadTable(); };
document.querySelector("#sort").onchange = function (e) { state.sort = e.target.value; loadTable(); };
document.querySelector("#status").onchange = function (e) { state.status = e.target.value; loadTable(); };
document.querySelector("#q").oninput = function (e) { clearTimeout(window._t); window._t = setTimeout(function () { state.q = e.target.value; loadTable(); }, 300); };

// The data-source line used to sit on "…" for ever when the health call failed: there was no
// failure path at all, so a slow or refused request left a permanent loading state in the footer.
// Now it always resolves to either the description or a sentence saying it could not be read.
function setSource(text) { var el = document.querySelector("#src"); if (el) el.textContent = text; }
function describeSource(h) {
  if (!h || h.lines == null || h.agencies == null) return "تعذّر قراءة وصف البيانات من الخادم — الأرقام المعروضة من آخر استجابة ناجحة.";
  return "NYC Open Data — Mayor's Management Report Spending and Budget (" + h.lines + " سطر، " + h.agencies + " جهة، " + h.first_year + "–" + h.last_year + ")";
}
(function loadSource() {
  var ctl = window.AbortController ? new AbortController() : null;
  var timer = setTimeout(function () { if (ctl) ctl.abort(); }, 8000);
  fetch("/api/health", ctl ? { signal: ctl.signal } : undefined)
    .then(function (r) { return r.json(); })
    .then(function (h) { clearTimeout(timer); setSource(describeSource(h)); })
    .catch(function () { clearTimeout(timer); setSource("تعذّر قراءة وصف البيانات من الخادم — الأرقام المعروضة من آخر استجابة ناجحة."); });
})();
fetch("/api/years").then(function (r) { return r.json(); }).then(function (d) {
  var sel = document.querySelector("#year");
  (d.years || []).forEach(function (y) { var o = document.createElement("option"); o.value = y; o.textContent = y; sel.appendChild(o); });
}).catch(function () { toast("تعذّر تحميل قائمة السنوات"); });
loadTable();
</script>
</body>
</html>
"""


# In-app changelog badge shown in the running product.
UPGRADE_BADGE = r'''<style id="upgrade-badge-pad">body{padding-bottom:56px}</style><script id="upgrade-badge">(function(){
if (window.__upgradeBadgeLoaded) return; window.__upgradeBadgeLoaded = true;
var CFG = {"title": "What changed in this app", "sub": "Upgraded on four axes. Everything below is running in the app you are looking at.", "axes": [{"title": "Error handling", "points": ["Every response carries X-Request-ID, and a request that brings its own id gets it back.", "An unexpected failure returns one JSON shape with the request id instead of a stack trace.", "An unknown ?section= is a 400 that lists the sections that exist."]}, {"title": "Permissions and security", "points": ["Security headers on every response: nosniff, frame-deny, referrer-policy, permissions-policy, HSTS.", "Writing a note is limited to 20 an hour per client; the next one answers 429 with Retry-After.", "Notes are validated before they are stored: an empty body is a 400 with the reason."]}, {"title": "Performance with larger data", "points": ["?section= returns one part of the response instead of building all of it.", "Responses over 600 bytes are gzipped.", "The variance list stays capped and reports its total, so the page never pulls every line."]}, {"title": "Reliable tests", "points": ["The health contract, the headers, the request id echo, the validation cases and the rate limit are covered by tests that run on every push; the count on the badge is read from the status endpoint, never typed."]}], "meta": "Checked on the live URL after the deploy."};
var host = document.createElement('div');
host.setAttribute('data-upgrade-badge','1');
host.style.cssText = 'position:fixed;z-index:2147483000;inset-inline-start:12px;bottom:12px;';
var root = host.attachShadow({mode:'open'});
var css = ''
+'*{box-sizing:border-box;font-family:inherit}'
+'.pill{display:inline-flex;align-items:center;gap:6px;background:#0f766e;color:#fff;border:0;border-radius:999px;padding:7px 12px;font:600 12px/1 "Segoe UI",Tahoma,Arial,sans-serif;cursor:pointer;box-shadow:0 2px 10px rgba(0,0,0,.18);opacity:.92}'
+'.pill:hover,.pill:focus-visible{opacity:1;outline:2px solid #fff;outline-offset:2px}'
+'.pill .dot{width:6px;height:6px;border-radius:50%;background:#5eead4}'
+'.wrap{position:fixed;inset:0;background:rgba(10,20,25,.45);display:none}'
+'.wrap[data-open="1"]{display:block}'
+'.panel{position:fixed;inset-inline:0;bottom:0;max-height:78vh;overflow:auto;background:#fff;color:#14232b;border-radius:14px 14px 0 0;padding:16px 16px calc(16px + env(safe-area-inset-bottom));box-shadow:0 -6px 30px rgba(0,0,0,.25);font:14px/1.6 "Segoe UI",Tahoma,Arial,sans-serif;direction:ltr;text-align:left}'
+'.panel h4{margin:0 0 2px;font-size:15px}'
+'.panel .sub{color:#52636d;font-size:12px;margin:0 0 10px}'
+'.panel .axis{border-top:1px solid #e6edf1;padding:9px 0 4px}'
+'.panel .axis b{display:block;font-size:13px;color:#0f766e;margin-bottom:2px}'
+'.panel ul{margin:2px 0 0;padding-inline-start:18px;font-size:12.5px;color:#243642}'
+'.panel li{margin:2px 0}'
+'.panel .close{position:absolute;inset-inline-end:12px;top:12px;background:#eef3f6;border:0;border-radius:8px;width:30px;height:30px;font-size:16px;line-height:1;cursor:pointer;color:#14232b}'
+'.panel .meta{margin-top:10px;font-size:11.5px;color:#52636d}'
+'@media(min-width:640px){.panel{inset-inline:auto;inset-inline-start:50%;transform:translateX(-50%);width:min(560px,92vw);border-radius:14px;bottom:16px}}';
var style = document.createElement('style'); style.textContent = css;
var btn = document.createElement('button');
btn.className='pill'; btn.type='button';
btn.setAttribute('aria-haspopup','dialog');
btn.innerHTML = '<span class="dot"></span>v3 &middot; <span id="testcount">tests</span> &middot; what changed';
// the count comes from the status endpoint, which CI writes from the real run: a typed number is how
// a badge ends up disagreeing with the app, the repo and a CV
fetch('/api/status', {cache:'no-store'}).then(function(r){ return r.json(); }).then(function(d){
  var t = (d && d.tests && d.tests.total) || (d && d.ci && d.ci.tests && d.ci.tests.total);
  // the badge lives in this component's shadow root, so document.getElementById cannot see it
  var el = btn.querySelector('#testcount');
  if (el && typeof t === 'number') el.textContent = t + ' tests';
}).catch(function(){});
var wrap = document.createElement('div'); wrap.className='wrap';
var panel = document.createElement('div'); panel.className='panel'; panel.setAttribute('role','dialog'); panel.setAttribute('aria-modal','true');
var axes = CFG.axes.map(function(a){ return '<div class="axis"><b>'+a.title+'</b><ul>'+a.points.map(function(p){return '<li>'+p+'</li>';}).join('')+'</ul></div>'; }).join('');
panel.innerHTML = '<button class="close" aria-label="Close">&times;</button><h4>'+CFG.title+'</h4><p class="sub">'+CFG.sub+'</p>'+axes+'<p class="meta">'+CFG.meta+'</p>';
wrap.appendChild(panel); root.appendChild(style); root.appendChild(btn); root.appendChild(wrap);
function open(){ wrap.setAttribute('data-open','1'); panel.querySelector('.close').focus(); }
function close(){ wrap.removeAttribute('data-open'); btn.focus(); }
btn.addEventListener('click', open);
panel.querySelector('.close').addEventListener('click', close);
wrap.addEventListener('click', function(e){ if (e.target === wrap) close(); });
document.addEventListener('keydown', function(e){ if (e.key === 'Escape' && wrap.getAttribute('data-open') === '1') close(); });
(document.body || document.documentElement).appendChild(host);
})();</script>'''
FOOTER_BADGE = r"""<div id="footer-badge" hidden style="text-align:center;font-size:12px;line-height:1.5;color:#52636d;padding:16px 12px 20px;font-family:'Segoe UI',Tahoma,Arial,sans-serif"></div>
<script id="footer-badge-script">(function(){var e=document.getElementById('footer-badge');if(!e)return;
function put(s){if(!s)return false;var t=s.tests&&typeof s.tests.total==='number'?s.tests.total:null;var c=s.coverage?(s.coverage.lines!=null?s.coverage.lines:s.coverage.statements):null;if(t==null&&c==null)return false;var p=[];if(t!=null)p.push(t+' tests');if(c!=null)p.push(c+'% coverage');e.textContent=p.join(' \u00b7 ');e.hidden=false;return true;}
fetch('/status.json',{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(s){if(put(s))return;throw 0;}).catch(function(){fetch('/api/status',{cache:'no-store'}).then(function(r){return r.ok?r.json():null;}).then(function(s){put(s);}).catch(function(){});});})();</script>"""
PAGE = PAGE.replace('</body>', UPGRADE_BADGE + '</body>')
PAGE = PAGE.replace('</body>', FOOTER_BADGE + '</body>')

/* The variance page's client script, in TypeScript.
 *
 * Compiled to ui/dist/page.js by `npm run build` and inlined into the page by app/ui.py, so the
 * browser runs this file's output and nothing else. The payload shapes below are the ones
 * /api/variance, /api/agency, /api/notes and /api/health return.
 */

type Status = "over" | "under" | "within" | string;

interface State {
  year: string;
  sort: string;
  status: string;
  q: string;
  tab: string;
  selected: { code: string; year: string } | null;
}

interface VarianceRow {
  agency_code: string;
  agency_name: string;
  fiscal_year: string | number;
  budget_musd: number;
  actual_musd: number;
  variance_musd: number;
  variance_pct: number;
  significance: number;
  status: Status;
}

interface Summary {
  lines: number;
  budget_musd: number;
  actual_musd: number;
  utilisation_pct: number;
  variance_musd: number;
  variance_pct: number;
  over_lines: number;
}

interface VarianceResponse { summary: Summary; rows: VarianceRow[]; total: number }

interface SeriesRow {
  fiscal_year: string | number;
  budget_musd: number;
  actual_musd: number;
  variance_musd: number;
  variance_pct: number;
  units_compared: number;
  status: Status;
}

interface NoteRow { fiscal_year: string | number; body: string; agency_name?: string; agency_code?: string }
interface AgencyResponse { agency_name: string; series: SeriesRow[]; notes: NoteRow[] }
interface NotesResponse { rows: NoteRow[] }
interface Health { lines?: number; agencies?: number; first_year?: string | number; last_year?: string | number }
interface YearsResponse { years?: Array<string | number> }

const state: State = {year: "", sort: "significance", status: "", q: "", tab: "table", selected: null};

function q<E extends HTMLElement = HTMLElement>(sel: string): E {
  const el = document.querySelector(sel);
  if (!el) throw new Error("missing element " + sel);
  return el as E;
}
function fmt(n: number | null | undefined): string {
  return (n || 0).toLocaleString("en-US", {maximumFractionDigits: 1});
}
function money(n: number | null | undefined): string { return '<span dir="ltr">' + fmt(n) + "</span>"; }
function musd(n: number | null | undefined): string { return '<span dir="ltr">$' + fmt(n) + "M</span>"; }
function smusd(n: number | null | undefined): string {
  return '<span dir="ltr">' + ((n || 0) >= 0 ? "+" : "") + fmt(n) + "M</span>";
}
function spct(n: number | null | undefined): string {
  return '<span dir="ltr">' + ((n || 0) >= 0 ? "+" : "") + n + "%</span>";
}
function esc(s: unknown): string {
  const map: Record<string, string> = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"};
  return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return map[c]; });
}
function toast(m: string): void {
  const t = q<HTMLElement>("#toast div");
  t.textContent = m;
  t.classList.add("on");
  setTimeout(function () { t.classList.remove("on"); }, 2600);
}
function params(): string {
  const p = new URLSearchParams();
  if (state.year) p.set("year", state.year);
  if (state.q) p.set("q", state.q);
  if (state.status) p.set("status", state.status);
  p.set("sort", state.sort);
  return p.toString();
}
function badge(s: Status): string {
  if (s === "over") return '<span class="tag t-over">تجاوز</span>';
  if (s === "under") return '<span class="tag t-under">توفير</span>';
  return '<span class="tag t-within">داخل الحدود</span>';
}

async function loadTable(): Promise<void> {
  const d = await (await fetch("/api/variance?" + params())).json() as VarianceResponse;
  const s = d.summary;
  q("#kpis").innerHTML = [
    ["عدد السطور", String(s.lines), "جهة × سنة مالية"],
    ["الموازنة", musd(s.budget_musd), "المعدّلة"],
    ["الفعلي", musd(s.actual_musd), '<span dir="ltr">' + s.utilisation_pct + "%</span> استهلاك"],
    ["الانحراف", smusd(s.variance_musd), spct(s.variance_pct) + " · تجاوزات: " + s.over_lines]
  ].map(function (r) {
    return '<div class="card"><div class="k">' + r[0] + '</div><div class="v">' + r[1] + '</div><div class="s">' + r[2] + '</div></div>';
  }).join("");

  q("#tbl").innerHTML =
    "<thead><tr><th>الجهة</th><th>السنة</th><th>الموازنة</th><th>الفعلي</th><th>الانحراف</th><th>الانحراف %</th><th>الأهمية</th><th>الحالة</th></tr></thead><tbody>"
    + d.rows.map(function (r) {
      const pct = Math.min(Math.abs(r.variance_pct), 100);
      const color = r.status === "over" ? "var(--over)" : (r.status === "under" ? "var(--under)" : "var(--mid)");
      return '<tr data-code="' + r.agency_code + '" data-year="' + r.fiscal_year + '">'
        + '<td data-label="الجهة">' + esc(r.agency_name) + '</td><td data-label="السنة">' + r.fiscal_year + '</td>'
        + '<td data-label="الموازنة">' + musd(r.budget_musd) + '</td><td data-label="الفعلي">' + musd(r.actual_musd) + '</td>'
        + '<td data-label="الانحراف">' + smusd(r.variance_musd) + '</td>'
        + '<td data-label="الانحراف %">' + spct(r.variance_pct) + '<div class="barfill"><i style="width:' + pct + '%;background:' + color + '"></i></div></td>'
        + '<td data-label="الأهمية">' + '<span dir="ltr">' + r.significance + '</span></td>'
        + '<td data-label="الحالة">' + badge(r.status) + '</td></tr>';
    }).join("") + "</tbody>";
  q("#hint").textContent = "اضغط على أي سطر لعرض سلسلة الجهة عبر السنوات وإضافة ملاحظة. السطور المعروضة: " + d.rows.length + " من " + d.total + ".";
  const rows = Array.prototype.slice.call(document.querySelectorAll("#tbl tbody tr")) as HTMLTableRowElement[];
  rows.forEach(function (tr) {
    tr.onclick = function () { void openAgency(tr.dataset.code as string, tr.dataset.year as string); };
  });
}

async function openAgency(code: string, year: string): Promise<void> {
  state.selected = {code: code, year: year};
  const d = await (await fetch("/api/agency/" + encodeURIComponent(code))).json() as AgencyResponse;
  const el = q("#detail");
  el.classList.remove("hide");
  el.innerHTML = '<h3>' + esc(d.agency_name) + " — " + esc(code) + "</h3>"
    + '<div class="scroll"><table id="series"><thead><tr><th>السنة</th><th>الموازنة</th><th>الفعلي</th><th>الانحراف</th><th>الانحراف %</th><th>وحدات مقارنة</th><th>الحالة</th></tr></thead><tbody>'
    + d.series.map(function (r) {
      return '<tr><td data-label="السنة">' + r.fiscal_year + '</td><td data-label="الموازنة">' + musd(r.budget_musd)
        + '</td><td data-label="الفعلي">' + musd(r.actual_musd) + '</td><td data-label="الانحراف">' + smusd(r.variance_musd)
        + '</td><td data-label="الانحراف %">' + spct(r.variance_pct) + '</td><td data-label="وحدات مقارنة">' + r.units_compared
        + '</td><td data-label="الحالة">' + badge(r.status) + '</td></tr>';
    }).join("") + "</tbody></table></div>"
    + '<div style="margin-top:10px"><textarea id="note" placeholder="سبب الانحراف في هذه الجهة..."></textarea>'
    + '<div class="row" style="margin-top:6px"><button id="savenote">حفظ الملاحظة</button></div></div>'
    + '<div id="agencynotes" style="margin-top:10px">' + (d.notes.length ? d.notes.map(function (n) {
      return '<div class="note"><b>' + esc(n.fiscal_year) + "</b> — " + esc(n.body) + "</div>";
    }).join("") : '<p class="muted">لا ملاحظات على هذه الجهة بعد.</p>') + "</div>";
  q("#savenote").onclick = async function () {
    const body = q<HTMLTextAreaElement>("#note").value;
    const r = await fetch("/api/notes", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({agency_code: code, fiscal_year: year, body: body})
    });
    const res = await r.json() as { detail?: string[] };
    if (!r.ok) { toast((res.detail || ["تعذر الحفظ"]).join(" · ")); return; }
    toast("تم حفظ الملاحظة");
    void openAgency(code, year);
  };
  el.scrollIntoView({behavior: "smooth", block: "start"});
}

async function loadNotes(): Promise<void> {
  const p = new URLSearchParams();
  if (state.year) p.set("year", state.year);
  const d = await (await fetch("/api/notes?" + p.toString())).json() as NotesResponse;
  q("#notes").innerHTML = d.rows.length
    ? d.rows.map(function (n) {
        return '<div class="panel"><b>' + esc(n.agency_name || n.agency_code) + "</b> · " + esc(n.fiscal_year)
          + '<div class="note">' + esc(n.body) + "</div></div>";
      }).join("")
    : '<div class="panel muted">لا ملاحظات محفوظة بعد. افتح جهة من الجدول وأضف ملاحظة.</div>';
}

const tabButtons = Array.prototype.slice.call(document.querySelectorAll(".tabs button")) as HTMLButtonElement[];
tabButtons.forEach(function (b) {
  b.onclick = function () {
    tabButtons.forEach(function (x) { x.classList.remove("on"); });
    b.classList.add("on");
    state.tab = b.dataset.tab as string;
    q("#tab-table").classList.toggle("hide", state.tab !== "table");
    q("#tab-notes").classList.toggle("hide", state.tab !== "notes");
    if (state.tab === "notes") void loadNotes();
  };
});

q<HTMLSelectElement>("#year").onchange = function (e) { state.year = (e.target as HTMLSelectElement).value; void loadTable(); };
q<HTMLSelectElement>("#sort").onchange = function (e) { state.sort = (e.target as HTMLSelectElement).value; void loadTable(); };
q<HTMLSelectElement>("#status").onchange = function (e) { state.status = (e.target as HTMLSelectElement).value; void loadTable(); };

let searchTimer: number | undefined;
q<HTMLInputElement>("#q").oninput = function (e) {
  clearTimeout(searchTimer);
  const value = (e.target as HTMLInputElement).value;
  searchTimer = setTimeout(function () { state.q = value; void loadTable(); }, 300) as unknown as number;
};

/* The data-source line used to sit on "..." for ever when the health call failed: there was no
 * failure path at all, so a slow or refused request left a permanent loading state in the footer.
 * Now it always resolves to either the description or a sentence saying it could not be read. */
function setSource(text: string): void {
  const el = document.querySelector("#src");
  if (el) el.textContent = text;
}
function describeSource(h: Health | null): string {
  if (!h || h.lines == null || h.agencies == null) {
    return "تعذّر قراءة وصف البيانات من الخادم — الأرقام المعروضة من آخر استجابة ناجحة.";
  }
  return "NYC Open Data — Mayor's Management Report Spending and Budget (" + h.lines + " سطر، " + h.agencies
    + " جهة، " + h.first_year + "–" + h.last_year + ")";
}
(function loadSource(): void {
  const ctl = window.AbortController ? new AbortController() : null;
  const timer = setTimeout(function () { if (ctl) ctl.abort(); }, 8000);
  fetch("/api/health", ctl ? {signal: ctl.signal} : undefined)
    .then(function (r) { return r.json() as Promise<Health>; })
    .then(function (h) { clearTimeout(timer); setSource(describeSource(h)); })
    .catch(function () {
      clearTimeout(timer);
      setSource("تعذّر قراءة وصف البيانات من الخادم — الأرقام المعروضة من آخر استجابة ناجحة.");
    });
})();

fetch("/api/years").then(function (r) { return r.json() as Promise<YearsResponse>; }).then(function (d) {
  const sel = q<HTMLSelectElement>("#year");
  (d.years || []).forEach(function (y) {
    const o = document.createElement("option");
    o.value = String(y);
    o.textContent = String(y);
    sel.appendChild(o);
  });
}).catch(function () { toast("تعذّر تحميل قائمة السنوات"); });

void loadTable();

"""The Power BI Desktop guide, bilingual, next to the CSV export links.

A .pbix cannot be built on a Linux box, so this page hands over the two things that actually
are: the star schema as CSV, and the steps to rebuild the same pages from it in Power BI
Desktop. It says that plainly in both languages rather than shipping a file that pretends.
"""

PAGE = r"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>بيانات Power BI — الموازنة الرأسمالية</title>
<style>
  :root{--bg:#070b14;--panel:#0f172a;--line:#1e2a44;--ink:#e8eefc;--muted:#8ea0bf;--dim:#5d7095;--accent:#22d3ee;--accent2:#3b82f6}
  *{box-sizing:border-box}
  body{margin:0;background:radial-gradient(900px 500px at 80% -10%,rgba(34,211,238,.10),transparent 60%),var(--bg);color:var(--ink);font-family:"Segoe UI",Tahoma,"Noto Naskh Arabic",system-ui,sans-serif;line-height:1.75}
  .wrap{max-width:900px;margin:0 auto;padding:24px 18px 60px}
  a{color:var(--accent)}
  h1{font-size:22px;margin:0 0 6px}
  h2{font-size:16px;margin:26px 0 8px;color:#cfe3ff}
  p,li{font-size:14px;color:#c7d3e8}
  .card{background:linear-gradient(180deg,rgba(19,30,53,.92),rgba(15,23,42,.92));border:1px solid var(--line);border-radius:14px;padding:16px;margin-top:14px}
  .files{display:grid;gap:8px;grid-template-columns:1fr}
  @media(min-width:700px){.files{grid-template-columns:1fr 1fr}}
  .file{display:flex;justify-content:space-between;gap:10px;align-items:center;border:1px solid var(--line);border-radius:10px;padding:9px 12px;background:rgba(11,17,32,.6);text-decoration:none;color:var(--ink);font-size:13px}
  .file:hover{border-color:var(--accent)}
  .file code{color:var(--accent);font-size:12px}
  .en{direction:ltr;text-align:left}
  ol{padding-inline-start:22px}
  code{background:rgba(34,211,238,.10);padding:1px 5px;border-radius:5px;font-size:12.5px}
  .note{border-inline-start:3px solid #fbbf24;padding:8px 12px;background:rgba(251,191,36,.08);border-radius:8px;font-size:13px}
  .top{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:10px}
  .chip{border:1px solid var(--line);border-radius:999px;padding:6px 12px;font-size:12px;color:var(--muted);text-decoration:none}
  .chip:hover{border-color:var(--accent);color:var(--ink)}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <a class="chip" href="/dashboard">لوحة البيانات</a>
    <a class="chip" href="/">التقرير</a>
    <a class="chip" href="/status">حالة النظام</a>
  </div>
  <h1>بيانات Power BI — الموازنة الرأسمالية مقابل المصروف</h1>
  <p>ملفات CSV بمخطط نجمي (Fact و Dimensions) مبنية من نفس الجداول التي تقرأ منها اللوحة، مع خطوات إعادة بناء نفس الصفحات في Power BI Desktop.</p>

  <div class="card">
    <h2>الملفات</h2>
    <div class="files">
      <a class="file" href="/api/dash/powerbi/fact_capital_budget.csv"><span>حقيقة الموازنة والمصروف</span><code>fact_capital_budget.csv</code></a>
      <a class="file" href="/api/dash/powerbi/dim_date.csv"><span>بعد التاريخ (الفترة والسنة والربع)</span><code>dim_date.csv</code></a>
      <a class="file" href="/api/dash/powerbi/dim_borough.csv"><span>بعد الحي</span><code>dim_borough.csv</code></a>
      <a class="file" href="/api/dash/powerbi/dim_agency.csv"><span>بعد الجهة</span><code>dim_agency.csv</code></a>
      <a class="file" href="/api/dash/powerbi/dim_category.csv"><span>بعد الفئة</span><code>dim_category.csv</code></a>
    </div>
    <p class="note">لا يمكن إنشاء ملف <code>.pbix</code> على خادم لينكس بدون Power BI Desktop، لذلك لا يوجد ملف pbix هنا. الملفات أعلاه هي البيانات النظيفة، والخطوات أدناه تعيد بناء نفس الصفحات في دقائق.</p>
  </div>

  <div class="card ar">
    <h2>خطوات إعادة البناء</h2>
    <ol>
      <li>افتح Power BI Desktop، ثم <b>Get data ← Text/CSV</b> واختر الخمسة ملفات. الترميز UTF-8 مع BOM حتى تظهر العناوين العربية سليمة.</li>
      <li>في <b>Model view</b> اسحب العلاقات: <code>fact_capital_budget[period] → dim_date[period]</code>، و<code>[borough] → dim_borough[borough]</code>، و<code>[agency] → dim_agency[agency]</code>، و<code>[category] → dim_category[category]</code>. كلها متعدد إلى واحد باتجاه واحد.</li>
      <li>أنشئ مقاييس DAX: <code>Budget = SUM(fact_capital_budget[budget_usd])</code>، <code>Spend = SUM(fact_capital_budget[spend_usd])</code>، <code>Spend % = DIVIDE([Spend],[Budget])</code>، <code>Variance = [Budget]-[Spend]</code>، <code>Projects = DISTINCTCOUNT(fact_capital_budget[fms_id])</code>.</li>
      <li>الصفحة الأولى: مقياس دائري (Gauge) بقيمة <code>Spend %</code> وهدفه <code>1</code> (أي 100% من الموازنة)، وبطاقات KPI على اليسار.</li>
      <li>التفصيل: شريط أعمدة أفقي حسب الحي، وآخر حسب الفئة، مع <code>Variance</code> كنص. استخدم <b>Drill through</b> على الحقلين لفتح صفحة تفاصيل المشروعات.</li>
      <li>جدول هامش الفئات: <code>dim_category</code> مع <code>Budget</code> و<code>Spend</code> و<code>Variance</code> و<code>Spend %</code>.</li>
      <li>المرشّحات: <code>dim_date[fiscal_year]</code> و<code>fiscal_quarter]</code> كـ Slicers، ثم <b>View ← Sync slicers</b> بين الصفحات.</li>
      <li>للتبديل بين العربية والإنجليزية: أضف عمود الترجمة من <code>dim_borough[borough_ar]</code> و<code>dim_category[category_ar]</code>، واعمل صفحتين متزامنتين إحداهما RTL.</li>
    </ol>
  </div>

  <div class="card en">
    <h2>English</h2>
    <p>Five CSVs in a star schema, exported from the same tables the live dashboard reads: one fact (<code>fact_capital_budget</code>) and four dimensions (date, borough, agency, category). Grain: one row per project per reporting period, with budget and spend to date summed across the project's budget lines.</p>
    <ol>
      <li>Power BI Desktop → Get data → Text/CSV, all five files. They carry a UTF-8 BOM so the Arabic columns survive.</li>
      <li>Model view: relate <code>fact[period] → dim_date[period]</code>, <code>fact[borough] → dim_borough[borough]</code>, <code>fact[agency] → dim_agency[agency]</code>, <code>fact[category] → dim_category[category]</code>, many-to-one, single direction.</li>
      <li>Measures: <code>Budget = SUM(fact_capital_budget[budget_usd])</code>, <code>Spend = SUM(fact_capital_budget[spend_usd])</code>, <code>Spend % = DIVIDE([Spend],[Budget])</code>, <code>Variance = [Budget]-[Spend]</code>, <code>Projects = DISTINCTCOUNT(fact_capital_budget[fms_id])</code>.</li>
      <li>Page one: a Gauge of <code>Spend %</code> with target <code>1</code>, KPI cards on the left.</li>
      <li>Drill-through: a bar chart by borough and one by category, with <code>Variance</code> as the tooltip, and a drill-through page keyed on both fields for the project table.</li>
      <li>Category margin table: <code>dim_category</code> with Budget, Spend, Variance, Spend %.</li>
      <li>Slicers: <code>fiscal_year</code> and <code>fiscal_quarter</code> from <code>dim_date</code>, sync slicers across pages.</li>
      <li>Arabic and English: use <code>borough_ar</code> / <code>category_ar</code> for the Arabic page and set its direction to RTL.</li>
    </ol>
    <p class="note">No .pbix is offered: a real one needs Power BI Desktop, which does not run on the Linux host that built this. The CSVs above are the honest substitute, and the steps rebuild the same pages.</p>
  </div>

  <p style="font-size:12px;color:#5d7095;margin-top:22px">المصدر: NYC Open Data — Capital Projects Dashboard, Citywide Budget and Schedule (fb86-vt7u). كل الأرقام بالدولار كما تنشرها المدينة.</p>
</div>
</body>
</html>
"""

"""English is the default the pages open with; Arabic stays one switch away.

The pages were written in Arabic first, so the Arabic markup stays the source of truth and this
module supplies the English for it. `localize(page, lang)` returns the page in the language asked
for, with the document language and direction set to match, and a switch that flips between the two.
Nothing is removed: every Arabic string still renders when `lang=ar`.
"""
import re

# The report page and the Power BI page's chrome. Full sentences, not fragments, so the English
# never reads as a word-for-word patch.
EN = {
    "تحليل الانحراف — الموازنة مقابل الفعلي": "Variance analysis - budget versus actual",
    "تحليل الانحراف: الموازنة مقابل الفعلي": "Variance analysis: budget versus actual",
    "موازنة وحدات الإنفاق في مدينة نيويورك مقابل ما أُنفق فعلاً، مع ترتيب الانحرافات بالمبلغ والنسبة معاً حتى لا يضيع الانحراف الكبير وسط الصغار.":
        "New York City expense units, budget against what was actually spent, with variances ranked by amount and by share together so a large variance cannot hide among small ones.",
    "كل السنوات": "All years",
    "ترتيب: الأهمية المركّبة": "Rank: combined weight",
    "ترتيب: المبلغ": "Rank: amount",
    "ترتيب: النسبة": "Rank: share",
    "ترتيب: الاسم": "Rank: name",
    "كل الحالات": "All statuses",
    "تجاوز الموازنة": "Over budget",
    "أقل من الموازنة": "Under budget",
    "داخل الحدود": "Within range",
    "تنزيل التقرير (CSV)": "Download the report (CSV)",
    "جدول الانحرافات": "Variance table",
    "ملاحظات المحلل": "Analyst notes",
    "البيانات:": "Data:",
    "الانحراف = الموازنة المعدّلة − المصروف الفعلي (بالموازنة الموجبة يعني توفير). الحالة \"داخل الحدود\" عند ±5%.":
        "Variance = adjusted budget minus actual spend, so a positive variance is a saving. \"Within range\" means within 5% either way.",
    "ابحث باسم الجهة": "Search by agency",
    "سبب الانحراف في هذه الجهة...": "Why this agency is off budget...",
    "لوحة الموازنة الرأسمالية — تحليل الانحراف": "Capital budget dashboard - variance analysis",
    "الموازنة الرأسمالية مقابل المصروف": "Capital budget versus spend",
    "بيانات نيويورك المفتوحة · لوحة المشروعات الرأسمالية · الموازنة والمصروف حتى تاريخ التقرير":
        "NYC Open Data · Capital Projects Dashboard · budget and spend to the reporting date",
    "حالة النظام": "System status",
    "بيانات Power BI": "Power BI data",
    "التقرير": "The report",
    "بيانات Power BI — الموازنة الرأسمالية": "Power BI data - the capital budget",
    "بيانات Power BI — الموازنة الرأسمالية مقابل المصروف": "Power BI data - capital budget versus spend",
    "ملفات CSV بمخطط نجمي (Fact و Dimensions) مبنية من نفس الجداول التي تقرأ منها اللوحة، مع خطوات إعادة بناء نفس الصفحات في Power BI Desktop.":
        "CSV files in a star schema (one fact, four dimensions) built from the same tables the dashboard reads, with the steps that rebuild the same pages in Power BI Desktop.",
    "الملفات": "The files",
    "خطوات إعادة البناء": "The steps that rebuild it",
    "المصدر": "Source",
    "المصدر: NYC Open Data — Capital Projects Dashboard, Citywide Budget and Schedule (fb86-vt7u). كل الأرقام بالدولار كما تنشرها المدينة.":
        "Source: NYC Open Data - Capital Projects Dashboard, Citywide Budget and Schedule (fb86-vt7u). Every figure is in dollars as the city publishes it.",
    "كل رقم في هذه الصفحة يقرأ من قاعدة بيانات PostgreSQL عبر واجهة البرمجة الخاصة بالمشروع.":
        "Every number on this page is read from PostgreSQL through the project's own API.",
    "لوحة البيانات": "The dashboard",
    "حقيقة الموازنة والمصروف": "Budget and spend fact",
    "بعد التاريخ (الفترة والسنة والربع)": "Date dimension (period, fiscal year, quarter)",
    "بعد الحي": "Borough dimension",
    "بعد الجهة": "Agency dimension",
    "بعد الفئة": "Category dimension",
    "لا يمكن إنشاء ملف": "No .pbix file here",
    "على خادم لينكس بدون Power BI Desktop، لذلك لا يوجد ملف pbix هنا. الملفات أعلاه هي البيانات النظيفة، والخطوات أدناه تعيد بناء نفس الصفحات في دقائق.":
        "A real .pbix needs Power BI Desktop, which does not run on the Linux host that built this. The CSVs above are the clean data, and the steps below rebuild the same pages in minutes.",
    "عربي": "العربية",
}

SWITCH = ('<div style="max-width:1180px;margin:0 auto;padding:10px 16px 0;text-align:end">'
          '<a href="{href}" hreflang="{lang}" lang="{lang}" '
          'style="font-weight:600;text-decoration:none">&#8203;{label}</a></div>')


TEXT = re.compile(r">([^<>]+)<")
ATTR = re.compile(r"(\b(?:placeholder|title|aria-label|alt)=\")([^\"]*)(\")")


def _apply(html, lang):
    """Replace whole text nodes and whole attribute values, never fragments.

    A substring pass would translate "the files" inside an Arabic sentence and leave the sentence
    half in each language, which is exactly the mixed page this change exists to avoid.
    """
    if lang != "en":
        return html

    def fix_text(m):
        inner = m.group(1)
        stripped = inner.strip()
        if stripped not in EN:
            return m.group(0)
        lead = inner[:len(inner) - len(inner.lstrip())]
        trail = inner[len(inner.rstrip()):]
        return ">" + lead + EN[stripped] + trail + "<"

    def fix_attr(m):
        value = m.group(2).strip()
        return m.group(1) + EN.get(value, m.group(2)) + m.group(3)

    return ATTR.sub(fix_attr, TEXT.sub(fix_text, html))


def localize(html, lang):
    """The page in the language asked for. English by default, Arabic on `lang=ar`."""
    lang = "ar" if str(lang).lower().startswith("ar") else "en"
    if lang == "ar":
        return html
    out = _apply(html, lang)
    out = out.replace('<html lang="ar" dir="rtl">', '<html lang="en" dir="ltr">')
    # Direction-sensitive CSS in these pages keys off [dir="rtl"]; in English the document is ltr.
    out = out.replace('dir="rtl"', 'dir="ltr"')
    # The Power BI page carries both write-ups; the English one is the page, the Arabic one is the switch.
    out = out.replace('<div class="card ar">', '<div class="card ar" hidden>')
    switch = SWITCH.format(href="?lang=ar", lang="ar", label="العربية")
    out = out.replace("</header>", switch + "</header>", 1)
    if switch not in out:
        out = out.replace("<body>", "<body>" + switch, 1)
    return out

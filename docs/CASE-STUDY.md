# Case study: NYC Variance, budget against actual with a ranking that holds

**Live.** https://nyc-variance.vercel.app · **Status.** https://nyc-variance.vercel.app/status ·
**API docs.** https://nyc-variance.vercel.app/docs · **Code.** https://github.com/moamen-altanahy/nyc-variance

Numbers below are from `status.json`, written by CI run 50384584521 (18 December 2026); the live status
page shows the latest run.

## The problem

Budget-versus-actual reports are long tables that nobody reads to the end. Sorted by amount, the biggest
line wins and a small agency that overspent by 161.9% disappears; sorted by percent, a rounding artefact
on a tiny line outranks a 663.8 M$ underspend. The reviewer needs an order that keeps both kinds of
surprise near the top, and a place to write down why a line moved so the next reviewer is not starting
from nothing.

## What was built

A variance workbench over New York City spending: 55 agencies, nine fiscal years, 321 agency-years built
from 3,316 published rows of the Mayor's Management Report. Each row shows budget, actual, variance in
dollars and in percent, utilisation and a status band (±5% is "within"). Rows are ranked by a
significance score that averages the rank by amount with the rank by percent; tapping a row shows the
agency's whole series; an analyst note can be recorded against an agency and year and is listed in its
own tab.

## How it is put together

FastAPI on Vercel, Postgres (Neon) in production and SQLite in tests from one set of statements, the
variance and ranking maths in a module with no HTTP and no database, server-rendered Arabic RTL pages,
and one middleware layer for the request id, security headers, the error shape and the write budget.
Detail in `docs/ARCHITECTURE.md`; the reasoning in `docs/DECISIONS.md`.

## The hard parts, and what was done about them

**Pairing a budget with the right actual.** Budget for a fiscal year and the actual spending for that
year sit in different reports. Pairing rows by agency and year alone compares a partial budget with a
full expenditure and invents a variance. The extract keeps an agency-year only when the same
appropriation units appear in both reports, which is why 3,316 rows become 321 comparable ones — a
smaller table that does not lie.

**A ranking that keeps both kinds of bad news visible.** The significance score is the average of the two
ranks, so the 663.8 M$ underspend and the 161.9% overspend both surface, and either can be recomputed by
hand from the two columns printed next to it.

**Deriving everything at read time.** Variance, utilisation and status are computed per request, so
changing the ±5% band is a code change in one place and cannot leave a stale column behind. The measured
p95 for the heaviest endpoint is 89.7 ms over 300 requests in the CI load test.

**Notes that keep their author.** Each note is a row with an audit row behind it, so a variance review
survives a handover: who wrote it, when, and under which request.

## Numbers, measured

| Measure | Number | Where it came from |
| --- | --- | --- |
| Tests | 36 (19 unit, 17 end-to-end), 0 failed | pytest results and the e2e log, run 50384584521 |
| Coverage | 73.4% statements, branches, functions and lines | the coverage summary of that run |
| Response time | p95 89.7 ms over 300 requests at concurrency 15, 0 errors | the load test in that run |
| Backup | dump 23,901 bytes, 4 tables compared, 4 matched | the restore drill in that run |
| Data loaded | 321 agency-years, 55 agencies, FY2016–FY2025 | `data/SOURCE.md` and the seed |

## What is deliberately not there

No predictive model and no anomaly detection: the ranking is arithmetic a reviewer can reproduce. No
stored derived columns. No editing of notes — a correction is a second note, which keeps the record
honest. No staging deployment with its own database, and no managed backups on the free tier: the drill
plus a `pg_dump` is the story.

---

# دراسة حالة: انحراف الموازنة — موازنة مقابل فعلي بترتيب عادل

**النسخة الشغالة.** https://nyc-variance.vercel.app · **صفحة الحالة.** https://nyc-variance.vercel.app/status ·
**توثيق الـAPI.** https://nyc-variance.vercel.app/docs · **الكود.** https://github.com/moamen-altanahy/nyc-variance

الأرقام تحت من `status.json` اللي كتبه التشغيل 50384584521 (18 ديسمبر 2026)، وصفحة الحالة بتعرض آخر تشغيل.

## المشكلة

تقارير الموازنة مقابل الفعلي جداول طويلة محدش بيقراها لآخرها. مرتبة بالمبلغ، أكبر سطر بيكسب ووكالة صغيرة
عدّت بنسبة 161.9% بتختفي؛ ومرتبة بالنسبة، كسر تقريب في سطر صغير بيطلع فوق انحراف 663.8 مليون دولار. المراجع
محتاج ترتيب يخلي نوعي المفاجأة فوق، ومكان يكتب فيه سبب حركة السطر عشان اللي بعده ميبدأش من الصفر.

## إيه اللي اتبنى

منصة انحراف على إنفاق مدينة نيويورك: 55 وكالة، 9 سنوات مالية، 321 سطر وكالة-سنة مبنيين من 3,316 سطر منشور
من تقرير Mayor's Management Report. كل سطر فيه الموازنة والفعلي والانحراف بالدولار وبالنسبة ونسبة الاستخدام
وحالة (±5% يعني "داخل الحد"). والترتيب بسكور أهمية بياخد متوسط رتبة المبلغ مع رتبة النسبة؛ والضغط على سطر
بيعرض سلسلة الوكالة كلها؛ والملاحظة التحليلية بتتسجل على وكالة وسنة وبتتعرض في تاب لوحدها.

## إزاي مبني

FastAPI على Vercel، وPostgres (Neon) في الإنتاج وSQLite في الاختبارات من نفس الجمل، وحساب الانحراف والترتيب
في موديول مفيهوش HTTP ولا داتابيز، وصفحات عربي RTL من السيرفر، وطبقة middleware واحدة للـrequest id
وهيدرز الأمان وشكل الخطأ وحد الكتابة. التفاصيل في `docs/ARCHITECTURE.md` والقرارات في `docs/DECISIONS.md`.

## أصعب الحاجات، وإيه اللي اتعمل فيها

**تزويج الموازنة بالفعلي الصح.** موازنة السنة المالية والفعلي بتاعها في تقريرين مختلفين. التزويج بالوكالة
والسنة بس بيقارن موازنة جزئية بمصروف كامل ويخترع انحراف. فالمقص بيسيب سطر الوكالة-سنة بس لما نفس وحدات
الاعتماد تكون في التقريرين، وعشان كده 3,316 سطر بقوا 321 سطر قابل للمقارنة — جدول أصغر بس مش بيكدب.

**ترتيب بيخلي نوعي المشاكل ظاهرين.** سكور الأهمية متوسط الرتبتين، فانحراف 663.8 مليون دولار وتجاوز 161.9%
بيطلعوا الاتنين، وأي حد يقدر يعيد حسابه بالإيد من العمودين اللي جنبه.

**كل حاجة مشتقة وقت القراءة.** الانحراف ونسبة الاستخدام والحالة بتتحسب لكل طلب، فتغيير حد ±5% بقى تعديل في
مكان واحد ومستحيل يسيب عمود قديم. p95 لأتقل endpoint 89.7 مللي ثانية على 300 طلب في اختبار الضغط بتاع الـCI.

**ملاحظات بتحتفظ بكاتبها.** كل ملاحظة سطر وراه سطر تدقيق، فمراجعة الانحراف بتفضل موجودة بعد تسليم الشغل: مين
كتب، وإمتى، وتحت أنهي request.

## الأرقام، مقاسة

| المقياس | الرقم | مصدره |
| --- | --- | --- |
| الاختبارات | 36 (19 unit و17 end-to-end)، صفر فاشل | نتائج pytest وسجل الـe2e، تشغيل 50384584521 |
| التغطية | 73.4% في statements وbranches وfunctions وlines | ملخص التغطية لنفس التشغيل |
| زمن الاستجابة | p95 = 89.7 مللي ثانية على 300 طلب بتزامن 15، صفر أخطاء | اختبار الضغط في نفس التشغيل |
| النسخ الاحتياطي | dump بحجم 23,901 بايت، 4 جداول اتقارنت و4 اتطابقوا | اختبار الاستعادة في نفس التشغيل |
| البيانات المحمّلة | 321 سطر وكالة-سنة، 55 وكالة، FY2016–FY2025 | `data/SOURCE.md` والـseed |

## اللي مش موجود بالقصد

مفيش موديل تنبؤي ولا كشف شذوذ: الترتيب حساب يقدر المراجع يعيده. مفيش أعمدة مشتقة مخزنة. مفيش تعديل
للملاحظات — التصحيح ملاحظة تانية، وده اللي بيخلي السجل أمين. مفيش بيئة staging بقاعدة بيانات خاصة، ولا نسخ
احتياطي مُدار على الاستضافة المجانية: الاختبار مع `pg_dump` هو الحكاية.

---

## The dashboard: capital budget against spend, by borough and by category

**Problem.** The variance analysis answered "which agency line moved", and a company looking at a
portfolio wants the other question: where is the money, how much of it has actually been spent,
and which parts of the programme are behind. That needs a region dimension, a product dimension
and a time dimension the expense series does not carry.

**Solution.** A dashboard at `/dashboard` built on New York City's own capital projects reporting
(62,354 published rows, 60,473 project-period facts after the extract): a radial gauge of spend
against the budget target, KPI tiles, a drill panel by borough and by category, a phase breakdown,
a spend trend across the eleven published reports, and a table that follows the drill. Arabic and
English, right-to-left when Arabic, dark, and animated between views.

**How it is built.** The page ships no data. It calls `/api/dash/*`, which aggregates in Postgres
through the same connection pool as the rest of the app, with the aggregations cached for five
minutes and every figure reproducible from SQL. The star schema behind it is downloadable as CSV
for Power BI Desktop, with a bilingual guide to rebuilding the same pages there.

**What was hard.** Three things. The City publishes roughly every four months, so a fiscal quarter
usually has no report of its own: the app resolves to the latest report on or before the quarter's
end and tells the page, rather than inventing a quarter. The source repeats projects across budget
lines and sometimes repeats a line, so the extract collapses a repeated line to its highest value
before summing the project. And the expense series has no geography at all, which is why the
dashboard reads a second real dataset instead of deriving one.

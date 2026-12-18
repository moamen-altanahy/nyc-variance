# Case study: NYC budget vs actual variance

**Live.** <https://nyc-variance.vercel.app> · **Status.** <https://nyc-variance.vercel.app/status> · **Guided demo.** <https://nyc-variance.vercel.app/demo> ·
**Code.** <https://github.com/moamen-altanahy/nyc-variance>

## The problem

A budget review over 55 agencies and nine fiscal years buries the lines that matter. A spreadsheet shows every line the same size, and the explanation for a variance lives in an email nobody can find next quarter.

## What was built

A variance workbench: budget against actual spending ranked by amount and percentage together, a materiality flag, and a note recorded against a variance so the reason stays with the number. The invariant: the ranking is computed in SQL over the whole register, so the top of the list is always the real top.

## How it is put together

FastAPI on a Vercel Python function, PostgreSQL, one HTML page, CI on GitHub Actions. The detail is in `docs/ARCHITECTURE.md`, and every decision a reader would question is in
`docs/DECISIONS.md`.

## The hard parts, and what was done about them

1. **Ranking that hid the worst line.** Sorting by absolute variance alone buried a small agency that was 40% over. The ranking now combines amount and percentage, and a test asserts the order for a fixture where the two disagree.
2. **A note that could be lost.** Notes were written to a file first, which does not survive a redeploy. They are rows in PostgreSQL now, keyed to the agency, year and account.

## Results, measured

The status page at `https://nyc-variance.vercel.app/status` carries the live figures and the link to the run that produced
them: the test count and the coverage the runner printed, the last CI run, the measured p95 from the
load test, the health check, and the restore drill that compared row counts table by table.

## Seed data

321 budget lines across nine fiscal years, loaded by a seed script; empty-year and malformed-line cases are covered by tests.

## What is deliberately not there

No user accounts on the three analysis apps: the data is a published register, and a login would add
personal data without adding anything a visitor needs. The rate limiter counts per warm serverless
instance, not globally, because a shared store is a dependency the free tier does not provide. There
are no managed database backups: the restore drill in CI plus a `pg_dump` export is the backup story,
and it is written down in `docs/RUNBOOK.md` rather than implied.

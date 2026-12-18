# Case study: NYC budget vs actual variance

**Live.** <https://nyc-variance.vercel.app> · **Status.** <https://nyc-variance.vercel.app/status> ·
**Code.** <https://github.com/moamen-altanahy/nyc-variance>

The problem, the solution, the hard parts and the measured result are filled in from the deployment's
own status page; the numbers below come from the CI run that produced it.

## Results, measured

| Measure | Where it comes from |
| --- | --- |
| tests | `/status` — the pytest run |
| coverage | `/status` — the coverage report |
| p95 response time | `/status` — the load test |
| backup restore | the restore drill in CI, table by table |
| security | rate limits, security headers, audit log — `docs/DECISIONS.md` |

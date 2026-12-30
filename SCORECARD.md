# ColdChain AI — uniqueness scorecard (honest self-assessment)

Scored against typical GitHub cold-chain / IoT-monitoring demos, which are
usually a temperature chart plus a threshold alarm. Synthetic demo data.

| # | Criterion | Max | Score | Evidence |
|---|---|---:|---:|---|
| 1 | Problem specificity (real public-health pain) | 10 | 9 | 2–8 °C vaccine band, doses at risk, fridge capacity |
| 2 | Anomaly discrimination vs naive threshold | 15 | 13 | 4 failure modes separated incl. humidity/door/variance signals |
| 3 | Remaining safe-time physics model | 10 | 8 | Newtonian fit + analytic crossing time, capped horizon |
| 4 | Uncertainty & abstain honesty | 10 | 9 | Sensor-fault abstention, coverage-widened uncertainty |
| 5 | Decision output (triage + transfer routing) | 10 | 9 | Doses×urgency ranking, nearest safe fridge with capacity |
| 6 | Engineering quality (tests, structure, stdlib) | 10 | 9 | 40 tests, 7 modules, zero core dependencies, offline |
| 7 | Demo proof (real-run charts, video, dashboard) | 10 | 8 | 3 PNGs + ~31 s MP4 + 4-language dashboard from real run |
| 8 | Documentation completeness | 10 | 9 | Mermaid, measured table, PowerShell+Linux, limits, roadmap |
| 9 | Novelty vs common portfolio projects | 10 | 7 | Rare niche; individual techniques are established, combination is the value |
| 10 | Honesty / safety framing | 5 | 5 | Synthetic labelled everywhere, not-a-medical-device stated |

**Total: 86 / 100**

Honest deductions: no live sensor ingestion or real dataset validation yet;
risk curve is an uncalibrated heuristic; thermal model ignores vial thermal
mass. Those are roadmap items, not hidden gaps.

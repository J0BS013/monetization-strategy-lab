# Metric dictionary (v1)

All money is source monetary units (SMU). DATE has no invented timezone. Periods
are start inclusive/end exclusive; only verified complete periods support PVM and
comparisons. Zero denominators return unavailable, never zero percent. SQL in dbt
owns business definitions; display rounds only after aggregation.

| Metric | Numerator / denominator and eligibility |
|---|---|
| Recorded payments | signed SUM(actual_amount_paid), all retained parsed rows, including flagged and cancelled |
| Core collections | paid SUM where cancel=0, paid>0, duration>0, list>=0 |
| Positive payment count | count where cancel=0, paid>0, even invalid duration |
| Paying members | distinct msno on positive-payment rows, recomputed at period grain |
| Average payment | positive-payment paid sum / positive-payment count |
| ARPPU collections | positive-payment paid sum / distinct paying members, not overall ARPU |
| Price eligibility | cancel=0, paid>=0, duration>0, list>0 |
| Listed amount | SUM(list) over price-eligible rows |
| Price realization | SUM(paid) / SUM(list), identical price eligibility |
| List-to-paid gap | SUM(list-paid), price eligible, signed; not promotion attribution |
| Apparent discount rate | list-to-paid gap / eligible list, no clipping |
| Discount incidence proxy | below-list eligible row count / eligible row count |
| Normalized paid price | 30 * core paid SUM / core nominal plan-days SUM |
| Auto-renew share | auto=1 row count / known auto-status rows |
| Cancel record share | cancel=1 row count / known cancel-status rows, not churn |
| Renewal/churn proxy | renewed/churned opportunities / matured resolved opportunities; unknown and immature separate |
| Unknown share | unknown / all candidate opportunities; immature shown separately |
| Kaplan–Meier | first reliable observed paid spell after wash-in; expiry+30 event ascertainment, right censor at cutoff; suppress risk<50 |
| Weekly forecast | signed recorded payments, complete Monday–Sunday weeks |
| WAPE / bias | SUM(abs(pred−actual)) / SUM(abs(actual)); SUM(pred−actual) / SUM(abs(actual)) |
| PVM | sequential volume, mix, observed price over matched duration×payment segments; new/exited and non-core close to recorded change |
| Scenario | assumed price×exposure under bounded elasticity/loss; no causal estimate or confidence interval |

Member attributes are snapshots; age/gender excluded from decisioning. Apparent
above-list payments and negative amounts remain visible. Cancellation is not an
observed refund; collections are not GAAP/IFRS revenue, bookings, MRR or ARR.
Actual vs analytical baseline is not performance versus company budget.

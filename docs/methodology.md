# Methodology and estimator limits

Physical-row grain prevents unjustified DISTINCT. Exact normalized tuple hashes
profile duplicates; within-file repeats survive. Any cross-source tuple overlap
blocks dbt. Snapshot maximum-multiplicity collapse is not enabled without evidence
of redundant artifacts; owner semantic resolution is required. Member conflicts
resolve to unknown and cannot fan out financial facts.

Financial periods and eligibility follow metric_dictionary.md. PVM uses fixed
duration buckets and payment code, never paid-price segmentation. Matched segment
Q and shares exclude entrants/exits. Sequential volume -> mix -> price plus
entrants, exits and signed non-core delta closes within 0.01 SMU. Monetary raw,
fact and mart totals reconcile exactly; independent reference SQL uses two-way
EXCEPT ALL. Observed price effects are descriptive and order-dependent.

Forecasts use complete Monday–Sunday weeks without cross-month allocation.
Expanding training starts at 26 weeks, origins four weeks apart, horizon four.
Final four weeks are excluded from model selection. At least three validation
origins required for comparisons; otherwise naive only. Candidates: naive,
trailing four-week average, additive damped Holt. A 2% relative validation WAPE
improvement is required to replace a simpler model, no significance claimed.
Seasonal naive/seasonal fitting and 13-week horizon are deferred. Negative
collections are preserved. Empirical 80/95% intervals use ONLY prior-origin
horizon-specific residuals, omitted below 20 residuals. Holdout does not calibrate
its own intervals. Short samples have no guaranteed future calibration.

Retention is a conservative operational expiry+30-calendar-day proxy. Same-day
conflicts have no arbitrary order; ambiguity or cancellation/shortening makes
affected history unknown. Early valid extensions count against the prior expiry;
exact +30 is included, +31 is outside grace. Consecutive unchanged expiry states
do not create repeated opportunities. Immature opportunities stay censored.
First entries inside 30-day wash-in are treated as potentially left-truncated.
KM uses first reliable paid entry after wash-in; users with ambiguous/cancelled
states are excluded conservatively. This selection can bias survival; no exact
competition labeling, country, service-start ledger or causal claim is made.
statsmodels SurvfuncRight supplies KM and Greenwood SE; pointwise logit
delta-method CI is bounded; output stops below risk set 50. Delayed entry,
demographic stratification, logit and Cox extensions are deferred.

Scenario: p1=p0(1+d), q1=q0(1+d)^e(1-c), C1=p1q1. d in [-.2,.3],
e in [-3,0], c in [0,.15]. Disable c for total-response elasticity. Baseline is
latest selected complete-period core exposure. All other collections excluded.
Break-even c=1-(1+d)^(-1-e), only shown in feasible range. Low/base/high and
heatmap are assumed sensitivity, not estimated confidence intervals. No price
optimization, realized uplift or causal elasticity.

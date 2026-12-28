# Technical decisions and unresolved matters

| Decision | Rationale / rejected alternative | State |
|---|---|---|
| Python 3.12.10; exact direct pins and uv.lock | Installed/resolved compatible host versions; no unverified latest claims | TESTED |
| Bounded Python CSV parser + Polars batches | Strict physical-record accounting and private row quarantine; no whole-table pandas. Lazy native parsing alone cannot preserve rejected source fields as explicitly | TESTED on tiny fixtures; production performance NOT RUN |
| Zstd year/month Parquet; DuckDB 4GB / 4 threads | Single-machine capacity control; no distributed infrastructure | Fixture dbt TESTED |
| DECIMAL(18,2) source / DECIMAL(38,2) sums | Exact financial reconciliation, reject fractional cents rather than silently round | TESTED |
| Preserve within-file tuple multiplicity | Equal values can be distinct transactions | TESTED |
| Stop any cross-source exact overlap | No verified snapshot provenance yet. Maximum-multiplicity collapse deferred pending semantic evidence | BLOCKED on actual overlap |
| Ambiguous states excluded; money preserved | No invented within-day event ordering or cancellation refund | TESTED fixtures |
| Conservative retention exclusions | Unknown/cancel/shortened history and left truncation prevent unsupported churn | TESTED boundaries; official semantics BLOCKED |
| SMU | No verified official currency documentation; never assume USD | OPEN |
| Coverage owner/source-verified | Observed min/max does not prove absent dates are zero | BLOCKED |
| Naive, mean4, additive damped Holt | Predeclared simpler-model preference; no broad tuning | TESTED chronology |
| Intervals omitted under 20 prior residuals/horizon | No fabricated precision; empirical intervals otherwise | TESTED |
| Four-week MVP; no monthly/13-week/seasonal model | Explicit optional/deferred scope; historical weekly series only | DEFERRED |
| First reliable-spell KM, risk>=50 | Avoid unsupported tiny strata and left-truncation claims | TESTED estimator; real estimate BLOCKED |
| Atomic pointer, run-specific DB, exclusive writer | Preserve last good and avoid Windows open-file overwrite | TESTED repeat refresh / injected failure |
| Local private dirs outside sync required | Workspace resides in OneDrive; Git ignore does not prevent synchronization | ENFORCED for real ingest/download |
| Owner confirmed rules and private purpose | Personal acceptance recorded locally; no programmatic terms acceptance | G0 CONFIRMED; credentials ABSENT |
| No public code license yet | Owner approval required before public license; data rights separate | OPEN |
| CI reviewed action major tags | checkout v4, setup-python v5; SPEC permits reviewed version tags; no remote workflow executed | LOCAL ONLY |

Known limitations: safe extraction only allowlisted CSV leaves (not arbitrary nested
archive layouts); pagination beyond 200 files requires inspection; archive chain
attestation remains manual; expensive full-dataset memory/runtime unmeasured.
Profile warning thresholds, member coverage and actual dates cannot be selected
without real data. Label staging/validation remains gated. No sensitive demographic
decisioning, causal estimate, Cox/logit, activity logs or cloud/deployment work.

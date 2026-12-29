# Technical decisions and unresolved matters

| Decision | Rationale / rejected alternative | State |
|---|---|---|
| Python 3.12.10; exact direct pins and uv.lock | Installed/resolved compatible host versions; no unverified latest claims | TESTED |
| Bounded Python CSV parser + Polars batches | Strict physical-record accounting and private row quarantine; no whole-table pandas. Lazy native parsing alone cannot preserve rejected source fields as explicitly | Fixtures and authorized source ingestion PASS |
| Zstd year/month Parquet; bounded DuckDB | Single-machine capacity control; current host serial dbt, one engine thread, 3GB after initial resource failures | Fixture and real dbt PASS |
| DECIMAL(18,2) source / DECIMAL(38,2) sums | Exact financial reconciliation, reject fractional cents rather than silently round | TESTED |
| Preserve within-file tuple multiplicity | Equal values can be distinct transactions | TESTED |
| Stop any cross-source exact overlap | No automatic source precedence. Maximum-multiplicity collapse deferred pending semantic evidence | Real overlap gate PASS; no collapse applied |
| Ambiguous states excluded; money preserved | No invented within-day event ordering or cancellation refund | TESTED fixtures |
| Conservative retention exclusions | Unknown/cancel/shortened history and left truncation prevent unsupported churn; proxy inclusive +30 differs from official strict gap <30 | Boundary fixtures PASS; exact label cutoff unverified |
| SMU with underlying NTD identified | Official documentation confirms NTD; no currency conversion | VERIFIED |
| Coverage owner/source-verified | Official release coverage and observed bounds audited; min/max alone would not prove completeness | VERIFIED privately |
| Naive, mean4, additive damped Holt | Predeclared simpler-model preference; no broad tuning | TESTED chronology |
| Intervals omitted under 20 prior residuals/horizon | No fabricated precision; empirical intervals otherwise | TESTED |
| Four-week MVP; no monthly/13-week/seasonal model | Explicit optional/deferred scope; historical weekly series only | DEFERRED |
| First reliable-spell KM, risk>=50 | Avoid unsupported tiny strata and left-truncation claims | Estimator tests and real output gate PASS |
| Any nonzero profile signal triggers review | First observed profile is disclosed with denominators; no agreed business materiality limit or arbitrary financial deletion | Fixtures and loaded real quality page PASS |
| Exact signed key-multiset balance in deterministic shards | Full-key grouping detects missing/extra multiplicities; hashes partition only. Avoid simultaneous full-dataset EXCEPT states | Negative fixtures at 1/16 partitions and real dbt retry PASS |
| Atomic pointer, run-specific DB, exclusive writer | Preserve last good and avoid Windows open-file overwrite | TESTED repeat refresh / injected failure |
| Local private dirs outside sync required | Workspace resides in OneDrive; Git ignore does not prevent synchronization | ENFORCED for real ingest/download |
| Owner confirmed rules and private purpose | Personal acceptance in official site; authenticated browser downloads; no programmatic terms acceptance | G0 and official downloads VERIFIED |
| No public code license yet | Owner approval required before public license; data rights separate | OPEN |
| CI reviewed action major tags | checkout v4, setup-python v5; SPEC permits reviewed version tags; no remote workflow executed | LOCAL ONLY |

Known limitations: safe extraction handles allowlisted official nested CSV paths,
not arbitrary archive contents; pagination beyond 200 files requires inspection.
Archive provenance and source profiles stay private. Lossless compaction passed
full-row multiset proof, preserving original layouts; deterministic user partitions
bound state windows. Both real executions and financial repeat acceptance passed;
the second resumed failed/skipped nodes with official dbt retry after rechecking
the input/config fingerprint. Original failed evidence and combined node statuses
are retained privately. Live desktop/narrow page checks passed without emitting
restricted screenshots or text.
Label sources are staged, but exact comparison remains NOT RUN pending official
as-of confirmation. No sensitive demographic
decisioning, causal estimate, Cox/logit, activity logs or cloud/deployment work.

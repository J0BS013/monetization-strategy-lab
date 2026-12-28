# Monetization Strategy Lab — Implementation Specification

**Target repository:** `J0BS013/monetization-strategy-lab` (local implementation only)  
**Document:** v1.0 | 2026-12-28 | English  
**Audience:** Codex implementation agent and project owner  
**Purpose:** Educational, reproducible subscription-pricing analytics case study using real KKBox competition data.  
**Status:** Specification, not an implemented system or a report of observed findings.

## 1. Mission and scope

Build a small, trustworthy analytics product that answers: **What drives changes in subscription collections, how reliably can we forecast them, and what pricing/retention actions should we investigate next?** Use transaction-level observations from the WSDM – KKBox's Churn Prediction Challenge as the sole empirical data source. The system must support both technical reproducibility and business decision-making.

The intended audience is a monetization analyst, finance partner, and pricing operations manager. Prioritize definitions, reconciliation, forecasting discipline, explainable drivers, actionable writing, and operational controls over elaborate infrastructure or a leaderboard score.

### Alignment with LinkedIn's Associate Pricing Manager – Data Analytics role

The public job description emphasizes planning and performance-versus-target reporting, forecasting, investigating pricing metrics (including discounting, churn and win/loss), growth hypotheses, automation, and cross-functional requirements. [R1–R2]

| Role responsibility | Project evidence | Boundary |
|---|---|---|
| Planning and performance tracking | Historical weekly/monthly actuals against a frozen forecast baseline; variance bridge | No company targets available; analytical baseline is not budget |
| Pricing metric root-cause analysis | Price realization, plan duration, payment method, price-volume-mix bridge | Observational attribution, not identified causal effects |
| Forecasting | Rolling-origin evaluation, baseline comparison, prediction intervals | Short historical window; not a forward forecast of today's KKBox |
| Growth hypotheses | Scenario sensitivity and decision memo with proposed experiments | Simulated outcomes, no realized uplift |
| Operational improvement | dbt metric contracts, QA gates, runnable refresh, dashboard and BRD | Local educational workflow, not a production deployment |
| Bookings growth and win/loss | Explicit data gap and proposed CRM contract for future work | No bookings, sales opportunities, rejected offers, sales win rate or B2B contract records in source |
| Stakeholder communication | One-page executive memo and metric glossary | No LinkedIn affiliation, internal metrics, or claims of business results |

**Non-goals:** scraping LinkedIn, merging other datasets, fabricated transaction records for analytical output, real-time ingestion, cloud deployment, maximizing competition accuracy, inferring willingness to pay from observed paid prices, implementing a CRM, or recommending actual price changes as proven optimal. No remote repository creation, push, publishing, competition submission, or paid service.

## 2. Evidence, access, and responsible data use (blocking gate)

### 2.1 Source audit

| Item | Status as of specification date |
|---|---|
| Competition identity and official data URL | Confirmed public competition page [R3]; dynamic data tab did not expose readable file listing in research |
| General rules on use and redistribution | Indexed official rules [R4] describe permitted educational/research/competition use and restrict sharing with people who have not agreed to the rules. Full competition-specific terms must be checked by owner before download. |
| Transaction schema | Corroborated by published research and competition implementations [R5–R7]; actual downloaded headers not inspected |
| File names / version coverage | Expected from competition references and implementations [R6–R8]; current authenticated manifest must determine exact archive names, availability and date coverage |
| CLI instructions | Official Kaggle CLI competition command documentation [R9] checked; authenticated execution not performed |
| Credentials/files | No credentials provided, no data downloaded, no row counts or findings verified |
| Currency and exact cancellation/expiration conventions | Must be confirmed from official documentation and data profile. Use source monetary units (SMU) until currency is documented; do not silently assume USD or convert. |

**Gate G0:** The owner must read the current rules, including competition-specific provisions, accept them personally if permitted, and confirm the intended private educational use. Check whether job-seeking demonstrations, public aggregate charts, reports, models and derivative artifacts are allowed before sharing any of them. Do not treat Kaggle hosting as an open-data license. If access or permitted use is uncertain, stop at the code/test-only stage and report the blocker; do not use mirrors, another dataset, or a new synthetic analytical dataset as a substitute. If necessary, ask Kaggle/organizer for permission. The specification is not legal advice.

Default to local private execution. No raw or row-level data, customer identifiers, database files, logs with sample customer rows, model binaries, derived data, generated reports or screenshots containing restricted values in Git, CI artifacts, third-party services, public dashboard, or external AI prompts. Even aggregated outputs stay private until explicit permission is established. Source code may be shareable subject to current terms and owner approval; publication is out of scope. No use of the owner's employer or LinkedIn data.

Only tiny hand-authored, clearly fictional **unit-test fixtures** are allowed, isolated under `tests/fixtures/` and never shown as actual business findings. This is not a synthetic dataset for analysis. All production analytics must use authorized competition files. UI must show "Data not loaded" rather than sample business metrics when unavailable.

### 2.2 Acquisition runbook

1. Open [R3–R4] while signed in to Kaggle. Confirm eligibility, usable rules and educational purpose. Record date, URLs, owner confirmation, and any usage limitations in a local ignored `data/access_record.json` (no credentials or account details).
2. Create API credentials via Kaggle's official account settings; use supported authentication for the pinned CLI version [R9–R10]. Store outside the repository (e.g. user config directory with restrictive permissions or environment variables); never print or commit tokens. No credential solicitation in logs.
3. Run a preflight: check available disk, memory, archive-unpacking utility, CLI version and `--help`. Budget provisionally 20 GB free for transaction/member MVP, reassess against actual archive+uncompressed+Parquet+database+temporary sizes; full log ingest is explicitly deferred.
4. List files before selecting. The following examples use legacy-compatible `-c` syntax; if installed CLI requires positional competition slug, use its documented syntax instead.

```bash
kaggle competitions files -c kkbox-churn-prediction-challenge
# Repeat for each exact authorized filename listed by the CLI:
kaggle competitions download -c kkbox-churn-prediction-challenge -f "<manifest-filename>" -p data/raw
```

5. Select base transactions and authorized supplement, membership file and training labels. Do not download all logs by default. Extract local ZIP/7z layers safely; reject traversal, symlinks, unexpected paths, hash or integrity failures; keep original archives immutable. Do not overwrite an existing archive without checking its hash. Support a manually downloaded official archive or CSV dropped into `data/raw/`, subject to the same access record and validation.
6. On authentication failure, 403, missing competition or file, expired link, insufficient disk, or unavailable data, give a clear remediation and stop. Never bypass sign-in or competition rules.
7. Build manifest: competition slug, exact file name, source URL (no signed query), version if provided, retrieval time UTC, bytes, SHA-256, decompressed file hash, schema signature, row count, min/max business dates, parse rejection totals, coverage notes. Capture CLI and package versions. Never declare a version current from a filename alone.

Expected logical sources (map via manifest; archive extensions may differ):

| Logical source | Expected names | MVP |
|---|---|---|
| Transaction history | transactions.csv (often archived), transactions_v2.csv | Required if available; base required for historical forecast, supplement for later coverage |
| Members | members_v3.csv (verify actual released version) | Required for member slice if authorized; partial matches expected |
| Labels | train.csv, train_v2.csv | Optional independent churn validation, after validating cohort/as-of dates; not the full customer census |
| User activity | user_logs.csv, user_logs_v2.csv | Deferred; ingest only if explicit opt-in and capacity |
| Submission templates | sample_submission*.csv | Not required, never interpreted as labeled outcomes |

Base and v2 are updates, not competing sources to overwrite automatically. Verify overlap and dates, and reconcile before merging. Only currently permitted versions from the original competition are allowed. Do not fetch outdated files from GitHub mirrors.

## 3. Architecture and engineering constraints

Single-machine batch analytics; no distributed services.

```mermaid
flowchart TD
    A[Authorized Kaggle files - private] --> B[Manifest + Polars typed ingestion]
    B --> C[Local partitioned Parquet + rejects]
    C --> D[DuckDB / dbt staging]
    D --> E[dbt dimensions, facts, metric marts]
    E --> F[Python statsmodels / NumPy forecasting and survival]
    E --> G[Read-only Streamlit dashboard]
    F --> G
    F --> H[Private executive memo]
    E --> H
    I[Quality gates + reconciliation] --> D
    I --> E
    I --> F
```

- Python 3.11 or 3.12, choose one tested version; pin a mutually compatible set of `duckdb`, `dbt-core`, `dbt-duckdb`, `polars`, `pyarrow`, `numpy`, `pandas`, `statsmodels`, `streamlit`, `plotly`, `pytest`, `ruff`, Kaggle CLI and optional `py7zr`. Use lockfile and reproduce with frozen dependency installs. Validate installed versions, not imagined latest releases.
- Polars lazy/scanning or bounded batches for CSV validation/conversion. Parquet compressed with Zstd, partition transactions by year/month (avoid high-cardinality partitions), members optionally one/multiple size-bounded parquet files. Keep raw archives immutable. Do not load all rows into pandas; pandas only for aggregated/model-ready frames.
- DuckDB stores dbt models locally. Specify `threads`, `memory_limit`, `temp_directory` and absolute local data root via config; defaults configurable (e.g. 4 threads, 4 GB RAM limit subject to host resources). Use exact fixed-point decimals for monetary aggregation. Store dates as DATE; no guessed timezone for dates already recorded without time. Use UTC for run timestamps.
- dbt owns SQL definitions, transformations, tests, model lineage and docs. Python owns ingestion, orchestration, statistical estimators and output validation, not duplicated financial business logic.
- Streamlit queries stable marts using read-only DuckDB connections and caches by run ID plus filters. No account/customer drilldown, network calls, writebacks or user-entered arbitrary SQL.
- Single writer; build into a private run-specific staging directory then atomically promote successful run manifest/database pointer. A failed run preserves last good run and reports its age. Do not overwrite an open database on platforms that forbid it.
- Reproducibility: explicit `as_of_date`, `coverage_start`, `coverage_end`, `run_id`, input hashes, config hash, package lock hash, git commit if local, random seed. No dependency on wall-clock today for historical calculations. Re-running identical input/config produces identical metric results.

## 4. Repository structure and CLI contract

```text
monetization-strategy-lab/
  SPEC.md
  README.md
  DATA_USAGE.md
  pyproject.toml
  uv.lock (or equivalent tested lock)
  .gitignore
  .env.example
  Makefile
  config/
    default.yml
    source_contracts.yml
  src/monetization/
    cli.py
    acquire.py
    ingest.py
    contracts.py
    reconcile.py
    forecast.py
    survival.py
    scenario.py
    memo.py
  warehouse/
    dbt_project.yml
    profiles.yml.example
    models/
      sources.yml
      staging/
      intermediate/
      dimensions/
      facts/
      marts/
    tests/
  app/
    Home.py
    pages/
  tests/
    unit/
    integration/
    fixtures/
  docs/
    business_requirements.md
    metric_dictionary.md
    data_dictionary.md
    methodology.md
    decision_log.md
    sources.md
    runbook.md
    executive_memo_template.md
  .github/workflows/ci.yml
  data/                       # ignored; raw/, parquet/, rejects/, manifests/
  artifacts/                  # ignored; database, models, reports, charts
```

Implement a CLI with these stable invocations (document exact parameters):

```bash
uv sync --frozen
uv run python -m monetization.cli preflight
uv run python -m monetization.cli acquire --manifest-only
uv run python -m monetization.cli acquire --confirm-access
uv run python -m monetization.cli ingest
uv run python -m monetization.cli build --as-of YYYY-MM-DD
uv run python -m monetization.cli reconcile
uv run python -m monetization.cli forecast
uv run python -m monetization.cli retention
uv run python -m monetization.cli memo
uv run python -m monetization.cli refresh --as-of YYYY-MM-DD
uv run streamlit run app/Home.py --server.address 127.0.0.1
uv run pytest -q
uv run ruff check .
```

Use explicit date placeholders in docs with examples derived only from verified coverage. `refresh` executes ingest/check -> dbt build -> reconciliation -> models -> memo; never automatically downloads or shares data. `acquire --manifest-only` lists authorized files, not raw data. `--confirm-access` references the local access record; does not accept legal terms programmatically. For Windows users document PowerShell-equivalent commands; Make targets are convenience, not mandatory. All commands return meaningful exit codes. Implement logging without sensitive records and a run summary with row counts and QA decisions stored privately.

## 5. Data contracts

Expected schemas, to be confirmed against authenticated files. Do not invent missing fields.

| Source | Column | Type / interpretation |
|---|---|---|
| Transactions | msno | String, opaque user key, not a numeric ID |
| | payment_method_id | Nullable integer/category code |
| | payment_plan_days | Integer nominal duration; zero/negative invalid for normalization, not automatically dropped from financial totals |
| | plan_list_price | Decimal, listed amount in SMU |
| | actual_amount_paid | Decimal, recorded paid amount in SMU; not recognized revenue |
| | is_auto_renew | Boolean coded 0/1, unknown explicitly separate |
| | transaction_date | DATE, expected YYYYMMDD |
| | membership_expire_date | DATE, expected YYYYMMDD; expiration snapshot, not guaranteed service start/end ledger |
| | is_cancel | Boolean 0/1; does not guarantee refund or its size |
| Members | msno | String, candidate user key |
| | city | Categorical code, no unverified city-name mapping |
| | bd | Reported age; sentinel/outlier/null handling, exclude from MVP decisioning |
| | gender | Nullable categorical, exclude from pricing decisioning |
| | registered_via | Categorical acquisition code |
| | registration_init_time | DATE, YYYYMMDD; not necessarily first paid conversion |
| Training labels | msno, is_churn | String, 0/1; key includes label cohort/version |
| User logs (future) | msno, date | User-day key candidate |
| | num_25, num_50, num_75, num_985, num_100, num_unq | Integer counts, source definitions to confirm |
| | total_secs | Numeric seconds |

Optional unexpected columns must be profiled and documented, not silently relied upon. Missing required columns fail ingestion. Positive monetary amounts without known membership terms still enter raw amount reconciliation. Preserve null vs zero. Reject malformed identifiers and unparseable required dates or monetary values into private quarantine with reason, row hash and source version; never coerce bad monetary values to zero. Keep suspicious but parseable records with flags, including negative paid/list price, unusual durations, earlier expiration/registration inconsistency, same-day conflicting states, canceled records, zero amounts and above-list payments. Distinguish invalid financial fields from ambiguous subscription states. Do not infer actual refunds from cancellation flags.

### 5.1 Duplicate and tie handling

No source transaction ID is assumed. Bronze grain is one physical row with file hash + row ordinal. Full normalized tuple hash flags exact duplicates. Profile within-file duplicates and cross-version overlaps. Preserve within-file repeats unless provenance establishes duplicate artifacts; equal values can be distinct transactions. For overlapping snapshots, compare multiplicities by exact tuple, dates and file version; only collapse verified redundant copies, preserving maximum multiplicity when proven overlapping snapshots. Otherwise stop and resolve. Record excluded rows/counts/amounts explicitly, not silent DISTINCT.

Same-day conflicting expiration/cancel states cannot be reliably ordered without time or IDs. Apply documented deterministic precedence only if competition guidance validates it; otherwise flag the user-day as ambiguous and exclude from subscription state/renewal calculations while preserving financial records in reconciliation. A stable technical hash tie-break is not business event ordering. Maintain sensitivity bounds for unresolved rows.

### 5.2 Modeling grain and relationships

| dbt model | Grain | Core fields / purpose |
|---|---|---|
| stg_transactions | one accepted physical row | bronze key, typed attributes, quality flags, source |
| stg_members | one accepted source row | typed attributes |
| stg_labels | one user × label cohort | target, version, cohort_as_of verified |
| int_transaction_canonical | one retained financial record | canonical key, duplicate rationale, quality segmentation |
| dim_member | one user | source match flag; conflicting duplicate records resolve to unknown, no arbitrary overwrite |
| dim_plan | one observed tuple of plan duration × list price | deterministic plan_key, duration and list price; not product SKU or tier |
| dim_date | one calendar date | week start (Monday), month start, full-period flags |
| fct_payment | one retained canonical record | paid/list amounts, inclusive totals and eligibility flags |
| int_user_state_day | one user × observed transaction day | expiration state after event, reliability, prior known expiration |
| fct_subscription_spell | one observable continuous subscription episode | start proxy, last known expiry, gap, censor reason, event time |
| fct_renewal_opportunity | one user × validated expiry decision | expiry, maturity, renewed/churned/unknown, baseline attributes |
| mart_daily_collections | one date | totals, record counts, paid counts, distinct payers |
| mart_monthly_kpis | one calendar month | payment, pricing, subscriber/renewal measures; denominators |
| mart_pricing_segment | one month × eligible segment tuple | quantities, paid/list totals, normalization totals |
| mart_pvm | period pair × segment × component | price, volume, mix, entry/exit, non-eligible adjustment |
| mart_retention_cohort | cohort × age/index | eligible population, observed/censored counts, retention |
| mart_forecast | cutoff × target period × model × horizon | prediction, actual if observable, lower/upper, fold metrics |
| mart_forecast_evaluation | model × horizon × evaluation | WAPE, MAE, bias, interval coverage, N |
| mart_survival_curve | stratum × duration | risk set, events, censored, survival, CI |
| qa_reconciliation | run × source/period/check | source vs target values, delta, status |

Model relationships tested (one-to-many). Use left joins for unmatched members, explicit unknown bucket, no financial loss from metadata joins. Use exclusive periods with start inclusive, end exclusive. Partial first/last periods must be labeled and excluded from like-for-like comparisons where required. A date with no records is zero only inside proven complete source coverage; otherwise missing. Date dimensions must not imply coverage.

## 6. Metric business requirements and definitions

Keep actual, estimated, target/baseline, and scenario values visibly distinct. Store numerator, denominator, eligibility counts, period, unit, and version in dictionary. Null on denominator zero; no averages of ratios. Display rounded amounts only after calculations. Use raw SMU until documented currency. Do not label collections as GAAP/IFRS revenue, bookings, ARR, MRR, LTV, margin or invoiced value.

| Metric | Formula / scope |
|---|---|
| Recorded payments (all) | SUM(actual_amount_paid) across retained parsed monetary rows, signed; includes flagged/canceled rows separately |
| Core paid collections | SUM(actual_amount_paid) on non-cancel positive paid rows with usable duration and nonnegative list price; not necessarily net cash |
| Positive payment count | Count non-cancel rows with paid > 0 (regardless of duration validity); not orders if source semantics cannot support it |
| Unique paying members | COUNT DISTINCT msno in eligible positive payment rows in period |
| Average payment | SUM(positive non-cancel payments)/positive payment count |
| ARPPU (collections) | SUM(positive non-cancel payments)/distinct paying members; not overall ARPU |
| Listed amount, eligible | SUM(list_price), non-cancel, positive list, paid >= 0 and duration > 0 |
| Price realization | SUM(paid)/SUM(list), same eligible rows; may exceed 100% |
| List-to-paid gap | SUM(list - paid), eligible; negative allowed, not proof of discounts |
| Apparent discount rate | SUM(list - paid)/SUM(list), same eligible rows; report above-list separately; no clipping hidden |
| Discount incidence proxy | count(paid < list)/eligible count, include zero paid; not coupon attribution |
| 30-day normalized paid price | 30 × SUM(paid)/SUM(nominal plan days), core paid rows; list equivalent calculated on same rows |
| Auto-renew share | count(auto=1)/count(known auto status), explicitly row- or user-state-based; report denominator |
| Cancel record share | count(cancel=1)/count(known cancel status); not churn |
| Observable active members | distinct reliable user states on snapshot date with known valid coverage; only after state QA; incomplete history caveat |
| Collections MoM / YoY | actual comparable-period change divided by prior actual; null if undefined; no annualizing incomplete dates |
| Renewal rate | validated renewed opportunities / matured resolved opportunities |
| Operational churn rate | validated churned opportunities / matured resolved opportunities; complement renewal only within same eligible denominator |
| Unknown renewal share | unknown/eligible candidate opportunities, with immature separated |
| Active-subscriber-month collections (optional) | collections / reliable average active members; label proxy, not ARPU for entire actual subscriber base |

No MRR/ARR as headline. Optional run-rate equivalent only for reliable active states, based on last eligible paid price normalized by nominal duration, labeled operational proxy not contractual recurring revenue; defer if period state coverage is inadequate. No revenue recognition or refund accounting without billing ledger. No inferred country/city name, protected demographic pricing, or using reported age/gender to set individual prices.

### 6.1 Price-volume-mix (PVM), exact bridge

Use core paid collections with a common eligibility definition in both complete periods. Unit of exposure is **nominal paid plan-days / 30**, not subscriber count or actual service days. Group MVP by duration bucket and payment method (explicit UNKNOWN), optionally auto-renew category; do not group by the paid price you are trying to explain. Freeze buckets and mappings. Let q_it = sum nominal days / 30, p_it = sum paid / q_it, Q_t = sum q_it, s_it = q_it / Q_t. Work with matched segments present in both periods; Q and s refer only to matched segments.

Sequential decomposition, comparing t0 to t1:
- Volume = (Q1 - Q0) × sum(s_i0 × p_i0)
- Mix = Q1 × sum((s_i1 - s_i0) × p_i0)
- Price = Q1 × sum(s_i1 × (p_i1 - p_i0))
- New segment = +sum paid in t1-only segments; exited = -sum paid in t0-only segments.
- Non-core bridge = (all recorded payments - core paid collections)_1 minus same in period 0.

These components exactly reconcile to change in all recorded payments before floating-point display rounding. If no matched exposure exists, matched effects zero, all changes entry/exit. Interpret order dependence explicitly; price is change in observed unit collections, not causal impact or pure list price; mix includes composition. Show list-to-paid gap diagnostic separately, not a second additive component. Unit tests: identical baseline, pure price, pure volume, pure mix, entry/exit, zero exposure, non-core adjustment, reverse sign not assumed for each component, total bridge closure. Implement Decimal where possible; numeric tolerance <= 0.01 SMU for derived bridge, exact equality for raw financial sums.

### 6.2 Performance vs plan

There are no business targets in source. Show actual vs a frozen no-leakage model/baseline forecast made before target period, labeled "analytical baseline", with absolute and percentage variance and driver decomposition of actual vs prior actual. Do not claim PVM explains forecast error unless a corresponding segment forecast exists. Optional owner-specified target may be scenario input, not a company target.

## 7. Forecasting (required)

**Target:** weekly signed recorded payments; monthly summary from daily/weekly coverage must avoid allocating weeks across months arbitrarily. Use separate monthly models for monthly forecasts if enough complete months; otherwise weekly only. Report positive/non-core amounts as diagnostics. Source dates historical. Forecast 4 weekly steps and optionally 13 weeks (quarter proxy), and do not extrapolate to current year. Use complete Monday–Sunday weeks, explicit missing dates, no forward-fill missing source periods.

- Model candidates: naive last observation; seasonal naive at lag 52 only with adequate history for both training and evaluation; trailing four-week mean; statsmodels ETS/Holt with damped trend and additive errors if stable; simple SARIMAX optional if time remains. No complex tuning. Reject unsupported seasonal model rather than forcing short series. Do not truncate genuine negative target values.
- Deterministic expanding-window rolling-origin evaluation: initial training at least 26 complete weeks; if full year seasonality used, require at least two complete cycles for seasonal estimation and adequate subsequent evaluation. Origins spaced by 4 weeks; test horizons 1–4 and separately 13 if possible; require >=3 eligible origins for model comparison; otherwise show insufficient history and baseline only. Hold final complete four weeks out for untouched final evaluation; avoid hyperparameter tuning on it. Fit transforms, outlier treatment and intervals using training/validation only at each cutoff. Document origin dates and exact fold counts.
- Compare MAE (SMU), WAPE = sum abs(error)/sum abs(actual), signed bias = sum(pred-actual)/sum abs(actual), and interval coverage. Also report horizon-specific values and sample counts. No MAPE at zeros. Use WAPE primary with MAE and bias as guardrails. Prefer simpler baseline if improvement is not material (predeclare 2% relative WAPE criterion; do not claim significance). No guarantee of outperforming baseline.
- Intervals: model-native forecast distribution when available and validated; otherwise empirical horizon-specific residual quantiles from prior eligible rolling forecasts only, label nominal 80%/95%. If fewer than 20 residuals per horizon, flag weak calibration, use a stated exploratory interval or omit rather than pretend precision. Use fixed seeds if bootstrap; account for correlated time errors with blocks if bootstrap used. Report realized coverage, no calibrated guarantee. No using holdout residuals to form holdout interval.
- Persist forecasts at each historical cutoff and final as-of forecast with target dates, model/version, training range, actual availability, bounds, model choice, and failures. Never present future values as actual. No extrapolation from partial dataset.
- Acceptance: future mutations do not change earlier forecasts, baselines always present if eligible, chronological split assertions, aligned actuals and predictions, finite valid outputs or explicit suppression, comparison table and forecast chart with uncertainty.

## 8. Renewals, churn and survival (required)

Competition churn is broadly based on failure to continue a valid subscription within a 30-day grace period after expiry [R5, R7]. Verify official labeling rules and examples before claiming exact reproduction. Competition labels are target cohorts, not monthly population rates. Use label version and confirmed prediction cutoff; never use labels from submission templates. Keep separately named **operational renewal/churn proxy** until exact agreement established.

### 8.1 As-of state and opportunity construction

1. Process reliable user-day states ordered by transaction date up to cutoff. Expiration is the last valid known state, not unconditional max across cancellations. No time order implied within day. Record resolution and missing history.
2. Define subscription spell as observable sequence of valid entitlement states, with renewals extending coverage and expired gaps >30 days breaking spells. A positive paid transaction alone is not renewal; require non-cancel valid entitlement extension. Early renewals should extend an existing spell, not yield double-counting. Treat free valid extension separately; verify data conventions.
3. For each meaningful prior expiry known before/as of decision date, find valid extension that preserves/renews service by expiry + 30 calendar days. If latest reliable prior expiry was superseded before it became a renewal decision, count the replacement as an early observed renewal only once at that opportunity, rather than adding fictitious repeated deadlines. Document boundary inclusivity; operational default dates inclusive through expiry +30. Track cancel/shortening, zero-day records and ambiguous ties explicitly; no automatic churn event from cancel. Build examples/fixtures for early extension, renewal exactly at +30, +31, canceled state, back-to-back plans, same-day conflicts, missing beginning and end.
4. Maturity: expiry +30 <= verified complete observation cutoff. At maturity: renewed if valid extension known, churn if no valid extension and history reliable, unknown if unresolved conflicting state or incomplete source coverage. Before maturity: right-censored/immature, not negative. Retain all counts and reasons; report sensitivity to unknown inclusion. Repeated opportunities can occur; denominator is opportunities, report unique users too.
5. Cohorts: first observed reliable paid entry month (not acquired month) and expiry month. Cohort retention by completed follow-up window; avoid comparing partially observed late cohorts. Distinguish transaction repeat rate and service retention.
6. Validate operational rule against authorized train/train_v2 labels for matched cohorts after confirming time windows; report coverage and confusion matrix, disagreements and unknowns. Do not optimize proxy to match label using future features. If official rules unavailable, label validation unavailable and maintain explicit proxy.

### 8.2 Survival and observational association

MVP Kaplan–Meier via statsmodels `SurvfuncRight` (verify API in pinned version). Use time from first **reliable observed spell start proxy**, preferably after a clean 30-day wash-in, to confirmed expiry+grace churn event (time of ascertainment) or end of observation (right-censor). Exclude ambiguous left-truncated spells or use delayed-entry methods only if justified and supported. Do not treat registration date as paid start. Document selection bias and censoring assumptions. Show risk table, events, censored, confidence intervals and horizon rates; minimum risk set 50 before comparing/displaying segment curves; suppress unsupported strata. Stratify using baseline auto-renew/payment duration/apparent price gap, frozen at spell entry; avoid immortal-time bias from later attributes. One first reliable spell per user for MVP. Compare no causal effect.

Optional if time: statsmodels logit for renewal on pre-expiry covariates (duration, list price gap, auto-renew, tenure proxy, payment method, calendar cohort). Chronological split with maturation embargo of 30 days; obtain features as they were known before outcome; omit member snapshot fields that cannot be dated at cutoff. Report calibration/Brier score, out-of-time discrimination, uncertainty, sample size, missingness, and association, not price elasticity. Use user-clustered standard errors when repeated user opportunities included, or first opportunity per user. No sensitive personalization, no feature from future transactions, no price recommendations framed as causal. Cox PH extension only after verifying proportional hazard assumptions and censoring; defer rather than fabricate.

## 9. Pricing scenario simulator (required)

Present a counterfactual **assumption-driven sensitivity tool**, not an optimized recommendation or causal estimate. Observed transaction prices include selection, product duration, promotions and payment channel effects; no randomized offers nor non-buyers to identify demand elasticity. Optional observed price relationships must remain descriptive.

Baseline: core paid exposure q0 = SUM(plan_days)/30 and average paid p0 = core paid/q0 on last complete period or selected reliable segment. Use consistent units and period. Inputs:
- Price shock delta in [-20%, +30%], default 0.
- Demand elasticity e in [-3, 0], default -1 only as illustrative assumption; show grid and break-even.
- Independent extra retention/exposure loss c in [0, 15%], default 0; disable if elasticity already represents total retention response (avoid double-counting).
- Optional scenario horizon and eligible segment with fixed composition. No individual prices.
- Uncertainty: explicit low/base/high assumptions; optionally seeded Monte Carlo drawing user-specified bounded triangular parameters with documented dependence assumption. These are sensitivity ranges, not statistically estimated confidence intervals.

Model: p1 = p0 × (1+delta); q1 = q0 × (1+delta)^e × (1-c); C1 = p1 × q1; difference C1-C0. Unaffected core/non-core collections held constant only if explicitly selected and shown; expose scope. Demand units are normalized purchased plan duration, not necessarily users. If q0=0 or input invalid, suppress output. Compute break-even additional loss = 1 - (1+delta)^(-1-e), show only if within feasible range, otherwise label no feasible nonnegative loss. At delta=0,c=0 output baseline exactly; e=-1,c=0 unchanged collections for any valid delta.

Show baseline/simulated values, waterfall, heatmap of price vs elasticity, break-even marker, assumptions, downside range, and a suggested validation experiment. Example design: randomized eligible renewal offers or controlled pricing test, pre-specified primary collections per eligible offer/user and retention guardrails, sample-size planning from genuine variance, eligibility and ethics review; require offer exposures and non-conversions not available in dataset. No fake test result, no actual uplift, no commercial deployment.

## 10. Streamlit dashboard — acceptance UX

Professional English interface, consistent terminology, readable axes, period labels, units and sources, restrained palette, accessible contrast. Pages:
1. **Executive Overview:** recorded payments, core collections, paying members, price realization, churn proxy with maturity, trends and forecast-vs-actual; show coverage and metric definitions.
2. **Pricing Intelligence:** duration/payment method slices, list vs paid, apparent gap distribution, above-list/zero cases, PVM waterfall and bridge reconciliation.
3. **Retention:** expiry cohorts, maturity and unknown counts, Kaplan–Meier plus risk sets. Never label incomplete cohorts as full.
4. **Forecasting:** rolling-origin errors, baseline vs selected model, final historical forecast and intervals; clearly distinguish forecast dates and actuals.
5. **Scenario Lab:** controls and sensitivity charts defined above.
6. **Decision Brief & Quality:** latest memo, source versions, limitations, quality status, freshness, metric glossary/source links.

Global filters: complete date range, duration bucket, payment method, auto-renew, optional registered-via if coverage permits. Only supported metrics respond to filters; global forecast and PVM must say when fixed to scope. Filters propagate via explicit parameters, no injection. Suppress or explain unsupported/empty/low-count cases. Show local/private notice and clear no-data state. No downloads of data from UI by default. Auto-reload successful run ID, don't expose private file paths or IDs. Bind localhost. Manual smoke test every page on desktop/narrow screen.

## 11. Quality, reconciliation, tests and operational governance

### 11.1 Required gate suite

- File manifest integrity, schema diff, typed parsing, source row counts; report parse rejects and booked monetary values that cannot be parsed separately. Never claim full reconciliation when an amount is unparseable.
- For each source: physical raw rows = accepted parser rows + rejects. Across versions: accepted rows = canonical retained rows + explicitly excluded redundant rows; preserve separate treatment of financial vs subscription-state exclusions.
- Sum parsed raw amounts = retained canonical amount + explicitly excluded known duplicate amounts + parse-rejected rows with readable amounts (avoid double counting by defining disjoint partitions). Unreadable monetary values produce incomplete reconciliation and block financial sign-off.
- Compare raw/canonical/fact/mart daily and monthly by exact decimal SUM and count, with left joins or full outer joins to catch dates missing on either side. All finance mart totals must reconcile to chosen eligibility predicates; total across segment splits equals all or core total appropriate to slice. Unknown metadata bucket included.
- Member join does not multiply or drop retained facts; key uniqueness/relationships. Date completeness, invalid dates, null flags, nonnegative required quantities, no silent outliers. Distinct payer aggregates recomputed at period grain (do not sum daily distincts).
- Bidirectional EXCEPT ALL (or equivalent multiset comparison) between independent reference SQL and dbt outputs for key metrics by complete period; report differing row count and values locally. Use exact monetary reconciliation, 0.01 SMU tolerance for floating PVM only.
- Renewals: unique opportunity key; resolved + unknown + immature = candidate count; no outcome after cutoff, no negative duration, risk counts logically consistent, churn+renewal=1 among resolved if denominator positive.
- Forecast leakage checks, fold boundaries and interval ordering/finite values. Scenario monotonic sanity tests and reproducibility.
- Establish profile-based warnings for unmatched members, ambiguous state, odd durations, above-list and cancel share. Record thresholds with rationale after inspecting data, not arbitrary deletion. Any unresolved material issue results in visible affected-metric unavailable status. Critical schema/reconciliation/leakage failure blocks publication to local dashboard as latest run.

### 11.2 Tests and CI

Use pytest for parser, hashing, duplicate examples, date boundaries, metric formulas, PVM and scenario, survival event/censor logic, and forecasting splits. Use dbt generic and singular tests for mapping, keys, accepted values, relationships, financial reconciliation and cohort integrity. Integration fixture: tiny authored financial/state cases explicitly marked test-only. Fixture run stays in a temporary directory with no overlap with real data. Add negative tests proving schema drift, double-counted overlap, fanout, missing dates, and future leakage fail.

GitHub Actions workflow (write locally only): on push/pull_request once owner publishes code; least privilege `contents: read`, fixed Python and pinned action revisions or reviewed version tags, locked dependencies, ruff, pytest, fixture-only dbt build, dependency install and minimal app import/smoke. No Kaggle secrets, no real download, no data cache/uploads, no private logs, no generated model/derived outputs as artifacts. Do not deploy or call external analytics. Local real-data test report ignored. Check git status and staged filenames for restricted assets; ignore data/, artifacts/, *.duckdb*, *.parquet, *.7z, *.zip, credentials, .env, dbt target/logs and generated docs containing results. Allow only explicit fixture files as needed. If owner later asks to share, audit Git history, outputs and rights; ignore rules alone do not remove previously committed data.

## 12. Documentation and executive communication

README in English: problem, role alignment, screenshot-free architecture, source/terms, setup including credential/access gate, exact commands, metric definitions, reproducibility, tests, limitations, and known gaps. No fake badges, results, runtime, dataset size, benchmark or financial outcome. Include evidence after actual successful runs only and keep restricted outputs private. Document license for original code separately from data terms, with owner approval before applying a public license.

BRD: stakeholder, decision/problem, in-scope/unsupported metrics, freshness expectation (batch on-demand), data inputs, metric contracts, QA sign-off, UX and privacy requirements, change-request process. Decision log: choices on duplicates, cancellation, state ties, periods, model choice, data rights, plus rejected alternatives. Include data dictionary, methodology, source citations and reproducible runbook.

Executive memo (private generated markdown, <= 2 pages, English):
- decision requested, date/coverage/run ID; one-line business takeaway, only if observations support it;
- 3 evidence-backed findings with actual denominators, units, period, analytical baseline and uncertainty;
- PVM and retention interpretation with unknowns and alternate explanations;
- forecast model vs baseline and performance limitations;
- 1–2 prioritized hypotheses and experiment proposal, decision owner and guardrails; no causal assertions;
- actionable quality caveats and unsupported B2B bookings/win-loss; propose CRM opportunity ID, stage timestamps, offer/list/net contract values, currency, term, outcomes, quote exposure, renewal link, and policy metadata as future requirements, not as invented fields.
Until real analysis passes gates, generate template with explicit NOT RUN / unavailable placeholders, not example conclusions. All actual numbers trace to marts/model run. No claims about LinkedIn internal operations. For interview prep, explain trade-offs and the role relevance; do not imply this was an employer project.

## 13. 18-hour MVP implementation plan

Estimate is hands-on engineering time excluding credentials/rules approval, large downloads, dependency troubleshooting and unusually expensive runs. Do not fake completion to meet deadline. Prioritize correctness; optional modules may be deferred.

| Phase | Hours | Deliverable / exit |
|---|---:|---|
| 1. Preflight, permissions, schema and ingest | 2.0 | G0, immutable manifests, source profile, typed Parquet |
| 2. Data model + dbt | 3.0 | canonical facts, dimensions, state candidates, tests |
| 3. Pricing, collections and PVM | 3.0 | metric dictionary, exact reconciliation, drivers |
| 4. Forecasting + retention/survival | 3.5 | naive + one model, rolling folds, churn proxy and KM; no forced exact label replication |
| 5. Scenario simulator | 1.5 | assumption grid, break-even and tests |
| 6. Dashboard | 2.5 | six focused pages with minimal visual polish, data-unavailable states |
| 7. QA, CI, docs and memo | 2.5 | fixture CI, local real-data QA if authorized, reproducible docs, memo |
| **Total** | **18.0** | End-to-end local MVP |

Defer full user logs, incremental partition rebuild, richer SARIMAX/causal inference, Cox/logit refinements, advanced forecast tuning and any deployment. If data access blocked, finish code contracts and fixture tests, mark real-data acceptance pending; stop before generating actual insights. If subscription state remains ambiguous, deliver financial analytics with retention pages explicitly gated; do not substitute a label or fake result.

## 14. Definition of done / Codex execution protocol

1. Start by reading this specification and any local AGENTS.md. Check existing directory; do not overwrite user work, create remote repos, push, publish, or send data to outside services.
2. Write a concise implementation plan and progress checklist in local docs; implement in dependency order; record deviations, package pins, and gates. Ask user only for G0/credentials/semantic blockers; never request raw token in chat. Stop acquisition if unavailable.
3. Required code milestone: dependency lock, runnable CLI, schema parser, dbt models and tests, forecast and survival logic, simulator, dashboard and README, fixture-only CI config. Run all tests; record actual command/exit summaries. Distinguish code milestone from authorized real-data milestone.
4. Required real-data milestone: authorized official file manifest and confirmed schema; actual covered date ranges; dbt build; exact financial reconciliation; coverage/maturity flags; rolling forecast results or supported insufficiency; survival estimates or gated insufficiency; private memo grounded in results. No actual data required for CI.
5. Run refresh twice using same real input/config where feasible; confirm financially identical outputs and correct last-good behavior on injected failure in fixtures. Record observed runtime/memory only if measured. Verify Streamlit renders each page and no data exposed on missing-data branch.
6. Final delivery: local file tree, setup/run commands, test counts and actual results, data access/QA status, limitations, deviations, outstanding decisions, next steps. Mark each acceptance criterion PASS / FAIL / BLOCKED / NOT RUN with evidence path. No fabricated success, no public publication.

### Acceptance matrix

| ID | Criterion | Evidence |
|---|---|---|
| A01 | G0 verified before accessing data | private access record |
| A02 | only permitted competition inputs; fixture isolated | manifest + CI test |
| A03 | deterministic schema, parse/reject and duplicate audit | private profile + pytest |
| A04 | no fanout, canonical/fact/mart amounts reconcile | dbt test + bidirectional reconciliation |
| A05 | metrics definitions, denominators, SMU labels, missingness | glossary + mart checks |
| A06 | PVM exact closure including non-core and new/exited | singular test + scenario fixtures |
| A07 | rolling-origin no leakage, baseline and holdout metrics | forecast evaluation + test |
| A08 | censor/expiry maturity logic and survival risk sets | tests + retention validation |
| A09 | simulator neutral case/break-even, uncertainty clearly assumed | pytest + UI smoke |
| A10 | six pages, no-data behavior, no unauthorized export | smoke report |
| A11 | memo only verified results, explicit gaps | private memo or NOT RUN template |
| A12 | frozen setup, CI fixture-only and no restricted tracked files | lock + CI config + git audit |
| A13 | code/private output separation; no repo creation or push | local status + delivery report |

## 15. References and verification notes

- **R1** LinkedIn public job posting, Associate Pricing Manager – Data Analytics: https://br.linkedin.com/jobs/view/associate-pricing-manager-%E2%80%93-data-analytics-at-linkedin-4503255303 — public indexed role; live full page not retrievable during specification research.
- **R2** Corroborating role summary: https://dataroles.co/jobs/linkedin-associate-pricing-manager-data-analytics-sao-paulo-a1bb83ad879b15da — responsibilities cross-check; secondary source.
- **R3** Official competition and data page: https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data — primary source for live data listing; authenticated manifest not inspected.
- **R4** Official competition rules: https://www.kaggle.com/c/kkbox-churn-prediction-challenge/rules — indexed general clauses 7/8; recheck all specific rules in signed-in session before acquisition and any disclosure.
- **R5** Academic schema/churn cross-check: https://arno.uvt.nl/show.cgi?fid=157849 — supplementary, not authoritative file manifest.
- **R6** Competition implementation schema cross-check: https://github.com/masha223/zyao-Kaggle-kkbox-churn-prediction-top5-percentage — reference only; never download data from this repository.
- **R7** pycox KKBox survival implementation: https://github.com/havakv/pycox/blob/master/pycox/datasets/from_kkbox.py — reference for censoring/expiry concepts, not an alternate data source.
- **R8** Competition discussion on released versions: https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/discussion/44363 — historical community/organizer discussion, verify against current releases and rules.
- **R9** Official Kaggle CLI competition reference: https://github.com/Kaggle/kaggle-cli/blob/main/docs/competitions.md — listing and per-file downloads; verify pinned CLI syntax.
- **R10** Official CLI repository/authentication guide: https://github.com/Kaggle/kaggle-cli — verify current authentication and package before install.
- **R11** Forecasting methodology (reference): https://otexts.com/fpp3/ — time-series cross-validation and forecast evaluation.
- **R12** Implementation documentation entry points (verify pinned APIs): https://duckdb.org/docs/ ; https://docs.getdbt.com/ ; https://docs.pola.rs/ ; https://www.statsmodels.org/stable/ ; https://docs.streamlit.io/ .

Public research conducted on 2026-12-28; references R1–R10 were used to establish role, rules, schema expectations and download workflow. R11–R12 are recommended implementation resources, not a claim of having validated installed versions. No authenticated dataset access, actual download, data profiling, model fitting, or business outcome was completed while writing this specification.

**End of specification.**

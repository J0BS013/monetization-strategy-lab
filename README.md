# Monetization Strategy Lab

Private local subscription-pricing analytics using authorized original KKBox churn
competition transactions. It asks what drives recorded collections, how reliable
historical forecasts are, and which pricing/retention hypotheses merit experiments.
This is an educational case study, with no LinkedIn affiliation or employer data.

**Current status:** authorized official files were downloaded through the owner's
authenticated Kaggle session. Typed source ingestion, lossless layout optimization
and two real refreshes completed all gates, including exact financial QA,
statistical output validation and private memos. The second resumed through dbt
retry after a bounded integrity-test fix; financial repeat comparison passed.
All six loaded pages passed desktop/narrow browser checks. The latest local
suite passed 69 tests, including the diagnostic comparison with churn labels.
Business values and reports remain private. The dashboard reads only a successfully
gated refresh. See [current execution](docs/real_data_execution.md) and the
[initial code milestone report](docs/delivery_report.md).

Architecture: official private files → immutable hashes / bounded typed parser →
Zstd Parquet → DuckDB/dbt facts and metric marts → Python forecasting/KM → read-only
Streamlit and private decision memo. All financial definitions live in dbt; Python
owns estimators and orchestration. Single writer, staged databases and atomic
last-good pointer. Python uses pandas only for aggregate/model-ready frames.

```powershell
python -m pip install uv==0.14.0
python -m uv sync --frozen
python -m uv run python -m monetization.cli preflight
python -m uv run pytest -q
python -m uv run ruff check .
python -m uv run streamlit run app/Home.py --server.address 127.0.0.1
```

Python 3.12.10 was used. `uv sync --frozen` / `uv run ...` work when uv is on PATH.
See [runbook](docs/runbook.md) for PowerShell environment setup, G0, official manual
imports, exact stable CLI commands, meaningful exit codes and last-good recovery.
The workspace is inside OneDrive: real inputs/outputs require private local roots
outside synchronized folders. Credentials stay outside the repository and chat.

Production commands: `preflight`, `acquire --manifest-only`, `acquire --confirm-access
--file <exact-name>`, `ingest`, `build --as-of YYYY-MM-DD`, `reconcile`, `forecast`,
`retention`, `memo`, `refresh --as-of YYYY-MM-DD`. Verified official coverage
supports the historical example `refresh --as-of 2017-03-31`. Refresh never downloads data; individual
commands operate a staged candidate; only complete refresh promotes the dashboard.

Six pages: Executive Overview, Pricing Intelligence, Retention, Forecasting,
Scenario Lab, Decision Brief & Quality. Metrics retain SMU, denominators, unknowns,
coverage and maturity labels. Global financial filters use bound parameters and
period-distinct payer counts; fixed-scope model/PVM outputs are explicitly labeled.
No customer drilldown, arbitrary SQL, data download or UI writeback.

The presentation uses a cream canvas, graphite-green navigation, local editorial
typography, metric/chart cards and expandable analytical detail. Native navigation
preserves financial filters. See the [design system](docs/design_system.md) for
the responsive layout, accessibility and private visual-verification approach.

Key boundaries: recorded payments are not recognized revenue, bookings, MRR/ARR or
refund accounting. Apparent discounts are not coupon attribution; observed price
effects are not elasticity. Operational churn is a conservative expiry+30 proxy,
not exact competition label replication. Scenario ranges are assumptions, not
estimated confidence intervals or optimal price recommendations. B2B win/loss is
unsupported. Short historical windows can make forecasts/survival unavailable.

Role relevance: exact metric definitions and reconciliation support finance;
frozen forecasts and actuals support performance reporting; PVM supports pricing
investigation; the simulator and memo support testable hypotheses; CLI/dbt/QA
demonstrate automation and cross-functional requirements. No realized business
uplift or employer impact is claimed.

Reproducibility records explicit as-of and verified coverage, input/config/lock
hashes, local commit if available, packages and seed. Identical fixture refreshes
are compared for financially identical results; injected failures preserve latest.
Tests include schema drift, overlap, join fanout, missing periods, future leakage,
expiry maturity, scenario identities and all six no-data/loaded fixture pages.
Fixture outputs remain temporary and are never business analytics.

Documentation: [data use](DATA_USAGE.md), [requirements](docs/business_requirements.md),
[metrics](docs/metric_dictionary.md), [data dictionary](docs/data_dictionary.md),
[methodology](docs/methodology.md), [decisions](docs/decision_log.md),
[sources](docs/sources.md), [implementation plan](docs/implementation_plan.md).
See the [portfolio case study](docs/portfolio_case.md) for the business question,
analytical choices and proposed experiment. The GitHub repository contains
source code, documentation and isolated test fixtures. Real inputs and results
stay local. Original code has no public license. See [data use](DATA_USAGE.md).

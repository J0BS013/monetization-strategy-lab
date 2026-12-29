# Monetization Strategy Lab

**A subscription pricing case study for Finance, Product, and Growth.**

What moved subscription payments this month? How much of the movement could we have forecast? Which renewal offer is worth testing next?

This project turns authorized historical KKBox transactions into reconciled payment metrics, a price–volume–mix bridge, a weekly forecast evaluation, and a pricing simulator. The workflow ends with a decision brief that connects the evidence to a proposed renewal experiment.

[Case study](docs/portfolio_case.md) · [Methodology](docs/methodology.md) · [Local setup](#run-locally) · [GitHub Actions](https://github.com/J0BS013/monetization-strategy-lab/actions)

| Verified locally | Evidence |
| --- | --- |
| Financial reconciliation | Source-to-mart totals reconciled exactly. Two refreshes matched on the principal finance outputs. |
| Analytical validation | Four-week forecast holdout, renewal maturity checks, and a partial comparison against official churn labels. |
| Dashboard | Six pages verified with authorized inputs at desktop and mobile widths. |
| Automated checks | 69 tests passed. GitHub Actions checks the locked environment, runs Ruff and pytest, and imports the application using isolated test fixtures. |

## The pricing workflow

| Decision | What the lab provides |
| --- | --- |
| **Explain the monthly change** | Compare complete months. Separate purchased plan exposure, segment mix, and observed unit price. Account for entering and exiting segments and non-core payments. |
| **Evaluate a planning baseline** | Compare a last-value baseline, a four-week average, and damped Holt forecasts using rolling historical cutoffs. Evaluate the selected model on the four final weeks. |
| **Choose what to test** | Vary the price change, assumed elasticity, and optional exposure loss. Compare the scenarios with the current baseline and plan a randomized renewal-offer test. |

The proposed experiment would measure **collections per eligible user**, including users who receive an offer and do not buy, with renewal as a guardrail. The simulator shows how the decision changes under different demand assumptions. Its elasticity input is a scenario parameter.

## Explore the dashboard

| Page | What to look for |
| --- | --- |
| **Executive Overview** | Monthly payments and payers, price realization, renewal maturity, and actuals versus a frozen baseline. |
| **Pricing Intelligence** | Listed versus paid amounts, price-gap distributions, and a reconciled waterfall by price, volume, and mix. |
| **Retention** | Expiry cohorts, unknown and immature outcomes, Kaplan–Meier curves, and the private diagnostic comparison against official churn labels. |
| **Forecasting** | Model selection, holdout and rolling evaluation, and forecast intervals where historical errors support them. |
| **Scenario Lab** | Price and demand sensitivity, break-even exposure loss, and a proposed experiment. |
| **Decision Brief & Quality** | Executive brief, reconciliation status, source provenance, and quality signals. |

## Architecture

```mermaid
flowchart LR
    A["Authorized KKBox files"] --> B["Validated ingestion and Parquet"]
    B --> C["DuckDB and dbt marts"]
    C --> D["Forecast and survival evaluation"]
    C --> E["Read-only Streamlit dashboard"]
    D --> E
    C --> F["Private decision brief"]
    D --> F
```

Python validates source files and orchestrates refreshes. dbt defines the financial measures and reconciles them against source transactions using decimal arithmetic. Each refresh writes to a staged database. The dashboard switches to it only after the run passes its checks, so an interrupted or failed refresh leaves the last valid database available.

```text
src/monetization/   CLI, ingestion, refresh, forecasting, retention, and scenarios
warehouse/          dbt models, metric definitions, and reconciliation tests
app/                Streamlit entry point, six pages, and visual styles
tests/              Unit and integration tests with isolated fictional fixtures
docs/               Case study, data contracts, methodology, and operator runbook
```

## Run locally

Use Python 3.12.10 and the checked-in dependency lock.

```powershell
git clone https://github.com/J0BS013/monetization-strategy-lab.git
cd monetization-strategy-lab
python -m pip install uv==0.14.0
python -m uv sync --frozen
python -m uv run pytest -q
python -m uv run ruff check .
python -m uv run streamlit run app/Home.py --server.address 127.0.0.1
```

The local dashboard opens at `http://127.0.0.1:8501`. A fresh checkout shows **Data not loaded**. Automated tests run with fictional fixtures in temporary directories.

To load authorized historical data, follow the [local runbook](docs/runbook.md) to verify Kaggle access, configure private data and artifact roots, and record file provenance and coverage. After the input checks pass, the historical refresh used for this case is:

```powershell
python -m uv run python -m monetization.cli preflight
python -m uv run python -m monetization.cli refresh --as-of 2017-03-31
python -m uv run python -m monetization.cli audit-churn-labels
```

## Analytical boundaries

- **Payments** are recorded collections in original source units (NTD). The analysis covers comparable historical periods and observed prices.
- **Retention** uses a conservative 30-day expiry proxy. Uncertain subscription states are reported separately. Missing April transactions constrain the March comparison, and the original label-generation cutoffs remain unverified.
- **Data access** is limited to authorized local analysis. This repository contains original code, documentation, and test fixtures. Competition files, business figures, and the generated memo are stored locally under the project's [data-use policy](DATA_USAGE.md).

[Metric dictionary](docs/metric_dictionary.md) · [Source contracts](config/source_contracts.yml) · [Execution and validation record](docs/real_data_execution.md) · [Technical decisions](docs/decision_log.md)

# Authorized local data execution

This document records execution status without disclosing competition-derived
business values. Detailed source counts, profiles, QA, estimates and findings stay
under the configured private data/artifact roots, outside Git and OneDrive.

The owner personally signed in to Kaggle and accepted the competition terms in
the live website. Official download access was then verified. Browser downloads
obtained the base and v2 transactions, members_v3, train and train_v2 archives,
plus the official Scala labeling reference. Activity logs and submission templates
were not downloaded. The files are local; no competition submission, remote
repository, push, publication or data distribution occurs.

Acquisition evidence is private: browser_acquisition.json records exact filenames,
bytes, hashes, original URL, retrieval method/time and archive members. Original
preserved archives are read-only. The two v2 archives use nested official paths;
the extraction path and leaf CSV hash are recorded rather than treated as a new
source. Typed source selections require official origin, hashes and observed
schema. Manual official files now satisfy preflight without an API token.

Official documentation identifies the monetary fields as NTD. The application
continues to use the generic SMU label and explicitly identifies its underlying
currency, without conversion. Private analysis_config.json overrides only known
configuration keys; it stores verified coverage and host-specific resource caps.
Both dbt and Python/dashboard DuckDB connections respect those caps.

The official Scala reference uses renewal gaps strictly below 30 days, and applies
particular cancellation and within-day ordering rules. The project retains its
separately named conservative operational proxy, inclusive through +30, and flags
ambiguous history. It does not claim exact competition-label replication.

Execution progresses through ingestion/source audit, dbt, independent exact
financial reconciliation, forecasts/retention, private memo, repeat refresh and
dashboard smoke. A phase failure blocks promotion; the private run report is the
authority for whether real-data acceptance passed. The initial delivery report
describes the earlier code-only milestone and must not be mistaken for results
from this execution. No business finding is represented by test fixtures.

The first full dbt attempt exposed an adapter interaction under real spilling:
per-cursor SET temp_directory fails after the directory has been used. Global
DuckDB options are now supplied through dbt-duckdb config_options at connection
creation. The failed candidate remains private and was not promoted.

Renewal opportunities use ordered windows and the first unreliable-history date
instead of an expanding inequality self-join. Non-cancel expiration shortening is
also treated as unknown and excluded from reliable first-spell survival. Boundary,
cancellation and shortening fixtures verify these conservative decisions.

A subsequent build exhausted the initial shared memory budget while two large
models ran concurrently. dbt models now run serially by default, independently
of DuckDB's internal thread setting. Before first publication, `compact` can
rewrite accepted small Parquet parts into one file per existing partition, with
exact bidirectional full-row multiset proof. Original layouts are archived and
raw files remain unchanged. Compaction is blocked once a successful run exists.

State windows are evaluated in deterministic user partitions; complete histories
stay together. Fixture comparisons confirm the partitioned result equals a
single-partition calculation. Source and model thread settings are recorded in
the private configuration hash. Actual statistical outputs pass finite-value,
forecast chronology/availability, interval-order and survival-risk gates before
promotion. The scenario baseline is checked against the latest complete core mart.

Authorized label files are staged with explicit source/cohort metadata. Their
published expiry months are known; an unverified official as-of cutoff stays NULL.
Exact label validation remains NOT RUN, including the documented strict-versus-
inclusive 30-day boundary difference. Labels are not used as forecasting features.

The first-release profile review threshold is any nonzero unmatched-member,
unusable-duration, above-list, cancellation or ambiguous-user-day count. Every
signal shows its own denominator, including known cancellation flags. This is a
conservative review trigger informed by the observed profile, not a business
materiality limit or a reason to delete financial records. Valid cancellation
and above-list observations remain included. Ambiguous subscription histories
remain unknown; business materiality limits require later owner agreement.

Latest local code validation: 68 pytest tests passed in 45.98 seconds; Ruff and
frozen dependency sync passed. Negative fixtures cover duplicate, missing and
unexpected keys at one and sixteen partitions. Independent reconciliation also
checks fact uniqueness.

The first full real refresh passed all dbt models/tests, independent exact
financial reconciliation, forecast/survival output gates, scenario baseline
validation and private memo generation. Its successful pointer was promoted.
The second refresh encountered an additional memory limit in the strengthened
full-dataset key-multiplicity test. It now uses exact signed multiset balances
within deterministic full-key shards. Hashes choose a shard; full strings remain
the equality keys, so hash collisions cannot mask a mismatch. Financial model
definitions and source records did not change.

Inputs, source selection, lock and configuration fingerprints were reverified
before using the pinned dbt CLI's official `retry` command on failed/skipped nodes.
All nodes resolved successfully; original failure results and the combined node
status map are preserved privately. Independent reconciliation, all estimators,
scenario validation, memo generation and normal promotion then completed. No
failed gate was skipped or treated as passing.

Both real executions completed all gates. Daily, monthly, pricing-segment and
gap-distribution outputs matched exactly; PVM components matched within 0.01 SMU.
Input/config fingerprints matched. Forecast and survival estimator statuses and
output quality gates passed. The private memo uses the successful run's results.

All six loaded pages passed live browser checks at 1280×720 and 390×844: expected
headings/content, no exceptions, no download controls and no body overflow. The
scenario price control, elasticity −1 invariant and reset also passed. Narrow
render checks waited for chart mounting before evaluating. Viewport overrides
were reset. Only static UI labels and boolean checks were returned; no restricted
screenshots or business text entered prompts or this repository.

Private evidence under the configured artifact root: real_data_delivery.md,
acceptance.json (A01–A13 PASS), repeat_status.json, local_checks.json,
ui_smoke.json and run-specific manifests/logs/memos. The delivery report contains
actual source counts, financial/statistical results, limitations and evidence.
The dashboard is served locally at http://127.0.0.1:8501.

Outstanding scope: exact label comparison remains NOT RUN pending verified
official as-of dates; remote CI is NOT RUN because nothing was published.
Activity logs, optional Cox/logit and forecast extensions, deployment, public
licensing and distribution remain outside this completed private MVP.

The subsequent presentation redesign follows the owner's cream/graphite/green
direction. All 68 tests passed again in 39.67 seconds, including navigation back
to Overview with a preserved financial filter; Ruff passed. All six real-data
pages passed live checks at desktop and narrow widths. Date-filter persistence,
scenario interaction and mobile navigation were checked. Only the presentation
and app navigation changed; the published run pointer and estimator-code hash
were verified unchanged. No new acquisition or financial/model refresh was needed.
See design_system.md and the private ui_redesign_smoke.json for evidence.

## Official label follow-up

The [Kaggle data page](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data)
describes February 2017 expiry for train.csv and March 2017 expiry for train_v2.csv.
The [host's cohort explanation](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/discussion/40316)
confirms February expiry and a one-month eligibility window. The
[host's v1/v2 explanation](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/discussion/43622)
describes the later renewal observation and refers to the released label generator.
The authorized Scala file uses 2017-01-31 as the example history cutoff, with
February expiries and strict gap <30. The data page says the sample dates were
modified, so the production cutoff of neither label file is attested by that code.

Run `python -m uv run python -m monetization.cli audit-churn-labels` to reproduce
the diagnostic comparison on the successful private run. The eligibility anchors
are 2017-01-31 and 2017-02-28. The query selects the last observed state at the
anchor, matches the existing proxy opportunity by user and expiry, and enters
only mature, resolved outcomes into the confusion matrix. It reconciles the
comparable and excluded counts to the staged official file totals. The diagnostic
counts exact day +30 extensions separately to expose the boundary difference.
Neither the proxy nor the staged official cutoff metadata is changed.

Transaction coverage ends 2017-03-31, while full March expiry follow-up would
require observations through 2017-04-30. The audit produced comparable outcomes
and disagreements for both files. March covers a narrow, selected subset.
Treat each agreement rate as conditional on the matched and
resolved subset. The private artifact root contains churn_label_audit.json with
confusion matrices, exclusions and provenance. Retention shows a summary only
when the audit matches the run currently served. Exact official replication
remains NOT RUN and requires organizer confirmation and full follow-up coverage.
The local suite passed all 69 tests, including a cohort-alignment regression.
Retention rendered the diagnostic on the real published run in AppTest.

### Kaggle catalog and organizer follow-up

The signed-in [official catalog](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data)
was checked again on 2026-12-29. It lists only transactions.csv.7z and
transactions_v2.csv.7z as transaction archives, with documented coverage through
2017-02-28 and 2017-03-31 respectively. The April entry is the refreshed
sample_submission_v2.csv.7z template for the prediction cohort. Its target field
is for participant predictions. The catalog provides no April transaction
archive for completing the 30-day window of March expiries.

The [organizers' WSDM paper](https://doi.org/10.1145/3159652.3160605), coauthored
by competition host Arden Chiu, confirms the original February and March expiry
windows and explains that March renewals or churn may be observed in April.
The host's Kaggle replies confirm the monthly cohorts and renewal rule, but give
no exact history cutoff for the production builds of train.csv or train_v2.csv.
The live data description explicitly says the generator's example dates were
modified. The precise production cutoffs and access to transaction follow-up
through 2017-04-30 remain open. The existing audit remains diagnostic.

# Delivery and acceptance report

This is the historical initial code-only milestone snapshot. Authorized acquisition
and real-data execution subsequently began; consult real_data_execution.md and the
private execution reports for current status. The blockers and Git audit below
describe the time of that initial delivery, not the later authenticated execution.

Local code milestone delivered; authorized real-data milestone BLOCKED.
SPEC.md was read in full and copied unchanged from the supplied document. No
remote repository was created, no code pushed, no artifact published, no
competition submission made and no competition data distributed or downloaded.

## Actual validation

| Command / check | Observed result |
|---|---|
| Python version | 3.12.10 |
| uv version | 0.14.0 installed |
| python -m uv sync --frozen | PASS, 99 installed packages checked after final lock update |
| python -m uv run ruff check . | PASS |
| python -m uv run pytest -q | PASS, 55 tests; final complete run 34.98 seconds (test duration only) |
| Fixture dbt builds | PASS, including state/cohort/PVM/financial gates; expected cross-version-overlap build rejected |
| Same-input fixture refresh twice | PASS, exact monthly financial results equal |
| Injected fixture failure | PASS, last-good pointer unchanged; failure status recorded; writer lock released |
| Schema drift, parse rejects, parquet tampering | PASS, negative cases rejected and disjoint row/amount accounting verified |
| Fact fanout and missing monthly period injection | PASS, independent reconciliation rejected both |
| PVM actual production SQL | PASS identical, pure price, volume, mix, entry/exit, zero matched exposure and non-core cases |
| Forecast | PASS future mutation, untouched holdout, signed targets, missing week rejection, prior-residual intervals/order and model comparison |
| Retention/KM | PASS early/+30/+31/ambiguous/cancel/wash-in/end cases, censor/risk logic and baseline-stratum suppression |
| Scenario | PASS baseline identity, e=-1 identity, break-even, bounds, independent-loss exclusion, monotonicity and reproducibility |
| Streamlit AppTest | PASS all six pages with no data; all six loaded paths exercised only in temporary automated fixture test |
| Manual localhost browser smoke | PASS no-data pages at desktop 1280×720 and narrow 390×844; viewport reset |
| Kaggle --help and competition files/download --help | PASS installed syntax verified: positional slug |
| preflight | G0 PASS (owner confirmation), disk PASS, private storage PASS, credentials ABSENT; exit 2 |
| acquire --manifest-only | BLOCKED missing credentials; exit 2, no authenticated listing/download attempted |
| memo with no candidate | PASS explicit NOT RUN template only; no fabricated conclusions |
| Git audit before commits | Existing empty local repository; no tracked/staged files, no remotes; restricted directories ignored, fixtures explicitly allowlisted |
| Remote GitHub Actions | NOT RUN; fixture-only workflow authored locally |
| Authorized real-data end-to-end refresh / repeatability | NOT RUN, access blocked |

Direct package pins: DuckDB 1.4.3, dbt-core 1.10.15, dbt-duckdb 1.10.0,
Polars 1.36.1, PyArrow 22.0.0, NumPy 2.3.5, pandas 2.3.3,
statsmodels 0.14.6, Streamlit 1.52.2, Plotly 6.5.0, Kaggle 1.7.4.5,
py7zr 1.1.0, PyYAML 6.0.3, psutil 7.2.2; pytest 9.0.2 and Ruff 0.14.10.
Transitive resolutions and hashes are in uv.lock. No claim these are latest.

## Acceptance matrix

PASS in the code column means implementation tested with isolated fictional cases,
never an empirical competition-data finding. BLOCKED is a missing prerequisite,
not a successful real-data phase. See validation_notes.md for issues caught/fixed.

| ID | Code / local evidence | Real-data acceptance |
|---|---|---|
| A01 | PASS owner personally confirmed rules acceptance, eligibility and private purpose; access_record.json stays private | PASS owner attestation; credentials still BLOCKED |
| A02 | PASS official allowlist/origin/hash gate; tests/fixtures isolation; fixture-only CI | BLOCKED authenticated original manifest absent |
| A03 | PASS contracts.py, ingest.py, test_ingest.py, test_archives.py; physical ordinals, duplicates, quarantine and part hashes | BLOCKED actual schema/profile/overlap inspection |
| A04 | PASS dbt financial/relationship tests, reconcile.py, test_warehouse.py and negative fanout/missing-period cases | BLOCKED real financial sign-off |
| A05 | PASS metric dictionary, SQL eligibility/numerators/denominators, unknown categories, partial-period flags and SMU labels | BLOCKED real coverage/currency/missingness QA |
| A06 | PASS mart_pvm.sql, pvm_closes.sql, test_pvm.py actual-SQL oracle comparisons | BLOCKED real segment bridge |
| A07 | PASS forecast.py / test_models.py chronological folds, baseline, holdout, intervals and mutation tests | BLOCKED actual weekly history/evaluation |
| A08 | PASS dbt state/opportunity/spell/cohort logic, renewal_integrity.sql, test_retention.py and KM risk tests | BLOCKED official conventions/cohorts and actual maturity/risk sets |
| A09 | PASS scenario.py, tests and loaded-page fixture smoke; assumptions explicit | BLOCKED genuine eligible baseline |
| A10 | PASS six no-data browser pages desktop/narrow; no UI export controls; temporary loaded-path AppTest | BLOCKED manual authorized loaded-state smoke |
| A11 | PASS explicit NOT RUN template; generated fixture memo tested only inside temporary test | BLOCKED verified real findings/memo |
| A12 | PASS frozen setup, local fixture-only CI definition, Ruff/pytest and Git audit | Remote CI NOT RUN, no publication authorized |
| A13 | PASS private storage roots outside sync, ignored outputs, no remotes/staging/push | PASS restrictions maintained; no real input yet |

## Outstanding blockers and limitations

1. Configure Kaggle credentials locally outside the repository using official
   account settings; never send credentials in chat. Personal rules acceptance
   has already been confirmed; it is not requested again. Then run preflight and
   acquire --manifest-only. The public rules page did not yield readable terms;
   no independent assertion of sharing rights is made.
2. Review the actual authenticated filenames/sizes; select base transactions and
   permitted supplement/members/labels only, reassess disk, retain archive hashes,
   map official source_selection.json, ingest, inspect schema/rejects and verify
   complete date coverage before enabling build. No mirrors or replacements.
3. Resolve any actual snapshot overlap, cancellation/shortening/expiry ambiguity
   and currency evidence. Cross-source overlap currently stops rather than
   assuming a maximum-multiplicity collapse. Official label-cohort validation is
   unavailable until semantics and as-of windows are established; labels remain
   an explicitly empty staging contract, not a census or replacement churn rate.
4. Profile-derived warning thresholds, member-match coverage and materiality
   decisions await genuine data. Any rejects currently block promotion, a
   conservative constraint stricter than merely accounting for readable amounts.
5. No measured production memory, throughput, runtime, forecasting superiority,
   survival result, business uplift or optimal price exists. Activity logs,
   seasonal/13-week/monthly models, richer survival/causal estimators, incremental
   rebuilds and deployment are deferred. Four-week naive/mean4/Holt and first-spell
   KM implement the MVP path, with explicit insufficiency rather than fabrication.
6. Safe extraction supports expected CSV leaves only; nested archive layouts
   require separate verified manual unwrapping. Manifest pagination beyond 200
   files requires local inspection. Current download/list integration has not
   been exercised against authenticated Kaggle, so live availability remains open.
7. Original-code public license awaits owner approval. Public aggregates,
   screenshots, models and reports remain unauthorized for sharing. No external
   employer/LinkedIn records or unsupported B2B bookings/win-loss metrics exist.

## Local deliverables and next commands

Repository layout:

```text
SPEC.md, README.md, DATA_USAGE.md, pyproject.toml, uv.lock, Makefile
config/             defaults, expected source contracts; ignored host paths
src/monetization/   access, typed ingestion, CLI, dbt runner, QA, forecasting,
                    survival, scenarios, private memo, atomic pipeline, dashboard
warehouse/          dbt staging/intermediate/dimensions/facts/marts + data tests
app/                Home and five additional pages
tests/              unit, integration and tiny authored fixtures
docs/               plan, requirements, dictionaries, methodology, decisions,
                    sources, runbook, memo template, validation and this report
.github/workflows/  fixture-only CI definition (local only)
data/, artifacts/   ignored metadata/templates only in workspace; real roots are
                    separately configured outside OneDrive
```

Run setup/tests using README commands. Machine-local private roots are already
configured in ignored config/local_paths.json; the G0 record was copied into the
private data root. Environment variables override those paths. The next necessary
external prerequisite is local Kaggle authentication. Follow docs/runbook.md;
after authorized sources and coverage are confirmed, execute each real-data phase
in order, then refresh twice and inspect private reconciliation/model reports.

## Local commit organization

At the owner's subsequent request, the code milestone is committed locally in
eight groups: project/environment scaffolding; authorized acquisition and typed
ingestion; dbt warehouse and financial reconciliation; forecasting and retention;
scenario simulator; CLI, staged refresh and memo; read-only dashboard; and CI plus
delivery documentation. These commits record the implementation state, not a
claim that the blocked real-data acceptance criteria passed. No remote or push is
part of this request. See `git log --oneline --reverse` for the actual commit IDs.

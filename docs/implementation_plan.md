# Implementation plan and gates

Read SPEC.md v1.0 in full; it is the requirements baseline. Local work only.
No remote creation, push, publication, competition submission, or data distribution.

| Phase | Implementation / validation | Code validation status |
|---|---|---|
| 1 | Python 3.12, frozen lock, safe CLI, access preflight, typed bounded ingestion and immutable manifests | PASS fixtures and authorized real-source ingestion |
| 2 | dbt canonical facts, dimensions, ambiguous state flags, fixture build and negative QA | PASS fixtures |
| 3 | exact decimal collections, pricing and complete-period PVM bridge | PASS actual dbt SQL test cases and reconciliation |
| 4 | chronological forecasting, retention proxy, first-spell KM with explicit gates | PASS chronology, intervals, boundary and risk tests |
| 5 | bounded assumption-driven scenario model and identity tests | PASS bounds, identities, sensitivity and break-even |
| 6 | six local private Streamlit pages, empty-state and fixture smoke | PASS AppTest; manual desktop/narrow no-data smoke |
| 7 | fixture CI, runbook, decision log, memo template, acceptance audit | PASS local checks; remote CI NOT RUN |

Each code phase is validated before moving to the next. Real-data acceptance is
separate: authenticated official downloads, schema confirmation, coverage audit
and lossless compaction have passed. The full staged refresh and its financial
repeat comparison are in progress. Small authored fixtures are confined to automated
tests and temporary outputs. No generated business insights without real data.

Initial host: Python 3.12.10; about 375 GB disk free and 15 GB physical RAM.
No uv, 7z executable or Kaggle credentials initially detected. No existing source
files or ancestor AGENTS.md found; existing empty Git repository preserved.
Owner confirmed personal rules acceptance and private educational permission in
Portuguese during this session. This does not authorize external sharing.

The initial code-only evidence is in delivery_report.md; current authorized
execution is tracked in real_data_execution.md and private run manifests.
Private host roots are configured outside OneDrive in ignored
config/local_paths.json. Personal acceptance, authenticated browser downloads,
disk and storage gates pass. An API token is unnecessary for validated official
manual imports. No business result is published before the full refresh gates.
Latest local checks: 62 pytest tests passed; Ruff and frozen dependency sync passed.

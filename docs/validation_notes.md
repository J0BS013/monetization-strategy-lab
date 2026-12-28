# Validation history

All data-bearing validation used tiny hand-authored fictional test cases under
tests/fixtures, with outputs in OS temporary directories. No fixture was used as
business evidence, imported into the real application directory or downloaded.

Actual issues found and corrected during phase validation:

- PVM full-outer join lost newly entered segments; key union plus two left joins
  restored exact closure. Singular dbt test exposed it before later phases.
- DuckDB reserved aliases (`event`, `unknown`, `value`) caused parser failures;
  replaced with explicit unambiguous output names.
- Streamlit module import failed outside project sys.path; moved shared dashboard
  implementation into the installed monetization package.
- Windows default text decoding corrupted memo punctuation; all text reads now
  explicitly use UTF-8, and tests cover generated NOT RUN memo.
- Independent mart reconciliation initially omitted direct raw-to-fact comparison;
  added exact multiset amount/count and physical-key checks. Negative fanout and
  missing-period tests then verified rejection.
- A running Streamlit process interfered with reinstalling the editable package on
  Windows. Stopped the local test server, repeated frozen sync successfully.

Initial phase-1 suite: 13 passed. Initial dbt fixture suite passed 29 dbt nodes
(models plus tests), with an expected negative overlap build blocked. Later phases
added state, cohort, stable scope and estimator tables and extended negative QA.
Final full command result and acceptance status live in delivery_report.md.

Browser smoke: all six no-data pages navigated and verified at desktop default
1280×720 and narrow 390×844, using local localhost server only. Viewport reset
after inspection. No real-data screenshot or result was sent to an external tool.
Loaded-state smoke uses Streamlit AppTest strictly inside automated fixture tests;
manual loaded-state smoke is BLOCKED until authorized real data passes QA.

No production runtime, throughput or peak-memory measurement has been performed.
The test runner's duration is only a test result, not a real-data performance claim.

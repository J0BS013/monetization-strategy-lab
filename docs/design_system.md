# Presentation design

The owner selected a light, refined direction: cream background, graphite-green
navigation and restrained green accents. The application remains local Streamlit,
as specified, with a dedicated presentation layer in src/monetization/ui.py and
app/assets/lab.css. It does not require external fonts, image services or CDNs.

## Visual language

- Canvas #f4f2eb; paper #fffdf8; navigation #1d2c25; primary #2d6d50.
- Georgia for page titles and headline values; system Segoe UI/Arial for controls,
  labels and explanatory copy. All fonts resolve locally.
- Numbered navigation with an original CSS bar mark, active-page treatment,
  visible keyboard focus and the native mobile sidebar toggle.
- Editorial page header, compact coverage/as-of/quality strip, metric cards and
  consistent rounded chart sections with restrained borders.
- Green and muted warm chart series, subtle gridlines and shared typography.
  Waterfall positive/negative colors retain signs; uncertainty remains explicit.
- Human-readable table labels, grouped numbers, signed values, percentage
  formatting and an em dash for missing values. Data definitions are unchanged.

## Page organization

Overview prioritizes headline metrics and collections, followed by a historical
baseline and six recent expiry cohorts; full cohort denominators remain available.
Pricing groups listed/paid and gap charts, then the sequential PVM bridge.
Retention keeps outcome counts, unknowns and immature cohorts explicit, with
entry follow-up and a survival section plus expandable risk tables. Forecasting
separates model status, historical chart, evaluation and detailed values.
Scenario Lab groups assumptions, outputs, waterfall and sensitivity; defaults,
bounds and formula are unchanged. The decision brief is presented as a paper
section; provenance and the glossary are expandable, with quality signals visible.

Global filters remain native widgets with persisted session values. Navigation
uses st.navigation with hidden built-in navigation and st.switch_page buttons,
including a tested return to the default Overview page. Existing routes remain
available. The standalone page scripts continue to support isolated app tests.

## Verification and privacy

All 68 automated tests passed after the redesign. The integration fixture test
now also navigates Pricing → Overview while preserving its selected payment
method. Ruff passed. Live browser checks covered all six real-data pages at
1440×1000 and 390×844, plus headline fit at 1280×720. Real date-filter persistence,
filter reset and the scenario control/invariant/reset passed. Temporary viewport
overrides were reset.

Visual screenshots were inspected only against an isolated empty artifact root,
showing the genuine no-data branch. Real-data page checks returned only fixed UI
labels, style properties and boolean results. No restricted screenshots or
business values were emitted. Static tables and disabled Plotly toolbars continue
to omit data/image downloads. The published run pointer and estimator-code hash
were unchanged; financial SQL, ingestion and statistical estimators were not
modified, so no financial refresh was needed for this presentation change.

CSS targets stable Streamlit test IDs and keyed containers. A future Streamlit
upgrade must recheck responsive navigation and styles; the pinned dependency set
is the validated target. Detailed measurements are in private
ui_redesign_smoke.json and local_checks.json.

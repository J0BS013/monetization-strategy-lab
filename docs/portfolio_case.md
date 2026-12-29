# Monetization Strategy Lab

**Pricing analytics case study · Subscription monetization**

I built a pricing analytics workspace around a question a finance partner could
ask at month end: what moved subscription payments, how much could we have
anticipated, and what should pricing operations investigate next?

## How I approached the decision

- **Explain the change in payments.** I defined comparable complete periods
  and decomposed the movement into purchased exposure, segment mix and
  observed unit price. The bridge accounts for segment entries and exits and
  reconciles to the change in total recorded payments.
- **Evaluate a planning baseline.** I compared weekly forecasts against a
  last-observation baseline using rolling evaluation and reserved the final
  four weeks to assess the chosen model.
- **Define the next experiment.** I built a simulator for price changes under
  different demand assumptions. The proposed renewal-offer experiment measures
  collections per eligible user and tracks renewal as a guardrail.

## An analytical choice that mattered

The same record can be useful for finance and ambiguous for retention.
I kept valid payments in financial totals and reported unresolved subscription
states separately. The churn comparison covers observable, mature opportunities
with official labels. Limited follow-up and unverified label cutoffs constrain
how broadly that comparison can be interpreted.

## What I delivered

A reproducible pipeline, a six-page Streamlit workspace, a forecast evaluation,
a pricing simulator and a private decision memo. Two local runs reconciled and
matched on the principal financial outputs. The codebase uses Python, DuckDB,
dbt, Plotly and Streamlit. The latest local suite passed 69 tests.

This independent educational project was built with authorized historical KKBox
competition inputs. The source code and test fixtures are separate from the
competition files, customer-level records and analytical results. This case
study describes the methodology and validation process.

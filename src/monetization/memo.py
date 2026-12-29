"""Private executive memo. Templates until all empirical sections are supported."""

from monetization.runtime import ROOT, config


def memo_template(destination):
    destination.write_text(
        (ROOT / "docs/executive_memo_template.md").read_text(encoding="utf-8"), encoding="utf-8"
    )


def generate(db, run, forecast, retention, destination):
    rows = db.execute(
        "select month_start,recorded_payments,core_collections,paying_members,price_realization,eligible_paid,eligible_list,price_eligible_records from mart_monthly_kpis where complete_period order by month_start desc limit 2"
    ).fetchall()
    if len(rows) < 2:
        memo_template(destination)
        return "NOT RUN: fewer than two complete months"
    latest, prior = rows
    components = db.execute(
        "select component,sum(amount) from mart_pvm where month_start=? group by 1", [latest[0]]
    ).fetchall()
    cohorts = db.execute(
        "select sum(renewed),sum(churned),sum(unknown_count),sum(immature) from mart_retention_cohort"
    ).fetchone()
    quality = run.get("qa", {}).get("status", "unavailable")
    currency = config().get("currency", "SMU")
    evaluation = forecast.get("evaluation", [])
    evaluation_scope = (
        "holdout" if any(r["evaluation"] == "holdout" for r in evaluation) else "validation"
    )
    evidence = []
    for row in evaluation:
        if row["evaluation"] == evaluation_scope and row["horizon"] == 0:
            evidence.append(
                f"{row['model']}: WAPE {row['wape'] if row['wape'] is not None else 'undefined'}, MAE {row['mae']:.2f} SMU, bias {row['bias'] if row['bias'] is not None else 'undefined'}, N={row['n']}; 80% interval coverage {row.get('coverage80')} with N={row.get('interval_n80', 0)}"
            )
    model_evidence = "; ".join(evidence) or "Unavailable: insufficient eligible evaluation history."
    text = f"""# Private decision brief

Decision requested: authorize investigation and design of a controlled renewal-offer experiment; no production price change is supported.
Run: {run["run_id"]}. As of: {run["as_of"]}. Coverage: {run["coverage_start"]} through {run["coverage_end"]}. Units: SMU ({currency}; no currency conversion).

Evidence (observational, no causal interpretation):
1. Recorded payments in {latest[0]}: {latest[1]:,.2f} SMU versus {prior[1]:,.2f} in {prior[0]}; prior actual is the comparison baseline, not budget.
2. Core collections: {latest[2]:,.2f} SMU. Distinct positive non-cancel payers: {latest[3]}. Prices reflect selected transactions, not willingness to pay.
3. Price realization: {f"{latest[4]:.2%}" if latest[4] is not None else "unavailable"}; numerator {latest[5]} SMU / denominator {latest[6]} SMU across {latest[7]} identically eligible records. See metric dictionary and mart_monthly_kpis.

Sequential PVM, prior month to latest month: {", ".join(f"{k}: {v:,.2f} SMU" for k, v in components)}. The decomposition is order-dependent; observed price includes composition and payment-channel effects. Non-core records remain reconciled. Apparent gaps do not prove discounts or refunds.

Operational retention opportunities: renewed {cohorts[0]}, churned {cohorts[1]}, unknown {cohorts[2]}, immature {cohorts[3]}. Denominator for resolved churn excludes unknown/immature; results can be selected by reliability. Survival status: {retention["status"]}. Label replication remains unavailable.

Forecast: {forecast["status"]}; selected model {forecast.get("selected_model", "unavailable")}, validation origins {forecast.get("validation_origins", 0)}. Frozen analytical baseline, never company target. Refer to mart_forecast_evaluation for holdout/validation WAPE, MAE, bias and N; intervals omitted when prior residuals are inadequate. Short historical coverage limits generalization.

{evaluation_scope} comparison: {model_evidence}

Hypotheses: investigate whether plan-duration/payment-channel composition explains observed unit collections; investigate renewal-offer timing for reliable eligible cohorts. Alternative explanations include promotions, selection and incomplete history.

Experiment proposal: pricing operations owns randomized eligible renewal offers; finance owns collections per eligible offer/user; retention partner owns 30-day renewal guardrail. Pre-register eligibility, primary metric, harm thresholds and sample size using genuine variance. Offer exposures and non-conversions are missing and must be collected first. No uplift is claimed.

QA: {quality}. Unmatched members retain an UNKNOWN bucket. Cancellation does not establish refund. Coverage and source restrictions remain binding; this brief stays private. No B2B bookings or sales win/loss evidence exists. Future CRM contract: opportunity ID, stage timestamps, offer/list/net contract values, currency, term, outcome, quote exposure, renewal link and policy metadata. This educational project has no LinkedIn affiliation.
"""
    destination.write_text(text, encoding="utf-8")
    return "PASS"

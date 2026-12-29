"""Read-only aggregates with bound filters; no row-level display or export."""

import json
from datetime import datetime, timezone

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from monetization import ui
from monetization.runtime import ROOT, Blocked, config, current, open_database, roots
from monetization.scenario import grid, simulate

PAGES = [
    "Executive Overview",
    "Pricing Intelligence",
    "Retention",
    "Forecasting",
    "Scenario Lab",
    "Decision Brief & Quality",
]


def navigation_pages():
    routes = [
        "overview",
        "Pricing_Intelligence",
        "Retention",
        "Forecasting",
        "Scenario_Lab",
        "Decision_Brief_and_Quality",
    ]
    return [
        st.Page(
            lambda selected=page: render(selected), title=page, url_path=route, default=index == 0
        )
        for index, (page, route) in enumerate(zip(PAGES, routes))
    ]


def table(frame, hide_index=True):
    # Static tables omit Streamlit's interactive CSV-download toolbar.
    labels = {name: name.replace("_", " ").capitalize() for name in frame.columns}
    labels.update(
        {
            "wape": "WAPE",
            "mae": "MAE · SMU",
            "n": "N",
            "msno": "Member",
            "month_start": "Month",
            "expiry_cohort": "Expiry cohort",
            "core_collections": "Core collections · SMU",
            "recorded_payments": "Recorded payments · SMU",
            "eligible_list": "Listed · SMU",
            "eligible_paid": "Paid · SMU",
            "unknown_count": "Unknown",
            "operational_churn_rate": "Churn proxy",
            "at_risk": "At risk",
        }
    )
    formats = {}
    for name in frame.select_dtypes(include="number").columns:
        percentage = name in {
            "wape",
            "bias",
            "share",
            "renewal_rate",
            "operational_churn_rate",
            "churn_lower_sensitivity",
            "churn_upper_sensitivity",
            "coverage80",
            "coverage95",
        }
        formats[labels[name]] = (
            "{:.1%}"
            if percentage
            else "{:,.0f}"
            if pd.api.types.is_integer_dtype(frame[name])
            else "{:,.2f}"
        )
    styled = frame.rename(columns=labels).style.format(formats, na_rep="—")
    st.table(styled.hide(axis="index") if hide_index else styled)


def plot(figure, **options):
    st.plotly_chart(
        ui.style_figure(figure), config={"displayModeBar": False}, theme=None, **options
    )


@st.fragment(run_every="30s")
def refresh_watch():
    artifacts = roots()[1]
    observation = tuple(
        (artifacts / name).stat().st_mtime_ns if (artifacts / name).exists() else None
        for name in ["latest.json", "last_failure.json"]
    )
    previous = st.session_state.get("_run_pointer_observation", observation)
    st.session_state["_run_pointer_observation"] = observation
    if previous != observation:
        st.rerun()


@st.cache_data(show_spinner=False)
def query(run_id, kind, filters=None):
    # run_id is a generated private run basename, never user-entered SQL.
    path = roots()[1] / "runs" / run_id / "warehouse.duckdb"
    with open_database(path, read_only=True) as db:
        if kind == "options":
            return {
                k: [
                    r[0]
                    for r in db.execute(
                        f"select distinct {k} from mart_pricing_segment order by 1"
                    ).fetchall()
                ]
                for k in ["duration_bucket", "payment_method", "auto_renew", "registered_via"]
            }
        if kind == "months":
            return db.execute(
                "select month_start from mart_monthly_kpis where complete_period order by 1"
            ).df()
        fixed = {
            "pvm": "select month_start,previous_month,component,sum(amount) amount from mart_pvm group by all order by 1,3",
            "retention": "select * from mart_retention_cohort order by expiry_cohort",
            "entry_cohort": "select * from mart_entry_cohort order by entry_cohort,age_months",
            "survival": "select * from mart_survival_curve order by duration_days",
            "forecast": "select * from mart_forecast order by cutoff,target_week,model",
            "evaluation": "select * from mart_forecast_evaluation",
            "quality": """with payments as (
                select count(*) n,
                 count(*) filter(where not member_matched) unmatched,
                 count(*) filter(where payment_plan_days is null or payment_plan_days<=0) odd_duration,
                 count(*) filter(where actual_amount_paid>plan_list_price) above_list,
                 count(*) filter(where is_cancel=1) cancelled,
                 count(is_cancel) known_cancel from fct_payment),
                states as (select count(*) n,count(*) filter(where ambiguous) ambiguous from int_user_state_day)
                select 'Unmatched member records' signal,unmatched observations,n denominator from payments
                union all select 'Unusable duration records',odd_duration,n from payments
                union all select 'Above-list payment records',above_list,n from payments
                union all select 'Cancellation records (known flag denominator)',cancelled,known_cancel from payments
                union all select 'Ambiguous observed user-days',ambiguous,n from states""",
        }
        if kind in fixed:
            return db.execute(fixed[kind]).df()
        if kind not in ("monthly", "segments", "gap_distribution"):
            raise ValueError("Unsupported aggregate")
        date_column = "month_start" if kind == "gap_distribution" else "transaction_date"
        clauses = [f"{date_column}>=?", f"{date_column}<?"]
        values = [filters["start"], filters["end"]]
        for column in ["duration_bucket", "payment_method", "auto_renew", "registered_via"]:
            selection = filters[column]
            if selection:
                clauses.append(f"{column} in ({','.join('?' for _ in selection)})")
                values.extend(selection)
        if kind == "gap_distribution":
            return db.execute(
                f"""select month_start,gap_bucket,sum(eligible_records) eligible_records,
                sum(eligible_paid)::double eligible_paid,sum(eligible_list)::double eligible_list
                from mart_price_gap_distribution where {" and ".join(clauses)} group by 1,2 order by 1,2""",
                values,
            ).df()
        group = "date_trunc('month',transaction_date)::date month_start"
        if kind == "segments":
            group += ",duration_bucket,payment_method"
        sql = f"""select {group},sum(actual_amount_paid)::double recorded_payments,
             coalesce(sum(actual_amount_paid) filter(where core_paid),0)::double core_collections,
             count(*) records,count(*) filter(where positive_payment) positive_payment_count,
             count(distinct msno) filter(where positive_payment) paying_members,
             sum(actual_amount_paid) filter(where price_eligible)::double eligible_paid,
             sum(plan_list_price) filter(where price_eligible)::double eligible_list,
             coalesce(sum(payment_plan_days) filter(where core_paid),0)::double core_plan_days,
             count(*) filter(where actual_amount_paid=0) zero_paid_records,
             count(*) filter(where price_eligible and actual_amount_paid>plan_list_price) above_list_records,
             sum(plan_list_price-actual_amount_paid) filter(where price_eligible)::double apparent_gap
             from mart_payment_scope where {" and ".join(clauses)} group by all order by 1"""
        return db.execute(sql, values).df()


def filters_for(run_id):
    months = query(run_id, "months")
    if months.empty:
        st.info("No verified complete calendar months; comparable-period metrics unavailable.")
        return None
    options = query(run_id, "options")
    starts = [pd.Timestamp(d).strftime("%Y-%m") for d in months.month_start]
    saved = st.session_state.get("_financial_filter_values", {})
    with st.sidebar:
        st.subheader("Complete-period filters")
        start = st.selectbox(
            "First complete month",
            starts,
            index=starts.index(saved["start"]) if saved.get("start") in starts else 0,
        )
        end_options = starts[starts.index(start) :]
        end = st.selectbox(
            "Last complete month",
            end_options,
            index=end_options.index(saved["end"])
            if saved.get("end") in end_options
            else len(end_options) - 1,
        )
        filters = {
            "start": pd.Timestamp(start + "-01").date(),
            "end": (pd.Timestamp(end + "-01") + pd.offsets.MonthBegin(1)).date(),
        }
        saved.update(start=start, end=end)
        for name, label in [
            ("duration_bucket", "Duration bucket"),
            ("payment_method", "Payment method"),
            ("auto_renew", "Auto-renew"),
            ("registered_via", "Registration channel (snapshot)"),
        ]:
            filters[name] = st.multiselect(
                label, options[name], default=[x for x in saved.get(name, []) if x in options[name]]
            )
            saved[name] = filters[name]
        st.caption(
            "Empty selection includes all categories, including UNKNOWN. Forecast, PVM and retention retain their fixed validated scope."
        )
    st.session_state["_financial_filter_values"] = saved
    return filters


def show_scenario(monthly):
    if monthly.empty:
        st.info("No eligible complete-period baseline.")
        return
    base = monthly.iloc[-1]
    q0 = base.core_plan_days / 30
    if q0 <= 0 or base.core_collections <= 0:
        st.info("Scenario unavailable: positive core exposure and collections required.")
        return
    p0 = base.core_collections / q0
    st.caption(
        f"Baseline: {pd.Timestamp(base.month_start):%Y-%m}, selected core collections only. Other collections are outside scope. Exposure is purchased nominal plan-days / 30, not users."
    )
    with ui.section(
        "Set your assumptions",
        "Adjust the inputs to explore a hypothetical response. Elasticity is assumed, not estimated.",
        key="scenario_inputs",
        scope="ASSUMPTION-DRIVEN SENSITIVITY",
    ):
        inputs = st.columns(2, gap="large")
        with inputs[0]:
            delta = st.slider("Assumed price shock (%)", -20, 30, 0) / 100
            elasticity = st.slider("Assumed elasticity", -3.0, 0.0, -1.0, 0.1)
        with inputs[1]:
            total = st.checkbox("Elasticity includes the total retention response", value=True)
            loss = (
                st.slider("Independent additional exposure loss (%)", 0, 15, 0, disabled=total)
                / 100
                if not total
                else 0
            )
            st.caption(
                "Include independent loss only when it is outside the elasticity assumption. Exposure means nominal paid plan-days / 30."
            )
    result = simulate(p0, q0, delta, elasticity, loss, total)
    cols = st.columns(3)
    cols[0].metric("Baseline core collections (SMU)", f"{result['baseline']:,.2f}")
    cols[1].metric(
        "Simulated collections (SMU)", f"{result['simulated']:,.2f}", f"{result['change']:,.2f}"
    )
    be = result["break_even_extra_loss"]
    cols[2].metric(
        "Break-even additional loss", f"{be:.1%}" if be is not None else "No feasible loss in 0–15%"
    )
    price_only = simulate(p0, q0, delta, 0)["simulated"]
    scenario_left, scenario_right = st.columns(2, gap="large")
    with (
        scenario_left,
        ui.section(
            "From baseline to scenario",
            "Separate the price-only change from the assumed exposure response.",
            key="scenario_bridge",
        ),
    ):
        plot(
            go.Figure(
                go.Waterfall(
                    x=["Baseline", "Price only", "Demand / loss", "Simulated"],
                    measure=["absolute", "relative", "relative", "total"],
                    y=[
                        result["baseline"],
                        price_only - result["baseline"],
                        result["simulated"] - price_only,
                        0,
                    ],
                )
            ).update_layout(yaxis_title="SMU"),
            width="stretch",
        )
    sensitivity = pd.DataFrame(grid(p0, q0)).pivot(
        index="elasticity", columns="price_shock", values="change_pct"
    )
    heatmap = px.imshow(
        sensitivity,
        labels={
            "x": "Assumed price shock",
            "y": "Assumed elasticity",
            "color": "Collections change",
        },
        color_continuous_scale=[[0, "#b77960"], [0.5, "#f7f5eb"], [1, "#2d6d50"]],
        color_continuous_midpoint=0,
    )
    heatmap.add_hline(
        y=-1,
        line_dash="dash",
        line_color="#222222",
        annotation_text="Break-even at e = −1; loss = 0",
        annotation_font_size=10,
    )
    heatmap.update_xaxes(tickformat=".0%")
    heatmap.update_coloraxes(colorbar_tickformat=".0%", colorbar_thickness=10)
    with (
        scenario_right,
        ui.section(
            "Price × elasticity",
            "Collections change across assumptions, with no independent loss.",
            key="scenario_heatmap",
        ),
    ):
        plot(heatmap, width="stretch")
    with st.expander("Downside, base and upside assumptions", expanded=True):
        ranges = st.columns(2)
        with ranges[0]:
            low = st.slider("Downside assumed elasticity", -3.0, 0.0, -3.0, 0.1)
        with ranges[1]:
            high = st.slider("Upside assumed elasticity", -3.0, 0.0, 0.0, 0.1)
        values = [
            simulate(p0, q0, delta, e, loss, total)["simulated"] for e in [low, elasticity, high]
        ]
        st.write(
            f"Low/base/high assumed range: {min(values):,.2f}–{max(values):,.2f} SMU. These are sensitivity assumptions, not confidence intervals or estimated elasticity."
        )
    st.info(
        "Validation proposal: randomized eligible renewal offers; pre-register collections per eligible offer/user and retention guardrails. Collect offer exposures and non-conversions; plan sample size from genuine variance. No realized uplift or optimized recommendation is claimed."
    )


def render(page):
    st.set_page_config(page_title=f"{page} | Monetization Strategy Lab", layout="wide")
    ui.setup()
    ui.sidebar(page, navigation_pages())
    ui.header(page)
    refresh_watch()
    try:
        render_content(page)
    finally:
        ui.footer()


def render_content(page):
    unit = config().get("currency", "SMU")
    try:
        run_dir, run = current()
    except Blocked:
        ui.empty_state()
        if page == "Decision Brief & Quality":
            with st.expander("Decision brief template"):
                st.markdown((ROOT / "docs/executive_memo_template.md").read_text(encoding="utf-8"))
            st.markdown(
                "[Official source and access rules](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/rules)"
            )
        return
    age = datetime.now(timezone.utc) - datetime.fromisoformat(run["promoted_utc"])
    ui.context_bar(run, age.days, unit)
    if (roots()[1] / "last_failure.json").exists():
        st.warning(
            "Latest refresh failed. Showing the last successful run; inspect private QA logs."
        )
    filters = filters_for(run["run_id"])
    monthly = query(run["run_id"], "monthly", filters) if filters else pd.DataFrame()
    if page == "Executive Overview":
        if monthly.empty:
            st.info("No complete-period metrics for the selected scope.")
            return
        latest = monthly.iloc[-1]
        cols = st.columns(4)
        for c, label, value in zip(
            cols,
            [
                "Recorded payments (SMU)",
                "Core collections (SMU)",
                "Paying members",
                "Price realization",
            ],
            [
                f"{latest.recorded_payments:,.2f}",
                f"{latest.core_collections:,.2f}",
                f"{latest.paying_members:,.0f}",
                f"{latest.eligible_paid / latest.eligible_list:.1%}"
                if pd.notna(latest.eligible_paid)
                and pd.notna(latest.eligible_list)
                and latest.eligible_list != 0
                else "Unavailable",
            ],
            strict=True,
        ):
            c.metric(label, value)
        st.caption(
            f"Headline period: {pd.Timestamp(latest.month_start):%Y-%m}. Paying members are distinct within this period. Recorded payments are not recognized revenue; core excludes cancelled/nonpositive/invalid-duration rows."
        )
        with ui.section(
            "Collections over time",
            "Recorded payments and core collections across complete months.",
            key="collections",
            scope="SELECTED FINANCIAL SCOPE",
        ):
            plot(
                px.line(
                    monthly,
                    x="month_start",
                    y=["recorded_payments", "core_collections"],
                    labels={"value": "SMU", "month_start": "Complete month", "variable": ""},
                ).for_each_trace(
                    lambda trace: trace.update(
                        name={
                            "recorded_payments": "Recorded payments",
                            "core_collections": "Core collections",
                        }.get(trace.name, trace.name)
                    )
                ),
                width="stretch",
            )
        left, right = st.columns([1.4, 1], gap="large")
        with (
            left,
            ui.section(
                "Actual vs analytical baseline",
                "The untouched historical holdout, compared with a frozen naive forecast.",
                key="baseline",
                scope="FIXED GLOBAL SCOPE",
            ),
        ):
            predictions = query(run["run_id"], "forecast")
            if predictions.empty or not (predictions.phase == "holdout").any():
                st.info(
                    "Insufficient complete weeks for an untouched four-week holdout comparison."
                )
            else:
                holdout = predictions[
                    (predictions.phase == "holdout") & (predictions.model == "naive")
                ]
                plot(
                    px.line(
                        holdout,
                        x="target_week",
                        y=["actual", "prediction"],
                        labels={"value": "SMU", "target_week": "Historical complete week"},
                    ),
                    width="stretch",
                )
            st.caption(
                "Naive baseline was frozen before each target week. This is not company budget; PVM explains prior-actual change, not forecast error."
            )
        with (
            right,
            ui.section(
                "Renewal maturity",
                "Six most recent expiry cohorts. Counts retain unknown and immature opportunities.",
                key="overview_retention",
                scope="FIXED GLOBAL SCOPE",
            ),
        ):
            cohorts = query(run["run_id"], "retention")
            table(
                cohorts[["expiry_cohort", "renewed", "churned", "unknown_count", "immature"]].tail(
                    6
                )
            )
            st.caption(
                "Operational churn is measured among resolved, matured opportunities. Cancellation records are not churn events."
            )
            st.page_link(navigation_pages()[2], label="Explore retention →", width="stretch")
        with st.expander("All expiry cohorts, rates and denominators"):
            table(cohorts)
            st.caption(
                "Resolved matured opportunities only; unknown and immature are excluded from the rate denominator. Forecast vs actual is available on Forecasting; analytical baseline is not budget."
            )
    elif page == "Pricing Intelligence":
        if filters:
            segments = query(run["run_id"], "segments", filters)
            if not segments.empty:
                months = sorted(segments.month_start.unique())
                pricing_month = st.selectbox(
                    "Pricing month within selected range", months, index=len(months) - 1
                )
                segments = segments[segments.month_start == pricing_month]
                distribution = query(run["run_id"], "gap_distribution", filters)
                distribution = distribution[distribution.month_start == pricing_month]
                left, right = st.columns([1.2, 1], gap="large")
                with (
                    left,
                    ui.section(
                        "Listed vs paid",
                        "Compare eligible listed and recorded paid amounts by nominal plan duration.",
                        key="listed_paid",
                        scope="SELECTED FINANCIAL SCOPE",
                    ),
                ):
                    plot(
                        px.bar(
                            segments,
                            x="duration_bucket",
                            y=["eligible_list", "eligible_paid"],
                            barmode="group",
                            labels={
                                "value": "SMU",
                                "duration_bucket": "Nominal plan duration",
                                "variable": "",
                            },
                        ).for_each_trace(
                            lambda trace: trace.update(
                                name={"eligible_list": "Listed", "eligible_paid": "Paid"}.get(
                                    trace.name, trace.name
                                )
                            )
                        ),
                        width="stretch",
                    )
                with (
                    right,
                    ui.section(
                        "The list-to-paid gap",
                        "Distribution of eligible records; above-list and zero-paid cases retain their scope.",
                        key="gap_distribution",
                    ),
                ):
                    if not distribution.empty:
                        plot(
                            px.bar(
                                distribution,
                                x="gap_bucket",
                                y="eligible_records",
                                labels={
                                    "gap_bucket": "Apparent gap bucket",
                                    "eligible_records": "Eligible records",
                                },
                            ),
                            width="stretch",
                        )
                    else:
                        st.info("No eligible gap observations in this selection.")
                with st.expander("Segment detail, amounts and eligibility counts"):
                    table(segments)
                    st.caption(
                        "Apparent list-to-paid gap, above-list and zero-paid counts retain their signs and scope. No coupon, promotion or refund attribution is available."
                    )
        bridge = query(run["run_id"], "pvm")
        with ui.section(
            "What moved collections?",
            "A sequential price–volume–mix bridge between complete periods.",
            key="pvm",
            scope="FIXED GLOBAL SCOPE",
        ):
            if bridge.empty:
                st.info("Two complete periods required.")
            else:
                period = st.selectbox("Bridge target month", bridge.month_start.unique())
                selected = bridge[bridge.month_start == period].copy()
                selected["component"] = pd.Categorical(
                    selected.component,
                    categories=["volume", "mix", "price", "new", "exited", "non_core"],
                    ordered=True,
                )
                selected = selected.sort_values("component")
                plot(
                    go.Figure(
                        go.Waterfall(
                            x=selected.component.astype(str).str.replace("_", " ").str.capitalize(),
                            y=selected.amount,
                            measure=["relative"] * len(selected),
                        )
                    ).update_layout(yaxis_title="Change in recorded payments (SMU)"),
                    width="stretch",
                )
                st.caption(
                    "Order: volume → mix → observed price, plus new/exited segments and non-core adjustment. Exposure: nominal paid plan-days / 30. Exact finance totals; derived bridge tolerance 0.01 SMU. Does not explain forecast error."
                )
    elif page == "Retention":
        st.caption(
            "Fixed validated global scope. Operational proxy; incomplete cohorts are explicitly immature. Conservative unknowns can bias the resolved population."
        )
        with ui.section(
            "Renewal outcomes",
            "Expiry cohorts with separate resolved, unknown and immature populations.",
            key="retention_cohorts",
            scope="FIXED GLOBAL SCOPE",
        ):
            retention_cohorts = query(run["run_id"], "retention")
            table(
                retention_cohorts[
                    [
                        "expiry_cohort",
                        "renewed",
                        "churned",
                        "unknown_count",
                        "immature",
                        "operational_churn_rate",
                    ]
                ]
            )
            with st.expander("Full denominators and sensitivity bounds"):
                table(retention_cohorts)
        result = json.loads((run_dir / "retention.json").read_text(encoding="utf-8"))
        entry = query(run["run_id"], "entry_cohort")
        if not entry.empty:
            with ui.section(
                "Observed paid-entry cohorts",
                "Completed follow-up windows from the first reliable observed paid entry.",
                key="entry_cohorts",
            ):
                cohort = st.selectbox(
                    "Observed paid-entry month", sorted(entry.entry_cohort.unique())
                )
                table(entry[entry.entry_cohort == cohort], hide_index=True)
        st.caption(
            "Spell follow-up at completed month horizons; not acquisition cohorts or unconditional population retention. Immature follow-up is excluded from each rate."
        )
        st.info(result["proxy"] + " · " + result["label_validation"])
        audit_path = roots()[1] / "churn_label_audit.json"
        if audit_path.is_file():
            audit_result = json.loads(audit_path.read_text(encoding="utf-8"))
            if audit_result.get("run_id") == run["run_id"]:
                with st.expander("Diagnostic comparison with official labels", expanded=True):
                    st.caption(
                        "The previous month-end is a diagnostic eligibility anchor. "
                        "The original cutoff for each published label file remains unverified. "
                        "Agreement covers only matched, resolved and mature opportunities."
                    )
                    rows = []
                    for filename, cohort in audit_result["cohorts"].items():
                        agreement = cohort["agreement"]
                        rows.append(
                            {
                                "Label file": filename,
                                "Eligibility anchor": cohort["diagnostic_anchor"],
                                "Official labels": cohort["official_labels"],
                                "Comparable": cohort["comparable"],
                                "Coverage": f"{cohort['coverage']:.1%}",
                                "Agreement": f"{agreement:.1%}"
                                if agreement is not None
                                else "Unavailable",
                                "Disagreements": cohort["disagreements"],
                            }
                        )
                    table(pd.DataFrame(rows))
                    st.caption(
                        "Full confusion matrices and reasons for exclusion are in the private audit report."
                    )
        st.caption(
            "Churn sensitivity bounds assign all matured unknown outcomes first to renewal, then to churn; unknowns with unverified maturity stay outside these bounds."
        )
        curve = query(run["run_id"], "survival")
        if curve.empty:
            st.info("Kaplan–Meier unavailable: fewer than 50 reliable subjects at risk.")
        else:
            with ui.section(
                "Subscription survival",
                "Kaplan–Meier estimate with pointwise 95% bounds.",
                key="survival",
                scope="FIRST RELIABLE OBSERVED SPELL",
            ):
                stratum = st.selectbox("Baseline survival stratum", sorted(curve.stratum.unique()))
                curve = curve[curve.stratum == stratum]
                plot(
                    px.line(
                        curve,
                        x="duration_days",
                        y=["survival", "lower95", "upper95"],
                        labels={
                            "duration_days": "Days from observed spell start",
                            "value": "Survival probability",
                        },
                    ),
                    width="stretch",
                )
                with st.expander("Risk sets, observed events and censoring"):
                    table(
                        curve[["duration_days", "at_risk", "events", "censored"]], hide_index=True
                    )
                st.caption(
                    "One first reliable spell per user after 30-day wash-in. Right censor at coverage cutoff; comparison suppressed below risk set 50. Observational association only; selection and independent-censoring assumptions apply."
                )
    elif page == "Forecasting":
        st.caption(
            "Fixed global weekly signed recorded payments; complete Monday–Sunday weeks. Four final weeks held out. No current-year extrapolation or company target."
        )
        result = json.loads((run_dir / "forecast.json").read_text(encoding="utf-8"))
        model_columns = st.columns(3)
        model_columns[0].metric(
            "Selected historical model",
            result.get("selected_model", "Unavailable").replace("_", " ").title(),
        )
        model_columns[1].metric("Rolling validation origins", result.get("validation_origins", 0))
        model_columns[2].metric("Forecast horizon", "4 weeks")
        st.caption(
            f"Evaluation status: {result['status']}. Choice is frozen before the final holdout."
        )
        with st.expander("Model comparison, errors and interval coverage"):
            table(query(run["run_id"], "evaluation"), hide_index=True)
        predictions = query(run["run_id"], "forecast")
        if not predictions.empty:
            phase = st.selectbox(
                "Evaluation view",
                [
                    value
                    for value in ["holdout", "validation", "final"]
                    if value in set(predictions.phase)
                ],
            )
            selected = predictions[predictions.phase == phase]
            if not selected.empty:
                model = st.selectbox("Forecast model", sorted(selected.model.unique()))
                selected = selected[selected.model == model].sort_values("target_week")
                figure = go.Figure()
                for level, color in [(95, "rgba(45,109,80,.10)"), (80, "rgba(45,109,80,.20)")]:
                    eligible = selected[selected[f"lower{level}"].notna()]
                    if not eligible.empty:
                        figure.add_trace(
                            go.Scatter(
                                x=eligible.target_week,
                                y=eligible[f"upper{level}"],
                                mode="lines",
                                line={"width": 0},
                                showlegend=False,
                            )
                        )
                        figure.add_trace(
                            go.Scatter(
                                x=eligible.target_week,
                                y=eligible[f"lower{level}"],
                                mode="lines",
                                line={"width": 0},
                                fill="tonexty",
                                fillcolor=color,
                                name=f"Nominal {level}% prior-residual interval",
                            )
                        )
                figure.add_trace(
                    go.Scatter(
                        x=selected.target_week,
                        y=selected.prediction,
                        name="Frozen forecast",
                        mode="lines+markers",
                    )
                )
                figure.add_trace(
                    go.Scatter(
                        x=selected.target_week,
                        y=selected.actual,
                        name="Historical actual",
                        mode="lines+markers",
                    )
                )
                with ui.section(
                    "The historical forecast",
                    "Frozen predictions, historical actuals and supported prior-residual intervals.",
                    key="forecast",
                    scope="FIXED GLOBAL SCOPE",
                ):
                    plot(
                        figure.update_layout(yaxis_title="SMU", xaxis_title="Target complete week"),
                        width="stretch",
                    )
                with st.expander("Forecast values, cutoffs and interval detail"):
                    table(selected, hide_index=True)
        st.caption(
            "WAPE denominator = sum absolute actuals; bias = sum(prediction−actual)/sum absolute actuals. Intervals use prior horizon-specific errors only and are omitted below 20 residuals. A 2% relative WAPE improvement is required to replace a simpler baseline."
        )
    elif page == "Scenario Lab":
        show_scenario(monthly)
    else:
        with ui.section(
            "The decision brief",
            "Evidence, hypotheses and a proposed next experiment.",
            key="memo",
            scope="PRIVATE RESEARCH MEMO",
        ):
            memo_text = (run_dir / "executive_memo.md").read_text(encoding="utf-8")
            st.markdown(memo_text.partition("\n")[2].replace(f"Run: {run['run_id']}. ", "", 1))
        quality_columns = st.columns(3)
        for column, label, name in zip(
            quality_columns,
            ["Financial QA", "Forecast QA", "Survival QA"],
            ["qa", "forecast_qa", "retention_qa"],
        ):
            column.metric(label, run.get(name, {}).get("status", "Unavailable"))
        with st.expander("Source provenance and reconciliation status"):
            st.json(
                {
                    "status": run["qa"],
                    "as_of": run["as_of"],
                    "source_versions": [p["version"] for p in run["inputs"]["inputs"]],
                }
            )
        quality = query(run["run_id"], "quality")
        quality["share"] = quality.observations / quality.denominator.replace(0, float("nan"))
        with ui.section(
            "Profile review signals",
            "Observed counts, explicit denominators and missingness.",
            key="quality_signals",
        ):
            table(quality, hide_index=True)
        if (quality.observations > 0).any():
            st.warning(
                "Profile review signals are present. Above-list payments and cancellations may be valid observations. Financial totals preserve these records; unreliable subscription states are reported as unknown."
            )
        st.caption(
            "Review threshold: any observed signal (>0), with counts and explicit denominators. This conservative first-release threshold calls for review, not deletion or financial failure; business materiality limits have not been agreed."
        )
        with st.expander("Metric definitions and interpretation"):
            st.markdown((ROOT / "docs/metric_dictionary.md").read_text(encoding="utf-8"))
        st.markdown(
            "[Official competition data](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/data) · [Rules](https://www.kaggle.com/competitions/kkbox-churn-prediction-challenge/rules)"
        )

"""Aggregate first reliable spell KM. No customer identifiers in outputs."""

import numpy as np
from scipy.special import expit
from statsmodels.duration.survfunc import SurvfuncRight

from monetization.runtime import Blocked


def km(durations, events, minimum=50):
    durations = np.asarray(durations, dtype=float)
    events = np.asarray(events, dtype=int)
    if (
        len(durations) != len(events)
        or not np.isfinite(durations).all()
        or (durations < 0).any()
        or not np.isin(events, [0, 1]).all()
    ):
        raise Blocked("Invalid survival event/censor data.")
    if len(durations) < minimum:
        return {"status": "INSUFFICIENT_RISK_SET", "curve": [], "subjects": len(durations)}
    model = SurvfuncRight(durations, events)
    estimates = {
        float(t): (float(s), float(se))
        for t, s, se in zip(model.surv_times, model.surv_prob, model.surv_prob_se, strict=True)
    }
    rows = []
    survival = 1.0
    times, indices, counts = np.unique(durations, return_inverse=True, return_counts=True)
    event_counts = np.bincount(indices, weights=events, minlength=len(times)).astype(int)
    risk_counts = counts[::-1].cumsum()[::-1]
    for time, risk, events_at_time, count_at_time in zip(
        times, risk_counts, event_counts, counts, strict=True
    ):
        risk = int(risk)
        if risk < minimum:
            break
        if time in estimates:
            survival, se = estimates[time]
        else:
            se = 0.0 if survival == 1 else rows[-1]["standard_error"]
        if survival in (0.0, 1.0):
            se = 0.0
        # Logit delta-method 95% pointwise CI; boundary values exact.
        if 0 < survival < 1:
            logit = np.log(survival / (1 - survival))
            scale = se / (survival * (1 - survival))
            low, high = expit([logit - 1.96 * scale, logit + 1.96 * scale])
        else:
            low = high = survival
        rows.append(
            {
                "duration_days": float(time),
                "at_risk": risk,
                "events": int(events_at_time),
                "censored": int(count_at_time - events_at_time),
                "survival": survival,
                "standard_error": se,
                "lower95": float(low),
                "upper95": float(high),
            }
        )
    return {
        "status": "PASS",
        "subjects": len(durations),
        "curve": rows,
        "interval_method": "pointwise logit delta-method Greenwood SE",
    }


def run_retention(db, minimum=50):
    # Only estimator-ready arrays enter Python. No member records leave local process.
    frame = db.execute(
        "select duration_days,event_observed from fct_subscription_spell"
    ).fetchnumpy()
    result = km(frame["duration_days"], frame["event_observed"], minimum)
    for row in result["curve"]:
        row["stratum"] = "ALL"
    # Baseline composition is fixed at the first reliable observed spell entry.
    strata = db.execute("""select duration_days,event_observed,
       'auto='||coalesce(baseline_auto_renew::varchar,'UNKNOWN')||';days='||coalesce(baseline_duration::varchar,'UNKNOWN')||';below_list='||coalesce(baseline_below_list::varchar,'UNKNOWN') stratum
       from fct_subscription_spell""").df()
    result["suppressed_strata"] = 0
    for label, subset in strata.groupby("stratum", sort=True):
        estimate = km(subset.duration_days.to_numpy(), subset.event_observed.to_numpy(), minimum)
        if estimate["status"] != "PASS":
            result["suppressed_strata"] += 1
            continue
        result["curve"].extend(dict(row, stratum=label) for row in estimate["curve"])
    pooled = [r for r in result["curve"] if r["stratum"] == "ALL"]
    result["horizon_rates"] = {}
    for horizon in [30, 90, 180, 365]:
        risk = int((frame["duration_days"] >= horizon).sum())
        prior = [r for r in pooled if r["duration_days"] <= horizon]
        result["horizon_rates"][str(horizon)] = (
            {"survival": prior[-1]["survival"] if prior else 1.0, "at_risk": risk}
            if risk >= minimum
            else None
        )
    result["label_validation"] = (
        "NOT RUN: official label as-of cutoff unverified; inclusive +30 proxy differs from strict official gap <30"
    )
    result["proxy"] = (
        "Operational expiry + 30 days; conservative unknowns; not exact competition churn"
    )
    return result

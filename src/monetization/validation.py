"""Estimator output gates; no private observations enter diagnostic messages."""

import math
from datetime import date, timedelta

from monetization.runtime import Blocked


def forecast_output(result, as_of):
    cutoff_limit = date.fromisoformat(str(as_of))
    rows = result.get("forecasts", [])
    if (
        result["status"] == "PASS"
        and not rows
        or rows
        and not any(r["model"] == "naive" for r in rows)
    ):
        raise Blocked("Forecast baseline/output availability gate failed.")
    for row in rows:
        cutoff = date.fromisoformat(str(row["cutoff"])[:10])
        target = date.fromisoformat(str(row["target_week"])[:10])
        start = date.fromisoformat(str(row["train_start"])[:10])
        if not start <= cutoff < target or target != cutoff + timedelta(
            days=7 * row["horizon"] - 6
        ):
            raise Blocked("Forecast temporal alignment/leakage gate failed.")
        if (
            cutoff > cutoff_limit
            or row["actual"] is not None
            and target + timedelta(days=6) > cutoff_limit
        ):
            raise Blocked("Forecast actual availability/leakage gate failed.")
        if (
            not math.isfinite(row["prediction"])
            or row["actual"] is not None
            and not math.isfinite(row["actual"])
        ):
            raise Blocked("Nonfinite forecast output blocked.")
        for level in (80, 95):
            low, high = row[f"lower{level}"], row[f"upper{level}"]
            if (
                (low is None) != (high is None)
                or low is not None
                and (not math.isfinite(low) or not math.isfinite(high) or low > high)
            ):
                raise Blocked("Forecast interval integrity gate failed.")
        if (
            row["lower80"] is not None
            and row["lower95"] is not None
            and not row["lower95"] <= row["lower80"] <= row["upper80"] <= row["upper95"]
        ):
            raise Blocked("Forecast interval nesting gate failed.")
    return {"status": "PASS", "estimator_status": result["status"]}


def survival_output(result, minimum=50):
    previous = {}
    for row in result.get("curve", []):
        values = [
            row[k] for k in ["duration_days", "survival", "standard_error", "lower95", "upper95"]
        ]
        if (
            not all(math.isfinite(v) for v in values)
            or not 0 <= row["lower95"] <= row["survival"] <= row["upper95"] <= 1
        ):
            raise Blocked("Survival probability/interval gate failed.")
        if (
            row["duration_days"] < 0
            or row["at_risk"] < minimum
            or not 0 <= row["events"] + row["censored"] <= row["at_risk"]
        ):
            raise Blocked("Survival duration/risk gate failed.")
        stratum = row.get("stratum", "ALL")
        if stratum in previous:
            last = previous[stratum]
            if (
                row["duration_days"] < last["duration_days"]
                or row["survival"] > last["survival"] + 1e-12
                or row["at_risk"] > last["at_risk"]
            ):
                raise Blocked("Survival ordering gate failed.")
        previous[stratum] = row
    return {"status": "PASS", "estimator_status": result["status"]}

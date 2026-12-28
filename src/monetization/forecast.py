"""Expanding-window forecasts on complete weekly aggregate payments only."""

import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from monetization.runtime import Blocked

MODELS = ("naive", "mean4", "holt_damped")


def splits(n, initial=26, horizon=4, step=4):
    # Final four observations are untouched holdout, never selection residuals.
    return [(cut, cut + horizon) for cut in range(initial, n - 2 * horizon + 1, step)]


def predict(training, model, horizon=4):
    values = np.asarray(training, dtype=float)
    if len(values) < 1 or not np.isfinite(values).all():
        raise Blocked("Forecast training data missing/nonfinite.")
    if model == "naive":
        prediction = np.repeat(values[-1], horizon)
    elif model == "mean4":
        prediction = np.repeat(values[-4:].mean(), horizon)
    elif model == "holt_damped":
        if len(values) < 26:
            raise Blocked("ETS requires at least 26 complete weeks.")
        with warnings.catch_warnings(record=True):
            fitted = ExponentialSmoothing(
                values, trend="add", damped_trend=True, initialization_method="estimated"
            ).fit(optimized=True)
        if not fitted.mle_retvals.get("success", True):
            raise Blocked("ETS convergence failed.")
        prediction = np.asarray(fitted.forecast(horizon))
    else:
        raise ValueError("Unsupported model")
    if not np.isfinite(prediction).all():
        raise Blocked("Nonfinite prediction suppressed.")
    return prediction


def errors(actual, prediction):
    actual, prediction = np.asarray(actual), np.asarray(prediction)
    error = prediction - actual
    denom = np.abs(actual).sum()
    return {
        "n": len(error),
        "mae": float(np.abs(error).mean()),
        "wape": float(np.abs(error).sum() / denom) if denom else None,
        "bias": float(error.sum() / denom) if denom else None,
    }


def coverage(rows):
    result = {}
    for level in (80, 95):
        eligible = [r for r in rows if r["actual"] is not None and r[f"lower{level}"] is not None]
        result[f"interval_n{level}"] = len(eligible)
        result[f"coverage{level}"] = (
            sum(r[f"lower{level}"] <= r["actual"] <= r[f"upper{level}"] for r in eligible)
            / len(eligible)
            if eligible
            else None
        )
    return result


def evaluate(values, dates, improvement=0.02):
    values = np.asarray(values, dtype=float)
    dates = pd.DatetimeIndex(dates)
    if len(values) != len(dates) or len(values) < 1 or not np.isfinite(values).all():
        raise Blocked("Invalid weekly series.")
    if (
        not dates.is_monotonic_increasing
        or dates.has_duplicates
        or (len(dates) > 1 and not ((dates[1:] - dates[:-1]).days == 7).all())
    ):
        raise Blocked("Missing or unordered complete weeks.")
    folds = splits(len(values))
    comparison_supported = len(folds) >= 3
    models = MODELS if comparison_supported else ("naive",)
    rows, failures = [], []
    residuals = {(m, h): [] for m in models for h in range(1, 5)}

    def forecast_at(cut, model, phase, actual_end):
        predicted = predict(values[:cut], model)
        for h, yhat in enumerate(predicted, 1):
            past = residuals[(model, h)]
            intervals = {}
            for level, alpha in [(80, 0.2), (95, 0.05)]:
                if len(past) >= 20:
                    low, high = np.quantile(past, [alpha / 2, 1 - alpha / 2])
                    intervals.update(
                        {f"lower{level}": float(yhat + low), f"upper{level}": float(yhat + high)}
                    )
                else:
                    intervals.update({f"lower{level}": None, f"upper{level}": None})
            idx = cut + h - 1
            actual = float(values[idx]) if idx < actual_end else None
            row = {
                "model": model,
                "phase": phase,
                "cutoff": dates[cut - 1] + pd.Timedelta(days=6),
                "train_start": dates[0],
                "target_week": dates[cut - 1] + pd.Timedelta(weeks=h),
                "horizon": h,
                "prediction": float(yhat),
                "actual": actual,
                "interval_status": "empirical prior residuals"
                if len(past) >= 20
                else "omitted: fewer than 20 prior residuals per horizon",
                **intervals,
            }
            rows.append(row)
        # Populate only AFTER all predictions at this origin have been formed.
        if phase == "validation":
            for row in rows[-4:]:
                residuals[(model, row["horizon"])].append(row["actual"] - row["prediction"])

    for cut, end in folds:
        for model in models:
            try:
                forecast_at(cut, model, "validation", end)
            except (Blocked, ValueError, np.linalg.LinAlgError) as exc:
                failures.append(
                    {"model": model, "cutoff": str(dates[cut - 1]), "reason": type(exc).__name__}
                )
    metrics = []
    for m in models:
        sample = [r for r in rows if r["model"] == m and r["phase"] == "validation"]
        if sample:
            for h in [0, 1, 2, 3, 4]:
                sub = [r for r in sample if h == 0 or r["horizon"] == h]
                metrics.append(
                    {
                        "model": m,
                        "horizon": h,
                        "evaluation": "validation",
                        **errors([r["actual"] for r in sub], [r["prediction"] for r in sub]),
                        **coverage(sub),
                    }
                )
    chosen = "naive"
    scores = {
        m["model"]: m["wape"]
        for m in metrics
        if m["horizon"] == 0 and m["n"] == len(folds) * 4 and m["wape"] is not None
    }
    if comparison_supported and scores.get("naive", 0) > 0:
        for candidate in ("mean4", "holt_damped"):
            if candidate in scores and scores[candidate] < scores[chosen] * (1 - improvement):
                chosen = candidate
    # Freeze model choice before holdout; holdout errors never enter residuals.
    if len(values) >= 30:
        for m in dict.fromkeys(["naive", chosen]):
            forecast_at(len(values) - 4, m, "holdout", len(values))
            sample = rows[-4:]
            metrics.append(
                {
                    "model": m,
                    "horizon": 0,
                    "evaluation": "holdout",
                    **errors([r["actual"] for r in sample], [r["prediction"] for r in sample]),
                    **coverage(sample),
                }
            )
    for m in dict.fromkeys(["naive", chosen]):
        forecast_at(len(values), m, "final", len(values))
    return {
        "status": "PASS" if comparison_supported else "INSUFFICIENT_HISTORY_BASELINE_ONLY",
        "selected_model": chosen,
        "validation_origins": len(folds),
        "forecasts": rows,
        "evaluation": metrics,
        "failures": failures,
        "seasonal_status": "not fitted: no seasonal specification",
        "quarter_horizon": "deferred; MVP four weeks",
    }


def run_forecast(db):
    weekly = db.execute("""select date_trunc('week',date)::date week_start,
        sum(recorded_payments)::double target_value from mart_daily_collections
        group by 1 having count(*)=7 order by 1""").df()
    if weekly.empty:
        return {"status": "INSUFFICIENT_HISTORY", "forecasts": [], "evaluation": []}
    return evaluate(weekly.target_value.to_numpy(), weekly.week_start)

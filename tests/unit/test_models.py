import numpy as np
import pandas as pd
import pytest

from monetization.forecast import evaluate, predict, splits
from monetization.runtime import Blocked
from monetization.survival import km, run_retention


def test_forecast_no_future_leakage():
    y = np.arange(70, dtype=float) - 20
    dates = pd.date_range("2000-01-03", periods=70, freq="W-MON")
    first = evaluate(y, dates)
    y[60:] = 99999
    second = evaluate(y, dates)

    def early(result):
        return [r for r in result["forecasts"] if r["cutoff"] < dates[56]]

    assert early(first) == early(second)
    assert all(end <= 66 for _, end in splits(70))
    assert first["validation_origins"] >= 3
    assert all(r["lower80"] is None for r in first["forecasts"])


def test_forecast_missing_weeks_and_signed():
    assert predict([-1, -2], "naive").tolist() == [-2] * 4
    with pytest.raises(Blocked):
        evaluate([1, 2], pd.to_datetime(["2000-01-03", "2000-01-17"]))
    assert evaluate([1], ["2000-01-03"])["selected_model"] == "naive"


def test_survival_risk_and_censor():
    result = km([10, 10, 20, 30], [1, 0, 1, 0], minimum=1)
    assert result["curve"][0]["at_risk"] == 4
    assert result["curve"][0]["survival"] == pytest.approx(0.75)
    assert result["curve"][0]["censored"] == 1
    assert result["curve"][1]["survival"] == pytest.approx(0.375)
    assert km([1], [1])["status"] == "INSUFFICIENT_RISK_SET"
    with pytest.raises(Blocked):
        km([-1], [1])


def test_prior_residual_intervals_holdout_independence():
    dates = pd.date_range("2000-01-03", periods=130, freq="W-MON")
    y = np.arange(130, dtype=float) % 7 + 10
    first = evaluate(y, dates)
    y[-4:] = 100000
    second = evaluate(y, dates)

    def holdout(result):
        return [
            {k: v for k, v in r.items() if k != "actual"}
            for r in result["forecasts"]
            if r["phase"] == "holdout"
        ]

    assert holdout(first) == holdout(second)
    intervals = [r for r in first["forecasts"] if r["lower80"] is not None]
    assert intervals
    assert all(r["lower95"] <= r["lower80"] <= r["upper80"] <= r["upper95"] for r in intervals)
    assert any(m["interval_n80"] > 0 for m in first["evaluation"])


def test_baseline_survival_strata_are_suppressed_by_risk():
    import duckdb

    with duckdb.connect() as db:
        # Tiny estimator-only test fixture, not business input.
        db.execute("""create table fct_subscription_spell as select
            10+(range%3)::int duration_days,(range%2=0) event_observed,
            1 baseline_auto_renew,30 baseline_duration,true baseline_below_list
            from range(60)""")
        result = run_retention(db)
        assert result["status"] == "PASS"
        assert {r["stratum"] for r in result["curve"]} == {"ALL", "auto=1;days=30;below_list=true"}
        assert all(r["at_risk"] >= 50 for r in result["curve"])
        assert result["horizon_rates"]["30"] is None

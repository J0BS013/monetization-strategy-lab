import copy
import math

import pytest

from monetization.forecast import evaluate
from monetization.runtime import Blocked
from monetization.survival import km
from monetization.validation import forecast_output, survival_output


def test_forecast_temporal_and_finite_gates():
    result = evaluate([1, 2], ["2000-01-03", "2000-01-10"])
    assert forecast_output(result, "2000-01-16")["status"] == "PASS"
    broken = copy.deepcopy(result)
    broken["forecasts"][0]["prediction"] = float("inf")
    with pytest.raises(Blocked, match="Nonfinite"):
        forecast_output(broken, "2000-01-16")
    broken = copy.deepcopy(result)
    broken["forecasts"][0]["actual"] = 1
    with pytest.raises(Blocked, match="leakage"):
        forecast_output(broken, "2000-01-16")


def test_survival_output_rejects_invalid_risk():
    result = km([10] * 60, [1] * 60)
    assert all(math.isfinite(row["standard_error"]) for row in result["curve"])
    assert survival_output(result)["status"] == "PASS"
    result["curve"][0]["at_risk"] = 1
    with pytest.raises(Blocked, match="risk"):
        survival_output(result)

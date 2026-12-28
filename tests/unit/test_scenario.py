import pytest

from monetization.scenario import simulate


@pytest.mark.parametrize("delta", [-0.2, 0, 0.1, 0.3])
def test_neutral_elasticity_identity(delta):
    assert simulate(17, 31, delta, -1)["simulated"] == 527


def test_scenario_bounds_break_even_and_loss():
    assert simulate(10, 10)["change"] == 0
    result = simulate(10, 10, 0.1, 0)
    loss = result["break_even_extra_loss"]
    assert simulate(10, 10, 0.1, 0, loss, False)["simulated"] == pytest.approx(100)
    assert simulate(10, 10, 0.1, 0, 0.1, False)["simulated"] < result["simulated"]
    assert simulate(10, 10, 0.1, -3)["break_even_extra_loss"] is None
    with pytest.raises(ValueError):
        simulate(10, 0)
    with pytest.raises(ValueError):
        simulate(10, 10, 0.31)
    with pytest.raises(ValueError):
        simulate(10, 10, extra_loss=0.1)


def test_demand_monotonic_and_reproducible():
    from monetization.scenario import grid

    assert grid(10, 10) == grid(10, 10)
    assert simulate(10, 10, 0.1, -2)["exposure"] < simulate(10, 10, 0, -2)["exposure"]
    assert simulate(10, 10, 0.1, 0)["simulated"] > simulate(10, 10, 0, 0)["simulated"]

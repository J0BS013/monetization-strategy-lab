"""Assumption-driven sensitivities; no estimated elasticity or optimal price."""

import math


def simulate(p0, q0, delta=0.0, elasticity=-1.0, extra_loss=0.0, total_response=True):
    inputs = (p0, q0, delta, elasticity, extra_loss)
    if not all(math.isfinite(v) for v in inputs) or p0 < 0 or q0 <= 0:
        raise ValueError("Positive exposure and finite nonnegative baseline required.")
    if not -0.2 <= delta <= 0.3 or not -3 <= elasticity <= 0 or not 0 <= extra_loss <= 0.15:
        raise ValueError("Scenario input outside permitted range.")
    if total_response and extra_loss != 0:
        raise ValueError("Disable independent loss when elasticity includes total response.")
    c0 = p0 * q0
    p1 = p0 * (1 + delta)
    q1 = q0 * (1 + delta) ** elasticity * (1 - extra_loss)
    # Preserve specified analytical identities without floating display noise.
    c1 = (
        c0
        if (elasticity == -1 and extra_loss == 0) or (delta == 0 and extra_loss == 0)
        else p1 * q1
    )
    breakeven = 1 - (1 + delta) ** (-1 - elasticity)
    return {
        "baseline": c0,
        "simulated": c1,
        "change": c1 - c0,
        "price": p1,
        "exposure": q1,
        "break_even_extra_loss": breakeven if 0 <= breakeven <= 0.15 else None,
        "scope": "selected core collections; nominal purchased plan-days / 30",
        "uncertainty": "assumed sensitivity, not a statistical confidence interval",
    }


def grid(p0, q0):
    return [
        {
            "price_shock": d / 100,
            "elasticity": e / 10,
            "change_pct": simulate(p0, q0, d / 100, e / 10)["change"] / (p0 * q0) if p0 else 0,
        }
        for d in range(-20, 31, 5)
        for e in range(-30, 1, 5)
    ]

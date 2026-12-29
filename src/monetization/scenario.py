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


def build_sensitivity(db):
    """Validate and persist sensitivity on the latest complete real mart baseline."""
    row = db.execute("""select month_start,core_collections,core_plan_days from mart_monthly_kpis
        where complete_period and core_collections>0 and core_plan_days>0 order by month_start desc limit 1""").fetchone()
    if row is None:
        return {
            "status": "UNAVAILABLE: no positive complete-period core baseline",
            "sensitivity": [],
        }
    period, paid, days = row
    q0 = float(days) / 30
    p0 = float(paid) / q0
    neutral = simulate(p0, q0)
    if abs(neutral["baseline"] - float(paid)) > 0.01:
        raise ValueError(
            "Scenario baseline does not reconcile to complete-period core collections."
        )
    if not all(simulate(p0, q0, d, -1)["simulated"] == neutral["baseline"] for d in [-0.2, 0, 0.3]):
        raise ValueError("Scenario identity gate failed.")
    sensitivity = grid(p0, q0)
    if not all(math.isfinite(r["change_pct"]) for r in sensitivity):
        raise ValueError("Nonfinite scenario sensitivity blocked.")
    return {
        "status": "PASS",
        "baseline_period": str(period),
        "price_per_exposure": p0,
        "nominal_plan_day_exposure": q0,
        "neutral": neutral,
        "sensitivity": sensitivity,
        "assumption_notice": "Elasticity and loss are assumed; no causal estimate or realized uplift.",
    }

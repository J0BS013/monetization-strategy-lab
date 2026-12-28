from decimal import Decimal
from pathlib import Path

import duckdb
import pytest
from jinja2 import Template


def bridge(a, b, noncore=Decimal(0)):
    # Independent formula oracle; production decomposition is dbt SQL.
    matched = a.keys() & b.keys()
    q0 = sum((a[k][0] for k in matched), Decimal(0))
    q1 = sum((b[k][0] for k in matched), Decimal(0))
    v = m = p = Decimal(0)
    for k in matched:
        s0, s1 = a[k][0] / q0, b[k][0] / q1
        p0, p1 = a[k][1] / a[k][0], b[k][1] / b[k][0]
        v += (q1 - q0) * s0 * p0
        m += q1 * (s1 - s0) * p0
        p += q1 * s1 * (p1 - p0)
    new = sum((b[k][1] for k in b.keys() - a.keys()), Decimal(0))
    exited = -sum((a[k][1] for k in a.keys() - b.keys()), Decimal(0))
    return v + m + p + new + exited + noncore


@pytest.mark.parametrize(
    "a,b,noncore",
    [
        ({"a": (1, 10)}, {"a": (1, 10)}, 0),
        ({"a": (1, 10)}, {"a": (1, 12)}, 0),
        ({"a": (1, 10)}, {"a": (2, 20)}, 0),
        ({"a": (1, 10), "b": (1, 20)}, {"a": (2, 20), "b": (1, 20)}, 0),
        ({"a": (1, 10)}, {"b": (1, 20)}, -5),
        ({}, {}, 5),
    ],
)
def test_bridge_cases(a, b, noncore):
    a = {k: tuple(map(Decimal, v)) for k, v in a.items()}
    b = {k: tuple(map(Decimal, v)) for k, v in b.items()}
    expected = (
        sum((v[1] for v in b.values()), Decimal(0))
        - sum((v[1] for v in a.values()), Decimal(0))
        + Decimal(noncore)
    )
    assert abs(bridge(a, b, Decimal(noncore)) - expected) < Decimal(".000001")


@pytest.mark.parametrize(
    "a,b,noncore",
    [
        ({"a": (1, 10)}, {"a": (1, 10)}, 0),
        ({"a": (1, 10)}, {"a": (1, 12)}, 0),
        ({"a": (1, 10)}, {"a": (2, 20)}, 0),
        ({"a": (1, 10), "b": (1, 20)}, {"a": (2, 20), "b": (1, 20)}, 0),
        ({"a": (1, 10)}, {"b": (1, 20)}, -5),
        ({}, {}, 5),
    ],
)
def test_production_sql_closes_and_matches_oracle(a, b, noncore):
    # Aggregate test-only cases exercise the actual dbt model, not a second implementation.
    source = Path(__file__).resolve().parents[2] / "warehouse/models/marts/mart_pvm.sql"
    sql = Template(source.read_text(encoding="utf-8")).render(ref=lambda name: name)
    with duckdb.connect() as db:
        db.execute(
            "create table mart_pricing_segment(month_start date,duration_bucket varchar,payment_method varchar,core_collections decimal(18,2),core_plan_days bigint)"
        )
        db.execute(
            "create table mart_monthly_kpis(month_start date,complete_period boolean,recorded_payments decimal(18,2),core_collections decimal(18,2))"
        )
        for month, segments, adjustment in [("2000-01-01", a, 0), ("2000-02-01", b, noncore)]:
            total = sum(v[1] for v in segments.values())
            db.execute(
                "insert into mart_monthly_kpis values (?,true,?,?)",
                [month, total + adjustment, total],
            )
            for key, (q, c) in segments.items():
                db.execute(
                    "insert into mart_pricing_segment values (?,?,?,?,?)",
                    [month, key, "UNKNOWN", c, q * 30],
                )
        result = db.execute(sql).fetchall()
        actual = sum(row[-1] for row in result)
        a = {k: tuple(map(Decimal, v)) for k, v in a.items()}
        b = {k: tuple(map(Decimal, v)) for k, v in b.items()}
        assert actual == pytest.approx(float(bridge(a, b, Decimal(noncore))), abs=0.001)

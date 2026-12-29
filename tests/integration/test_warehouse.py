from pathlib import Path

import duckdb
import pytest

from monetization.ingest import convert
from monetization.reconcile import reconcile
from monetization.runtime import Blocked
from monetization.warehouse import dbt_build

FIXTURE = Path(__file__).parents[1] / "fixtures/transactions.csv"


def test_dbt_fixture_and_overlap(tmp_path):
    bronze = tmp_path / "bronze"
    convert(FIXTURE, "transactions", bronze, "TEST ONLY")
    labels = tmp_path / "labels"
    convert(FIXTURE.parent / "labels.csv", "labels", labels, "TEST ONLY")
    paths = [str(bronze / "**/*.parquet")]
    database = dbt_build(
        tmp_path / "run",
        paths,
        [],
        "2020-02-29",
        "2020-01-01",
        "2020-02-29",
        {"threads": 2, "memory_limit": "1GB"},
        label_sources=[
            {
                "path": str(labels / "**/*.parquet").replace("\\", "/"),
                "cohort": "TEST ONLY",
                "expiry_month": "2020-02-01",
                "as_of": None,
                "window_verified": False,
            }
        ],
    )
    with duckdb.connect(str(database)) as db:
        assert reconcile(db)["status"] == "PASS"
        assert db.execute("select count(*),count(cohort_as_of) from stg_labels").fetchone() == (
            2,
            0,
        )
        db.execute("begin")
        db.execute("insert into fct_payment select * from fct_payment limit 1")
        with pytest.raises(Blocked, match="reconciliation"):
            reconcile(db)
        db.execute("rollback")
        db.execute("begin")
        db.execute(
            "delete from mart_monthly_kpis where month_start=(select min(month_start) from mart_monthly_kpis)"
        )
        with pytest.raises(Blocked, match="reconciliation"):
            reconcile(db)
        db.execute("rollback")
        assert (
            str(
                db.execute("select sum(recorded_payments) from mart_daily_collections").fetchone()[
                    0
                ]
            )
            == "330.00"
        )
        assert db.execute("select sum(paying_members) from mart_monthly_kpis").fetchone()[0] == 3
        # Copy a physical tuple into another version: unresolved overlap MUST fail.
        import polars as pl

        frame = pl.read_parquet(str(next(bronze.rglob("*.parquet"))))
        frame.with_columns(
            pl.lit("OTHER_HASH").alias("source_hash"),
            (pl.col("bronze_key") + "OTHER").alias("bronze_key"),
        ).write_parquet(tmp_path / "overlap.parquet")
    with pytest.raises(Blocked, match="quality gate"):
        dbt_build(
            tmp_path / "bad",
            paths + [str(tmp_path / "overlap.parquet")],
            [],
            "2020-02-29",
            "2020-01-01",
            "2020-02-29",
            {"threads": 2, "memory_limit": "1GB"},
        )

from pathlib import Path

import duckdb
from jinja2 import Template

from monetization.ingest import convert
from monetization.warehouse import dbt_build


def test_proxy_boundaries_and_ambiguity(tmp_path):
    bronze = tmp_path / "bronze"
    convert(Path(__file__).parents[1] / "fixtures/states.csv", "transactions", bronze, "TEST ONLY")
    database = dbt_build(
        tmp_path / "run",
        [str(bronze / "**/*.parquet")],
        [],
        "2020-04-30",
        "2020-01-01",
        "2020-04-30",
        {"threads": 2, "memory_limit": "1GB"},
    )
    with duckdb.connect(str(database), read_only=True) as db:
        sql = (
            Path(__file__).resolve().parents[2]
            / "warehouse/models/facts/fct_renewal_opportunity.sql"
        ).read_text(encoding="utf-8")

        def rendered(partitions):
            variables = {
                "state_partitions": partitions,
                "as_of": "2020-04-30",
                "coverage_start": "2020-01-01",
                "coverage_end": "2020-04-30",
            }
            return Template(sql).render(
                ref=lambda name: name, var=lambda name, default=None: variables.get(name, default)
            )

        assert (
            db.execute(rendered(1) + " order by opportunity_key").fetchall()
            == db.execute(rendered(16) + " order by opportunity_key").fetchall()
        )
        rows = dict(
            db.execute(
                "select msno,outcome from fct_renewal_opportunity where transaction_date in (date '2020-02-01',date '2020-01-10',date '2020-04-01')"
            ).fetchall()
        )
        assert rows == {
            "TEST_EARLY": "renewed",
            "TEST_BOUNDARY": "renewed",
            "TEST_LATE": "churned",
            "TEST_CONFLICT": "unknown",
            "TEST_CANCEL": "unknown",
            "TEST_LEFT": "unknown",
            "TEST_END": "immature",
            "TEST_SHORTEN": "unknown",
        }
        assert (
            db.execute(
                "select count(*) from fct_subscription_spell where msno in ('TEST_LEFT','TEST_CONFLICT','TEST_CANCEL','TEST_SHORTEN')"
            ).fetchone()[0]
            == 0
        )
        assert (
            db.execute(
                "select event_observed from fct_subscription_spell where msno='TEST_END'"
            ).fetchone()[0]
            is False
        )

import duckdb
import pytest
from jinja2 import Template

from monetization.runtime import ROOT


@pytest.mark.parametrize("mutation", ["duplicate", "missing", "unexpected"])
@pytest.mark.parametrize("partitions", [1, 16])
def test_fact_key_multiset_rejects_each_difference(mutation, partitions):
    sql = (ROOT / "warehouse/tests/no_fact_fanout.sql").read_text()
    sql = Template(sql).render(ref=lambda name: name, var=lambda name, default: partitions)
    with duckdb.connect(":memory:") as db:
        db.execute("create table int_transaction_canonical as select 'FICTIONAL_A' bronze_key")
        db.execute("create table fct_payment as select * from int_transaction_canonical")
        assert not db.execute(sql).fetchall()
        if mutation == "duplicate":
            db.execute("insert into fct_payment select * from fct_payment")
        elif mutation == "missing":
            db.execute("delete from fct_payment")
        else:
            db.execute("insert into fct_payment values ('FICTIONAL_B')")
        assert db.execute(sql).fetchall()

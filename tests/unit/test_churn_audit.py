"""Small fictional cases covering cohort alignment and selection."""

from datetime import date

import duckdb

from monetization.churn_audit import COMPARISON, summarize


def test_churn_audit_uses_only_pre_anchor_states_and_resolved_opportunities():
    with duckdb.connect() as db:
        db.execute("""
            create table stg_labels as select * from (values
              ('A',1,'test'),('B',0,'test'),('C',1,'test'),('D',0,'test'),('E',1,'test')
            ) t(msno,is_churn,source_hash);
            create table int_user_state_day as select * from (values
              ('A',date '2020-01-01',date '2020-02-01',false,0),
              ('A',date '2020-02-03',date '2020-03-01',false,0),
              ('B',date '2020-01-02',date '2020-02-02',false,0),
              ('C',date '2020-01-03',date '2020-02-03',false,0),
              ('E',date '2020-01-05',date '2020-02-05',true,0)
            ) t(msno,transaction_date,expiry,ambiguous,is_cancel);
            create table fct_renewal_opportunity as select *, date '2020-02-01' expiry_cohort
            from (values
              ('A',date '2020-01-01',date '2020-02-01','renewed',true,date '2020-03-02',date '2020-03-02'),
              ('B',date '2020-01-02',date '2020-02-02','renewed',true,date '2020-02-15',date '2020-03-03'),
              ('C',date '2020-01-03',date '2020-02-03','immature',false,null,date '2020-03-04')
            ) t(msno,transaction_date,expiry,outcome,valid_extension,next_decision_day,deadline);
        """)
        anchor, month = date(2020, 1, 31), date(2020, 2, 1)
        result = summarize(
            db.execute(COMPARISON, ["test", anchor, month, anchor, month]).fetchall(), 5
        )
    assert result["confusion_matrix"] == {
        "true_positive": 0,
        "true_negative": 1,
        "false_positive": 0,
        "false_negative": 1,
    }
    assert result["excluded"] == {"immature": 1, "no_history_at_anchor": 1, "unreliable_anchor": 1}
    assert result["coverage"] == 0.4
    assert result["agreement"] == 0.5
    assert result["day_30"]["official_churn_on_day_30"] == 1

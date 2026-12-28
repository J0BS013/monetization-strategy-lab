"""Independent bidirectional multiset financial checks, exact DECIMAL sums."""

from monetization.runtime import Blocked

REFERENCE = """
select date_trunc('month',transaction_date)::date month_start,
 sum(actual_amount_paid)::decimal(38,2) recorded_payments,
 coalesce(sum(case when is_cancel=0 and actual_amount_paid>0 and payment_plan_days>0
 and plan_list_price>=0 then actual_amount_paid end),0)::decimal(38,2) core_collections,
 count(*) records,
 count(distinct case when is_cancel=0 and actual_amount_paid>0 then msno end) paying_members
from stg_transactions group by 1
"""


def reconcile(db):
    raw_finance = "select transaction_date,sum(actual_amount_paid)::decimal(38,2) amount,count(*) records from stg_transactions group by 1"
    fact_finance = "select transaction_date,sum(actual_amount_paid)::decimal(38,2) amount,count(*) records from fct_payment group by 1"
    fact_differences = db.execute(
        f"select count(*) from (({raw_finance} except all {fact_finance}) union all ({fact_finance} except all {raw_finance}))"
    ).fetchone()[0]
    fact_keys = db.execute(
        "select count(*) from (select bronze_key from fct_payment group by 1 having count(*)<>1)"
    ).fetchone()[0]
    actual = "select month_start,recorded_payments,core_collections,records,paying_members from mart_monthly_kpis where records>0"
    differing = db.execute(
        f"select count(*) from (({REFERENCE} except all {actual}) union all ({actual} except all {REFERENCE}))"
    ).fetchone()[0]
    segment_delta = db.execute("""select count(*) from (
       select m.month_start from mart_monthly_kpis m
       left join (select month_start,sum(recorded_payments) r,sum(core_collections) c from mart_pricing_segment group by 1) s using(month_start)
       where m.recorded_payments<>coalesce(s.r,0) or m.core_collections<>coalesce(s.c,0))""").fetchone()[
        0
    ]
    if differing or segment_delta or fact_differences or fact_keys:
        raise Blocked("Independent financial reconciliation failed.")
    return {
        "status": "PASS",
        "multiset_differing_rows": differing,
        "segment_differing_rows": segment_delta,
        "fact_differing_rows": fact_differences,
        "monetary_tolerance": "0 SMU",
        "pvm_tolerance": "0.01 SMU",
    }

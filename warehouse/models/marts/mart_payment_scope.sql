{{ config(materialized='view') }}
-- Stable private query contract for filtered period-distinct payers.
-- Dashboard queries aggregate this view and never display identifiers.
select transaction_date,msno,actual_amount_paid,plan_list_price,payment_plan_days,
       duration_bucket,payment_method,auto_renew,registered_via,
       positive_payment,core_paid,price_eligible
from {{ ref('fct_payment') }}

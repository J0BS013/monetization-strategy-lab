select date_trunc('month',transaction_date)::date month_start,
 duration_bucket,payment_method,auto_renew,registered_via,
 count(*) records, sum(actual_amount_paid)::decimal(38,2) recorded_payments,
 coalesce(sum(actual_amount_paid) filter(where core_paid),0)::decimal(38,2) core_collections,
 coalesce(sum(payment_plan_days) filter(where core_paid),0) core_plan_days,
 sum(actual_amount_paid) filter(where price_eligible) eligible_paid,
 sum(plan_list_price) filter(where price_eligible) eligible_list,
 count(*) filter(where price_eligible) eligible_records
from {{ ref('fct_payment') }} group by all

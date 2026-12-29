with eligible as (
 select *,case
   when actual_amount_paid>plan_list_price then '00 ABOVE LIST'
   when actual_amount_paid=plan_list_price then '01 AT LIST'
   when actual_amount_paid=0 then '06 ZERO PAID'
   when (plan_list_price-actual_amount_paid)/plan_list_price<=.10 then '02 GAP 0-10%'
   when (plan_list_price-actual_amount_paid)/plan_list_price<=.25 then '03 GAP 10-25%'
   when (plan_list_price-actual_amount_paid)/plan_list_price<=.50 then '04 GAP 25-50%'
   else '05 GAP 50-100%' end gap_bucket
 from {{ ref('fct_payment') }} where price_eligible
)
select date_trunc('month',transaction_date)::date month_start,
 duration_bucket,payment_method,auto_renew,registered_via,gap_bucket,
 count(*) eligible_records,sum(actual_amount_paid)::decimal(38,2) eligible_paid,
 sum(plan_list_price)::decimal(38,2) eligible_list,
 sum(plan_list_price-actual_amount_paid)::decimal(38,2) apparent_gap
from eligible group by all

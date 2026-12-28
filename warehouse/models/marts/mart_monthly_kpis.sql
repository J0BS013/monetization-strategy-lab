with base as (
select d.month_start, bool_and(d.complete_month) complete_period,
 coalesce(sum(p.actual_amount_paid),0)::decimal(38,2) recorded_payments,
 coalesce(sum(p.actual_amount_paid) filter(where p.core_paid),0)::decimal(38,2) core_collections,
 count(p.bronze_key) records, count(*) filter(where p.positive_payment) positive_payments,
 count(distinct p.msno) filter(where p.positive_payment) paying_members,
 sum(p.actual_amount_paid) filter(where p.positive_payment) positive_collections,
 sum(p.actual_amount_paid) filter(where p.positive_payment)/nullif(count(*) filter(where p.positive_payment),0) average_payment,
 sum(p.actual_amount_paid) filter(where p.positive_payment)/nullif(count(distinct p.msno) filter(where p.positive_payment),0) arppu_collections,
 sum(p.actual_amount_paid) filter(where p.price_eligible) eligible_paid,
 sum(p.plan_list_price) filter(where p.price_eligible) eligible_list,
 sum(p.actual_amount_paid) filter(where p.price_eligible)/nullif(sum(p.plan_list_price) filter(where p.price_eligible),0) price_realization,
 sum(p.plan_list_price-p.actual_amount_paid) filter(where p.price_eligible) list_paid_gap,
 count(*) filter(where p.price_eligible) price_eligible_records,
 count(*) filter(where p.price_eligible and p.actual_amount_paid<p.plan_list_price) below_list_records,
 count(*) filter(where p.price_eligible and p.actual_amount_paid>p.plan_list_price) above_list_records,
 sum(p.payment_plan_days) filter(where p.core_paid) core_plan_days,
 30*sum(p.actual_amount_paid) filter(where p.core_paid)/nullif(sum(p.payment_plan_days) filter(where p.core_paid),0) normalized_paid_price,
 count(*) filter(where p.is_auto_renew=1) auto_renew_records,
 count(*) filter(where p.is_auto_renew in (0,1)) known_auto_records,
 count(*) filter(where p.is_cancel=1) cancel_records,
 count(*) filter(where p.is_cancel in (0,1)) known_cancel_records,
 30*sum(p.plan_list_price) filter(where p.core_paid)/nullif(sum(p.payment_plan_days) filter(where p.core_paid),0) normalized_list_price
from {{ ref('dim_date') }} d left join {{ ref('fct_payment') }} p on p.transaction_date=d.date
group by d.month_start
)
select m.*,
 (m.eligible_list-m.eligible_paid)/nullif(m.eligible_list,0) apparent_discount_rate,
 m.below_list_records::double/nullif(m.price_eligible_records,0) discount_incidence_proxy,
 m.auto_renew_records::double/nullif(m.known_auto_records,0) auto_renew_share,
 m.cancel_records::double/nullif(m.known_cancel_records,0) cancel_record_share,
 case when m.complete_period then m.recorded_payments-p.recorded_payments end collections_mom_change,
 case when m.complete_period then (m.recorded_payments-p.recorded_payments)/nullif(p.recorded_payments,0) end collections_mom_rate,
 case when m.complete_period then (m.recorded_payments-y.recorded_payments)/nullif(y.recorded_payments,0) end collections_yoy_rate
from base m
left join base p on p.month_start=m.month_start-interval 1 month and p.complete_period
left join base y on y.month_start=m.month_start-interval 1 year and y.complete_period

select d.date, coalesce(sum(p.actual_amount_paid),0)::decimal(38,2) recorded_payments,
 coalesce(sum(p.actual_amount_paid) filter(where p.core_paid),0)::decimal(38,2) core_collections,
 count(p.bronze_key) records,
 count(*) filter(where p.positive_payment) positive_payments,
 count(distinct p.msno) filter(where p.positive_payment) paying_members
from {{ ref('dim_date') }} d left join {{ ref('fct_payment') }} p on p.transaction_date=d.date
group by d.date

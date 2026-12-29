with distribution as (
 select month_start,sum(eligible_records) n,sum(eligible_paid) paid,sum(eligible_list) listed
 from {{ ref('mart_price_gap_distribution') }} group by 1
)
select coalesce(m.month_start,d.month_start) month_start
from {{ ref('mart_monthly_kpis') }} m full join distribution d using(month_start)
where coalesce(m.price_eligible_records,0)<>coalesce(d.n,0)
 or coalesce(m.eligible_paid,0)<>coalesce(d.paid,0)
 or coalesce(m.eligible_list,0)<>coalesce(d.listed,0)

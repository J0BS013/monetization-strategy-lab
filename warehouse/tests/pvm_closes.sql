with actual as (
 select month_start,recorded_payments-lag(recorded_payments) over(order by month_start) delta
 from {{ ref('mart_monthly_kpis') }} where complete_period
), bridge as (select month_start,sum(amount) amount from {{ ref('mart_pvm') }} group by 1)
select a.month_start from actual a left join bridge b using(month_start)
where a.delta is not null and (b.amount is null or abs(a.delta-b.amount)>.01)

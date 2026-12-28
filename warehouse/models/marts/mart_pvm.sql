-- Sequential volume -> mix -> price. Exposure = nominal paid plan-days / 30.
with periods as (
 select month_start,lag(month_start) over(order by month_start) previous_month,
        recorded_payments,core_collections
 from {{ ref('mart_monthly_kpis') }} where complete_period
), segments as (
 select month_start,duration_bucket,payment_method,
        sum(core_collections)::double c,sum(core_plan_days)/30.0 q
 from {{ ref('mart_pricing_segment') }} group by all having sum(core_plan_days)>0
), keys as (
 select p.month_start,p.previous_month,s.duration_bucket,s.payment_method
 from periods p join segments s on s.month_start in (p.month_start,p.previous_month)
 where p.previous_month is not null group by all
), pairs as (
 select k.*,a.c c0,b.c c1,a.q q0,b.q q1 from keys k
 left join segments a on a.month_start=k.previous_month and a.duration_bucket=k.duration_bucket and a.payment_method=k.payment_method
 left join segments b on b.month_start=k.month_start and b.duration_bucket=k.duration_bucket and b.payment_method=k.payment_method
), matched as (
 select *,sum(q0) over(partition by month_start) Q_total0,
 sum(q1) over(partition by month_start) Q_total1
 from pairs where q0>0 and q1>0
), components as (
 select month_start,previous_month,duration_bucket,payment_method,'volume' component,
 (Q_total1-Q_total0)*(q0/Q_total0)*(c0/q0) amount from matched
 union all select month_start,previous_month,duration_bucket,payment_method,'mix',
 Q_total1*(q1/Q_total1-q0/Q_total0)*(c0/q0) from matched
 union all select month_start,previous_month,duration_bucket,payment_method,'price',
 Q_total1*(q1/Q_total1)*(c1/q1-c0/q0) from matched
 union all select month_start,previous_month,duration_bucket,payment_method,
 case when q0 is null then 'new' else 'exited' end,
 case when q0 is null then c1 else -c0 end from pairs where q0 is null or q1 is null
 union all
 select p.month_start,p.previous_month,'ALL','ALL','non_core',
 ((p.recorded_payments-p.core_collections)-(p0.recorded_payments-p0.core_collections))::double
 from periods p join periods p0 on p.previous_month=p0.month_start
) select * from components

-- First observed spell only; ambiguous/left-truncated entries are suppressed.
with firsts as (
 select msno,min(transaction_date) start_proxy from {{ ref('int_user_state_day') }} group by 1
), eligible as (
 select f.*,s.baseline_auto_renew,s.baseline_duration,s.baseline_below_list
 from firsts f join {{ ref('int_user_state_day') }} s on f.msno=s.msno and f.start_proxy=s.transaction_date
 where not s.ambiguous and s.is_cancel=0 and s.reliable_paid_entry and s.expiry>=s.transaction_date
 and f.start_proxy>=date '{{ var("coverage_start") }}'+interval 30 day
 and not exists(select 1 from {{ ref('int_user_state_day') }} a
                where a.msno=f.msno and (a.ambiguous or a.is_cancel=1 or a.expiry<a.transaction_date))
 and not exists(select 1 from {{ ref('fct_renewal_opportunity') }} a
                where a.msno=f.msno and a.expiry<a.previous_expiry)
), ends as (
 select e.*,min(o.deadline) filter(where o.outcome='churned')::date event_date,
 least(date '{{ var("as_of") }}',date '{{ var("coverage_end") }}') censor_date
 from eligible e left join {{ ref('fct_renewal_opportunity') }} o using(msno)
 group by all
)
select *,event_date is not null event_observed,
 date_diff('day',start_proxy,coalesce(event_date,censor_date)) duration_days,
 case when event_date is null then 'end_of_observation' else 'expiry_plus_grace' end censor_reason
from ends

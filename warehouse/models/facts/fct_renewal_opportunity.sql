-- Conservative operational proxy, NOT exact competition labels.
with ordered as (
 select *,lag(expiry) over(partition by msno order by transaction_date) previous_expiry,
 min(transaction_date) over(partition by msno) first_seen
 from {{ ref('int_user_state_day') }}
), candidates as (
 select *, md5(msno || '|' || transaction_date::varchar || '|' || coalesce(expiry::varchar,'UNKNOWN')) opportunity_key
 from ordered where expiry is distinct from previous_expiry or previous_expiry is null
), outcomes as (
 select c.*,
 expiry+interval 30 day deadline,
 exists(select 1 from {{ ref('int_user_state_day') }} s where s.msno=c.msno
        and s.transaction_date>c.transaction_date and s.transaction_date<=c.expiry+interval 30 day
        and not s.ambiguous and s.is_cancel=0 and s.expiry>c.expiry
        and s.expiry>=s.transaction_date) valid_extension,
 exists(select 1 from {{ ref('int_user_state_day') }} s where s.msno=c.msno
        and s.transaction_date<=c.expiry+interval 30 day
        and (s.ambiguous or s.is_cancel=1 or s.expiry<s.transaction_date)) unreliable_history
 from candidates c
)
select *,
 case when expiry is null or expiry<transaction_date then 'unknown'
      when deadline>least(date '{{ var("as_of") }}',date '{{ var("coverage_end") }}') then 'immature'
      when ambiguous or unreliable_history or is_cancel<>0
       or first_seen<date '{{ var("coverage_start") }}'+interval 30 day then 'unknown'
      when valid_extension then 'renewed' else 'churned' end outcome,
 date_trunc('month',expiry)::date expiry_cohort
from outcomes

-- Conservative operational proxy, NOT exact competition labels.
-- Windows avoid materializing a user-history inequality self-join at full scale.
-- Each user belongs to exactly one bounded execution partition. This changes
-- execution layout only; every user's complete as-of sequence remains together.
{% set partitions=var('state_partitions',16)|int %}
{% if partitions<1 or partitions>256 %}
  {{ exceptions.raise_compiler_error('state_partitions must be between 1 and 256') }}
{% endif %}
{% for bucket in range(partitions) %}
select * from (
with ordered as (
 select *,lag(expiry) over(partition by msno order by transaction_date) previous_expiry,
 min(transaction_date) over(partition by msno) first_seen
 from {{ ref('int_user_state_day') }}
 where hash(msno)%{{ partitions }}={{ bucket }}
), history as (
 select msno,min(transaction_date) filter(where ambiguous or is_cancel=1
      or expiry<transaction_date or expiry<previous_expiry) first_unreliable_day
 from ordered group by msno
), candidates as (
 select *, md5(msno || '|' || transaction_date::varchar || '|' || coalesce(expiry::varchar,'UNKNOWN')) opportunity_key
 from ordered where expiry is distinct from previous_expiry or previous_expiry is null
), decisions as (
 select *,lead(transaction_date) over(partition by msno order by transaction_date) next_decision_day,
 lead(expiry) over(partition by msno order by transaction_date) next_expiry
 from candidates
), outcomes as (
 select d.*,expiry+interval 30 day deadline,
 coalesce(next_decision_day<=expiry+interval 30 day and next_expiry>expiry,false) valid_extension,
 coalesce(first_unreliable_day<=expiry+interval 30 day,false) unreliable_history
 from decisions d left join history h using(msno)
)
select *,
 case when expiry is null or expiry<transaction_date then 'unknown'
      when deadline>least(date '{{ var("as_of") }}',date '{{ var("coverage_end") }}') then 'immature'
      when ambiguous or unreliable_history or is_cancel<>0
       or first_seen<date '{{ var("coverage_start") }}'+interval 30 day then 'unknown'
      when valid_extension then 'renewed' else 'churned' end outcome,
 date_trunc('month',expiry)::date expiry_cohort
from outcomes
)
{% if not loop.last %}union all{% endif %}
{% endfor %}

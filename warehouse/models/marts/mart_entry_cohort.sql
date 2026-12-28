-- Operational spell follow-up, NOT customer acquisition or unconditional population retention.
with followup as (
 select *,date_trunc('month',start_proxy)::date entry_cohort,
 age.age_months, start_proxy+age.age_months*interval 1 month horizon_date
 from {{ ref('fct_subscription_spell') }} cross join range(0,13) age(age_months)
)
select entry_cohort,age_months,count(*) eligible_first_spells,
 count(*) filter(where horizon_date<=censor_date) matured,
 count(*) filter(where horizon_date>censor_date) immature,
 count(*) filter(where horizon_date<=censor_date and (event_date is null or event_date>horizon_date)) retained,
 count(*) filter(where horizon_date<=censor_date and (event_date is null or event_date>horizon_date))::double /
 nullif(count(*) filter(where horizon_date<=censor_date),0) observed_spell_retention
from followup group by 1,2

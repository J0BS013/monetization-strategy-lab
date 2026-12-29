select opportunity_key from {{ ref('fct_renewal_opportunity') }} group by 1 having count(*)<>1
union all
select opportunity_key from {{ ref('fct_renewal_opportunity') }}
where outcome in ('churned','renewed') and deadline>date '{{ var("as_of") }}'
union all
select msno from {{ ref('fct_subscription_spell') }} where duration_days<0 or event_date>censor_date
union all
select expiry_cohort::varchar from {{ ref('mart_retention_cohort') }}
where candidates<>renewed+churned+unknown_count+immature
 or matured_unknown>unknown_count
 or churn_lower_sensitivity>churn_upper_sensitivity
 or operational_churn_rate<churn_lower_sensitivity
 or operational_churn_rate>churn_upper_sensitivity

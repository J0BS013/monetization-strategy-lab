select cohort from {{ ref('stg_labels') }} group by cohort,msno having count(*)<>1
union all
select cohort from {{ ref('stg_labels') }}
where is_churn not in (0,1) or is_churn is null or msno is null
 or (cohort_window_verified and (cohort_as_of is null or cohort_expiry_month is null))

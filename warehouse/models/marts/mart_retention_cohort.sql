select expiry_cohort,count(*) candidates,count(distinct msno) users,
 count(*) filter(where outcome='renewed') renewed,
 count(*) filter(where outcome='churned') churned,
 count(*) filter(where outcome='unknown') unknown_count,
 count(*) filter(where outcome='immature') immature,
 count(*) filter(where outcome='renewed')::double/nullif(count(*) filter(where outcome in ('renewed','churned')),0) renewal_rate,
 count(*) filter(where outcome='churned')::double/nullif(count(*) filter(where outcome in ('renewed','churned')),0) operational_churn_rate
from {{ ref('fct_renewal_opportunity') }} group by 1

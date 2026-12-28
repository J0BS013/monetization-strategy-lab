select distinct md5(coalesce(payment_plan_days::varchar,'UNKNOWN') || '|' || plan_list_price::varchar) plan_key,
       payment_plan_days, plan_list_price
from {{ ref('int_transaction_canonical') }}

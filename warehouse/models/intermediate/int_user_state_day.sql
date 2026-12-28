select msno, transaction_date,
       count(distinct membership_expire_date::varchar || '|' || coalesce(is_cancel::varchar,'UNKNOWN'))>1
         or count(*) filter(where is_cancel is null or payment_plan_days<=0 or payment_plan_days is null)>0 ambiguous,
       case when count(distinct membership_expire_date::varchar || '|' || coalesce(is_cancel::varchar,'UNKNOWN'))=1
            then min(membership_expire_date) end expiry,
       min(is_cancel) is_cancel,
       case when count(distinct is_auto_renew)=1 then min(is_auto_renew) end baseline_auto_renew,
       case when count(distinct payment_plan_days)=1 then min(payment_plan_days) end baseline_duration,
       case when count(distinct (actual_amount_paid<plan_list_price))=1 then bool_or(actual_amount_paid<plan_list_price) end baseline_below_list,
       bool_or(is_cancel=0 and actual_amount_paid>0 and payment_plan_days>0) reliable_paid_entry,
       count(*) physical_records
from {{ ref('int_transaction_canonical') }} group by msno,transaction_date

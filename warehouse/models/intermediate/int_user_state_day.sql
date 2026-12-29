select msno, transaction_date,
       (min(membership_expire_date)<>max(membership_expire_date)
          or min(coalesce(is_cancel,-1))<>max(coalesce(is_cancel,-1)))
         or count(*) filter(where is_cancel is null or payment_plan_days<=0 or payment_plan_days is null)>0 ambiguous,
       case when min(membership_expire_date)=max(membership_expire_date)
            and min(coalesce(is_cancel,-1))=max(coalesce(is_cancel,-1))
            then min(membership_expire_date) end expiry,
       min(is_cancel) is_cancel,
       case when min(is_auto_renew)=max(is_auto_renew) and count(is_auto_renew)=count(*) then min(is_auto_renew) end baseline_auto_renew,
       case when min(payment_plan_days)=max(payment_plan_days) and count(payment_plan_days)=count(*) then min(payment_plan_days) end baseline_duration,
       case when min(actual_amount_paid<plan_list_price)=max(actual_amount_paid<plan_list_price) then bool_or(actual_amount_paid<plan_list_price) end baseline_below_list,
       bool_or(is_cancel=0 and actual_amount_paid>0 and payment_plan_days>0) reliable_paid_entry,
       count(*) physical_records
from {{ ref('int_transaction_canonical') }} group by msno,transaction_date

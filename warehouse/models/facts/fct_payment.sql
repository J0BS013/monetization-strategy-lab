select t.*,
       md5(coalesce(payment_plan_days::varchar,'UNKNOWN') || '|' || plan_list_price::varchar) plan_key,
       coalesce(m.registered_via::varchar,'UNKNOWN') registered_via,
       coalesce(m.source_match,false) member_matched,
       is_cancel=0 and actual_amount_paid>0 positive_payment,
       coalesce(is_cancel=0 and actual_amount_paid>0 and payment_plan_days>0 and plan_list_price>=0,false) core_paid,
       coalesce(is_cancel=0 and actual_amount_paid>=0 and payment_plan_days>0 and plan_list_price>0,false) price_eligible,
       case when payment_plan_days<=0 or payment_plan_days is null then 'UNKNOWN'
            when payment_plan_days<30 then '01-29' when payment_plan_days=30 then '30'
            when payment_plan_days<=90 then '31-90' else '91+' end duration_bucket,
       coalesce(payment_method_id::varchar,'UNKNOWN') payment_method,
       coalesce(is_auto_renew::varchar,'UNKNOWN') auto_renew
from {{ ref('int_transaction_canonical') }} t
left join {{ ref('dim_member') }} m using(msno)

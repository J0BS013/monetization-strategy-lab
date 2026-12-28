with raw as (select transaction_date d,sum(actual_amount_paid) a,count(*) n from {{ ref('stg_transactions') }} group by 1),
fact as (select transaction_date d,sum(actual_amount_paid) a,count(*) n from {{ ref('fct_payment') }} group by 1)
select coalesce(raw.d,fact.d) d from raw full join fact using(d)
where raw.a is distinct from fact.a or raw.n is distinct from fact.n

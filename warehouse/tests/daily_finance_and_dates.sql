select d.date from {{ ref('dim_date') }} d
left join {{ ref('mart_daily_collections') }} m using(date) where m.date is null
union all
select m.date from {{ ref('mart_daily_collections') }} m
where m.recorded_payments <> coalesce((select sum(p.actual_amount_paid) from {{ ref('fct_payment') }} p where p.transaction_date=m.date),0)
union all
select transaction_date from {{ ref('fct_payment') }}
where transaction_date not in (select date from {{ ref('dim_date') }})

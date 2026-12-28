select * from read_parquet({{ var('transactions_paths') }}, union_by_name=true, hive_partitioning=false)
where transaction_date <= date '{{ var("as_of") }}'

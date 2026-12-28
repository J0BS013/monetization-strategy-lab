{% if var('members_paths', []) %}
select * from read_parquet({{ var('members_paths') }}, union_by_name=true, hive_partitioning=false)
{% else %}
select null::varchar msno, null::bigint city, null::bigint registered_via,
       null::date registration_init_time, null::varchar tuple_hash where false
{% endif %}

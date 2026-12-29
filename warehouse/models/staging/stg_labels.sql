-- Cohort dates are source metadata, not fields invented on customer records.
-- No downstream outcome validation may use an unverified as-of window.
{% if var('label_sources',[]) %}
{% for label in var('label_sources') %}
select msno,is_churn,source_hash,source_version,
 '{{ label.cohort|replace("'","''") }}'::varchar cohort,
 {% if label.expiry_month %}date '{{ label.expiry_month }}'{% else %}null::date{% endif %} cohort_expiry_month,
 {% if label.as_of %}date '{{ label.as_of }}'{% else %}null::date{% endif %} cohort_as_of,
 {{ 'true' if label.window_verified else 'false' }} cohort_window_verified
from read_parquet('{{ label.path|replace("'","''") }}',hive_partitioning=false)
{% if not loop.last %}union all{% endif %}
{% endfor %}
{% else %}
select null::varchar msno,null::integer is_churn,null::varchar source_hash,
 null::varchar source_version,null::varchar cohort,null::date cohort_expiry_month,
 null::date cohort_as_of,false cohort_window_verified where false
{% endif %}

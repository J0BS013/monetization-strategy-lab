-- Exact signed multiset equality, bounded by deterministic complete-key shards.
-- Hashes select shards only; equality/grouping always uses the full bronze key.
{% set partitions = var('state_partitions', 16) | int %}
{% for part in range(partitions) %}
{% if not loop.first %} union all {% endif %}
select bronze_key from (
 select bronze_key,1 balance from {{ ref('int_transaction_canonical') }}
 where hash(bronze_key)%{{ partitions }}={{ part }}
 union all
 select bronze_key,-1 balance from {{ ref('fct_payment') }}
 where hash(bronze_key)%{{ partitions }}={{ part }}
) physical_keys
group by bronze_key having sum(balance)<>0
{% endfor %}

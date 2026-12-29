select tuple_hash from {{ ref('stg_transactions') }}
group by tuple_hash having min(source_hash)<>max(source_hash)

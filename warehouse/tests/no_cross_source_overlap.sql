select tuple_hash from {{ ref('stg_transactions') }}
group by tuple_hash having count(distinct source_hash)>1

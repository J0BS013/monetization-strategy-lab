select msno,
    case when min(tuple_hash)=max(tuple_hash) then min(city) end city,
    case when min(tuple_hash)=max(tuple_hash) then min(registered_via) end registered_via,
    min(tuple_hash)<>max(tuple_hash) conflicting_snapshot,
    true source_match
from {{ ref('stg_members') }} group by msno

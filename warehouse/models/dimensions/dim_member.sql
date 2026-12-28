select msno,
    case when count(distinct tuple_hash)=1 then min(city) end city,
    case when count(distinct tuple_hash)=1 then min(registered_via) end registered_via,
    count(distinct tuple_hash)>1 conflicting_snapshot,
    true source_match
from {{ ref('stg_members') }} group by msno

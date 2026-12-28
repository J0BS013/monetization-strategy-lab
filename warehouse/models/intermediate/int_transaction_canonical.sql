-- Retain within-file multiplicity. Cross-source overlap blocks build via singular test.
select *, 'retained_physical_row'::varchar duplicate_rationale
from {{ ref('stg_transactions') }}

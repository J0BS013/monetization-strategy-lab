select bronze_key from {{ ref('fct_payment') }} group by bronze_key having count(*)<>1
union all
(select bronze_key from {{ ref('int_transaction_canonical') }}
except all select bronze_key from {{ ref('fct_payment') }})
union all
(select bronze_key from {{ ref('fct_payment') }}
except all select bronze_key from {{ ref('int_transaction_canonical') }})

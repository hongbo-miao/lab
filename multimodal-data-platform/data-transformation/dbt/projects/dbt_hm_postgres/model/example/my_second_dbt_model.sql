-- Use the `ref` function to select from other models

select *  -- noqa: AM04
from {{ ref('my_first_dbt_model') }}
where id = 1

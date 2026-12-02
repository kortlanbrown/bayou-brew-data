select
    *,
    list_price - unit_cost                               as unit_margin,
    round(safe_divide(list_price - unit_cost, list_price), 3) as margin_pct
from {{ ref('stg_products') }}

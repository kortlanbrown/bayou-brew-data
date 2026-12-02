select
    product_id,
    trim(name)                         as product_name,
    category,
    size,
    cast(price as numeric)             as list_price,
    cast(unit_cost as numeric)         as unit_cost,
    is_seasonal,
    season_start_month,
    season_end_month
from {{ source('raw', 'products') }}

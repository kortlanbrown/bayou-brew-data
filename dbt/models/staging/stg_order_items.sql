select
    order_item_id,
    order_id,
    product_id,
    quantity,
    cast(unit_price as numeric)                                   as unit_price,
    cast(discount as numeric)                                     as discount,
    cast(unit_price as numeric) * quantity                        as gross_amount,
    cast(unit_price as numeric) * quantity - cast(discount as numeric) as net_amount
from {{ source('raw', 'order_items') }}

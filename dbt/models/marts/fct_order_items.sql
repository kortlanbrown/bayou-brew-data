-- One row per product sold, with revenue, cost and margin.
select
    oi.order_item_id,
    oi.order_id,
    o.order_date,
    o.location_id,
    o.customer_id,
    oi.product_id,
    oi.quantity,
    oi.unit_price,
    oi.discount,
    if(o.is_refunded, 0, oi.net_amount)                      as revenue,
    if(o.is_refunded, 0, oi.quantity * p.unit_cost)          as cost,
    if(o.is_refunded, 0, oi.net_amount - oi.quantity * p.unit_cost) as gross_profit
from {{ ref('stg_order_items') }} oi
join {{ ref('stg_orders') }} o using (order_id)
join {{ ref('stg_products') }} p using (product_id)

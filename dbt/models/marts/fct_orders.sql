-- One row per order, with totals rolled up from its line items.
with items as (
    select
        order_id,
        sum(quantity)      as item_count,
        sum(gross_amount)  as gross_amount,
        sum(discount)      as discount_amount,
        sum(net_amount)    as net_amount
    from {{ ref('stg_order_items') }}
    group by order_id
)

select
    o.order_id,
    o.order_ts,
    o.order_date,
    o.order_hour,
    o.daypart,
    o.location_id,
    o.employee_id,
    o.customer_id,
    o.is_guest,
    o.channel,
    o.payment_type,
    o.status,
    o.is_refunded,
    i.item_count,
    i.gross_amount,
    i.discount_amount,
    -- refunded orders count as zero revenue
    if(o.is_refunded, 0, i.net_amount) as revenue
from {{ ref('stg_orders') }} o
join items i using (order_id)

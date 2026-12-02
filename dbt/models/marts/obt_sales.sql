-- "One big table" for Looker Studio: every product sold with all the context
-- a dashboard needs, so the report connects to a single source.
select
    f.order_item_id,
    f.order_id,
    o.order_ts,
    f.order_date,
    d.year_month,
    d.month_name,
    d.week_start,
    d.day_name,
    d.is_weekend,
    o.order_hour,
    o.daypart,
    o.channel,
    o.payment_type,
    o.status,
    o.is_refunded,
    o.is_guest,
    l.location_name,
    l.city,
    l.neighborhood,
    e.employee_name,
    e.role                    as employee_role,
    c.customer_name,
    c.customer_segment,
    c.loyalty_member,
    p.product_name,
    p.category                as product_category,
    p.is_seasonal,
    f.quantity,
    f.unit_price,
    f.discount,
    f.revenue,
    f.cost,
    f.gross_profit
from {{ ref('fct_order_items') }} f
join {{ ref('fct_orders') }} o       using (order_id)
join {{ ref('dim_date') }} d         on f.order_date = d.date_day
join {{ ref('dim_location') }} l     on f.location_id = l.location_id
join {{ ref('dim_product') }} p      on f.product_id = p.product_id
left join {{ ref('dim_employee') }} e on o.employee_id = e.employee_id
left join {{ ref('dim_customer') }} c on f.customer_id = c.customer_id

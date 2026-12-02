-- Order-level revenue must equal the sum of its line items (to the cent).
-- Returns rows only when something doesn't tie out, which fails the test.
select
    o.order_id,
    o.revenue                      as order_revenue,
    sum(i.revenue)                 as item_revenue
from {{ ref('fct_orders') }} o
join {{ ref('fct_order_items') }} i using (order_id)
group by 1, 2
having abs(o.revenue - sum(i.revenue)) > 0.01

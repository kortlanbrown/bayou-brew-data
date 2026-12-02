-- Customer profile + lifetime behavior and a simple segment.
with stats as (
    select
        customer_id,
        min(order_date)  as first_order_date,
        max(order_date)  as last_order_date,
        count(*)         as lifetime_orders,
        sum(revenue)     as lifetime_revenue
    from {{ ref('fct_orders') }}
    where customer_id is not null
    group by customer_id
),

latest as (
    select max(order_date) as as_of from {{ ref('fct_orders') }}
)

select
    c.*,
    l.location_name                         as home_location,
    s.first_order_date,
    s.last_order_date,
    coalesce(s.lifetime_orders, 0)          as lifetime_orders,
    coalesce(s.lifetime_revenue, 0)         as lifetime_revenue,
    date_diff(latest.as_of, s.last_order_date, day) as days_since_last_order,
    case
        when s.customer_id is null                                     then 'No Orders'
        when date_diff(latest.as_of, s.last_order_date, day) > 60      then 'Lapsed'
        when s.lifetime_orders >= 120                                  then 'VIP'
        when s.lifetime_orders >= 40                                   then 'Regular'
        else 'Occasional'
    end                                     as customer_segment
from {{ ref('stg_customers') }} c
cross join latest
left join stats s using (customer_id)
left join {{ ref('stg_locations') }} l on c.home_location_id = l.location_id

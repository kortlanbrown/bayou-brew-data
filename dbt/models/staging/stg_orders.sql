select
    order_id,
    order_ts,
    date(order_ts)                          as order_date,
    extract(hour from order_ts)             as order_hour,
    case
        when extract(hour from order_ts) < 11 then 'Morning'
        when extract(hour from order_ts) < 14 then 'Midday'
        when extract(hour from order_ts) < 17 then 'Afternoon'
        else 'Evening'
    end                                     as daypart,
    location_id,
    employee_id,
    customer_id,
    customer_id is null                     as is_guest,
    channel,
    payment_type,
    status,
    status = 'Refunded'                     as is_refunded
from {{ source('raw', 'orders') }}

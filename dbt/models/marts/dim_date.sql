with bounds as (
    select min(order_date) as start_date, max(order_date) as end_date
    from {{ ref('stg_orders') }}
)

select
    d                                         as date_day,
    extract(year from d)                      as year,
    extract(quarter from d)                   as quarter,
    extract(month from d)                     as month,
    format_date('%b', d)                      as month_name,
    format_date('%Y-%m', d)                   as year_month,
    date_trunc(d, week(monday))               as week_start,
    format_date('%A', d)                      as day_name,
    extract(dayofweek from d) in (1, 7)       as is_weekend
from bounds, unnest(generate_date_array(start_date, end_date)) as d

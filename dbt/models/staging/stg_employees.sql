select
    employee_id,
    initcap(trim(first_name)) || ' ' || initcap(trim(last_name)) as employee_name,
    location_id,
    role,
    hire_date,
    cast(hourly_rate as numeric) as hourly_rate
from {{ source('raw', 'employees') }}

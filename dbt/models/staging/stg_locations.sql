select
    location_id,
    trim(name)          as location_name,
    trim(neighborhood)  as neighborhood,
    trim(city)          as city,
    opened_date,
    seats
from {{ source('raw', 'locations') }}

select
    e.*,
    l.location_name
from {{ ref('stg_employees') }} e
left join {{ ref('stg_locations') }} l using (location_id)

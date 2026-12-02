-- Cleans the messy contact data that comes out of the point-of-sale system:
--   emails  → trimmed + lowercase
--   phones  → digits only, then formatted as (225) 555-0123
with src as (
    select
        *,
        regexp_replace(coalesce(phone, ''), r'[^0-9]', '') as phone_digits
    from {{ source('raw', 'customers') }}
),

normalized as (
    select
        *,
        case
            when length(phone_digits) = 11 and starts_with(phone_digits, '1') then substr(phone_digits, 2)
            else phone_digits
        end as phone10
    from src
)

select
    customer_id,
    initcap(trim(first_name))                              as first_name,
    initcap(trim(last_name))                               as last_name,
    initcap(trim(first_name)) || ' ' || initcap(trim(last_name)) as customer_name,
    lower(trim(email))                                     as email,
    case
        when length(phone10) = 10
            then '(' || substr(phone10, 1, 3) || ') ' || substr(phone10, 4, 3) || '-' || substr(phone10, 7, 4)
    end                                                    as phone,
    signup_date,
    loyalty_member,
    home_location_id
from normalized

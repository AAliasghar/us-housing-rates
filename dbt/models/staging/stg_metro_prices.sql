-- FHFA's house price index per metro area and quarter. An index has no unit; only its
-- changes mean something. Quarters with too few sales are left out.

select
    metro_code,
    metro_name,
    year,
    quarter,
    price_index
from {{ source('raw', 'fhfa_metro_prices') }}
where price_index is not null

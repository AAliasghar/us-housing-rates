-- The raw observations with the columns the models use. A blank value stays NULL.

select
    series_id,
    date,
    value,
    loaded_at
from {{ source('raw', 'fred_observations') }}

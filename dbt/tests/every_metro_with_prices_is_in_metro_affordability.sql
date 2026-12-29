-- Warns, without failing the build, about every metro area that has house prices but is
-- missing from the final table: no survey, another name, or a missing quarter
-- in the survey year or right now.

{{ config(severity='warn') }}

select distinct
    prices.metro_code,
    prices.metro_name
from {{ ref('stg_metro_prices') }} as prices
left join {{ ref('metro_affordability') }} as final
    on final.metro_code = prices.metro_code
where final.metro_code is null

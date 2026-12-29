-- One row per metro area: what a typical home costs now, and what a typical household earns.
-- The newest Census survey gives the price level in dollars; FHFA's index moves it to the
-- newest quarter. Income and rent stay as surveyed: nothing here moves them forward.

with estimates as (
    select * from {{ ref('stg_metro_estimates') }}
    where year = (select max(year) from {{ ref('stg_metro_estimates') }})
),

growth as (
    select * from {{ ref('int_metro_price_growth') }}
)

select
    growth.metro_code,
    growth.metro_name,
    estimates.year as survey_year,
    growth.price_year,
    growth.price_quarter,
    growth.growth as price_growth,
    round(estimates.home_value * growth.growth) as home_price,
    estimates.home_value,
    estimates.home_value_margin,
    estimates.household_income,
    estimates.household_income_margin,
    estimates.rent,
    estimates.rent_margin
from growth
inner join estimates
    on estimates.metro_code = growth.metro_code
    and estimates.year = growth.survey_year
    -- The code alone is not enough: metro areas are redrawn every few years, and FHFA and
    -- Census could use different versions. A different name means a different area.
    and estimates.metro_name = growth.metro_name
where estimates.home_value is not null
  and estimates.household_income is not null

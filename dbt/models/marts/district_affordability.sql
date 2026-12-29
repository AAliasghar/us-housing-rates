-- One row per district of a metro area: what a typical home was worth in the survey year, and
-- what a typical household earned. There is no official price index per district, so nothing
-- here moves the home value to the newest quarter, unlike in metro_affordability.

with estimates as (
    select * from {{ ref('stg_district_estimates') }}
    where year = (select max(year) from {{ ref('stg_district_estimates') }})
)

select
    homes.metro_code,
    estimates.district_code,
    estimates.district_name,
    estimates.year as survey_year,
    estimates.home_value,
    estimates.home_value_margin,
    estimates.household_income,
    estimates.household_income_margin
from estimates
-- Which metro area holds the district. npm run map in web/ writes this list from the shapes.
inner join {{ ref('district_metros') }} as homes
    on homes.district_code = estimates.district_code
-- A metro area that is missing from the page has no place for its districts.
inner join {{ ref('metro_affordability') }} as metros
    on metros.metro_code = homes.metro_code
-- Census writes 3,000,001 for every home value above 3 million, and 250,001 for every income
-- above 250,000. Those are limits, not values, so such a district is left out. So is a blank one.
where estimates.home_value <= 3000000
  and estimates.household_income <= 250000

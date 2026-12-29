-- Census estimates per district, turned from one row per measure into one row per district and year.

select
    district_code,
    district_name,
    year,
    max(estimate) filter (where measure = 'home_value') as home_value,
    max(margin_of_error) filter (where measure = 'home_value') as home_value_margin,
    max(estimate) filter (where measure = 'household_income') as household_income,
    max(margin_of_error) filter (where measure = 'household_income') as household_income_margin
from {{ source('raw', 'acs_district_estimates') }}
group by district_code, district_name, year

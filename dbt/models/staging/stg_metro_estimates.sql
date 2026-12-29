-- Census estimates, turned from one row per measure into one row per metro area and year.

select
    metro_code,
    metro_name,
    year,
    max(estimate) filter (where measure = 'home_value') as home_value,
    max(margin_of_error) filter (where measure = 'home_value') as home_value_margin,
    max(estimate) filter (where measure = 'household_income') as household_income,
    max(margin_of_error) filter (where measure = 'household_income') as household_income_margin,
    max(estimate) filter (where measure = 'rent') as rent,
    max(margin_of_error) filter (where measure = 'rent') as rent_margin
from {{ source('raw', 'acs_metro_estimates') }}
group by metro_code, metro_name, year

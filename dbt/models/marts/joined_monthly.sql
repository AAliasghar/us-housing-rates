-- House prices and the monthly mortgage rate side by side, one row per month.
-- An inner join, like pipeline.transform.join_series: only months both series have.

with monthly as (
    select * from {{ ref('int_observations_monthly') }}
),

house_prices as (
    select date, value from monthly where series_id = 'HPIPONM226S'
),

mortgage_rate as (
    select date, value from monthly where series_id = 'MORTGAGE30US'
)

select
    house_prices.date,
    house_prices.value as house_prices,
    mortgage_rate.value as mortgage_rate
from house_prices
inner join mortgage_rate
    on mortgage_rate.date = house_prices.date

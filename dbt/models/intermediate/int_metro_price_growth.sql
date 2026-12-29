-- How much house prices have changed since the average of a survey year, per metro area.
-- Example: the index was 300 on average in 2025 and is 306 in the newest quarter, so the
-- growth is 1.02. Census asks people all through the year, so the year's average is the
-- fair starting point. A year with a missing quarter has no fair average and is left out.

with prices as (
    select * from {{ ref('stg_metro_prices') }}
),

yearly as (
    select
        metro_code,
        year,
        avg(price_index) as average_index
    from prices
    group by metro_code, year
    having count(*) = 4
),

-- One newest quarter for the whole file. A metro area with too few sales in that quarter is
-- left out, so an old price is never shown as a current one.
newest_quarter as (
    select year, quarter
    from prices
    order by year desc, quarter desc
    limit 1
),

newest as (
    select prices.*
    from prices
    inner join newest_quarter
        on newest_quarter.year = prices.year
        and newest_quarter.quarter = prices.quarter
)

select
    newest.metro_code,
    newest.metro_name,
    yearly.year as survey_year,
    newest.year as price_year,
    newest.quarter as price_quarter,
    newest.price_index / yearly.average_index as growth
from newest
inner join yearly
    on yearly.metro_code = newest.metro_code

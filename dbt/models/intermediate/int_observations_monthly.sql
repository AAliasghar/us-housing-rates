-- One row per series and month, built only from values that passed every rule.
-- Same result as pipeline.transform.to_monthly: blanks are skipped, and a month of only
-- blanks keeps its row with a NULL value and 0 observations.

select
    series_id,
    date_trunc('month', date)::date as date,
    avg(value) as value,
    count(value) as observations
from {{ ref('int_observations_checked') }}
where failed_rule is null
group by series_id, date_trunc('month', date)::date

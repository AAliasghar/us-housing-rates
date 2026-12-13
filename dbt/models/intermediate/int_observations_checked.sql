-- Every observation with the first rule it fails, or NULL when it passes.
-- A NULL value (a blank in FRED) is not an error: a comparison with NULL is never true,
-- so blanks pass and are skipped later by avg() and count(value).

with observations as (
    select * from {{ ref('stg_fred_observations') }}
),

rules as (
    select * from {{ ref('series_rules') }}
)

select
    observations.series_id,
    observations.date,
    observations.value,
    observations.loaded_at,
    case
        when rules.series_id is null then 'no rule for this series'
        -- TODO(step 14, yours): two WHEN lines, using rules.min_value and rules.max_value:
        --   value below min_value -> 'below min_value'
        --   value above max_value -> 'above max_value'
    end as failed_rule
from observations
left join rules
    on rules.series_id = observations.series_id

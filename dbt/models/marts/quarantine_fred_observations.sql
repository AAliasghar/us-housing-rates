-- Every observation kept out of the monthly tables, with the rule it failed, so each
-- exclusion can be audited and explained instead of disappearing silently.

select
    series_id,
    date,
    value,
    failed_rule,
    loaded_at
from {{ ref('int_observations_checked') }}
where failed_rule is not null

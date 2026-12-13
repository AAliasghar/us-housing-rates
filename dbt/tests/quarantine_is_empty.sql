-- Warns, without failing the build, whenever an observation is quarantined, so a new
-- exclusion is seen in the dbt output and can be checked.

{{ config(severity='warn') }}

select *
from {{ ref('quarantine_fred_observations') }}

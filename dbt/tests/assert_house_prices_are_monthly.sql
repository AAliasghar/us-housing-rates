-- House prices must be monthly (dated the 1st). join_series raises on this in Python; here a
-- weekly or daily row would be averaged into its month without anyone noticing.

select *
from {{ ref('stg_fred_observations') }}
where series_id = 'HPIPONM226S'
  and extract(day from date) <> 1

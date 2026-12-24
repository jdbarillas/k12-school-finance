-- Federal, state and local revenue should add up to total revenue for every district.
select district_year_id
from {{ ref('stg_census__district_finance') }}
where total_revenue <> federal_revenue + state_revenue + local_revenue

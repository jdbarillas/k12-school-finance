{% set amounts = [
    'total_revenue', 'federal_revenue', 'state_revenue', 'local_revenue',
    'total_expenditure', 'current_spending', 'capital_outlay', 'other_expenditure',
    'debt_outstanding', 'cash_and_securities',
] %}

with source as (

    select * from {{ source('census', 'census_state_totals') }}

)

select
    _source_year || '-' || geographic_area as state_year_id,
    cast(_source_year as integer) as fiscal_year,
    geographic_area as area_name,
    geographic_area = 'United States' as is_national_total,
    {% for amount in amounts %}
    -- (X) means "not applicable": DC has no state revenue, for example.
    {{ thousands_to_dollars("nullif(" ~ amount ~ ", '(X)')") }} as {{ amount }}{{ "," if not loop.last }}
    {% endfor %}
from source

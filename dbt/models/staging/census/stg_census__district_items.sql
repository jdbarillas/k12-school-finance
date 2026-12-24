with source as (

    select * from {{ source('census', 'census_district_items') }}

)

-- The file has about 180 columns. These are the ones the summary finance file does not have and the
-- marts need.
select
    _source_year || '-' || ncesid as district_year_id,
    cast(_source_year as integer) as fiscal_year,
    ncesid as nces_district_id,
    {{ thousands_to_dollars('nonelsec') }} as nonelementary_secondary_spending,
    {{ thousands_to_dollars('v91') }} as payments_to_private_schools,
    {{ thousands_to_dollars('v92') }} as payments_to_charter_schools,
    {{ thousands_to_dollars('q11') }} as payments_to_other_school_systems
from source

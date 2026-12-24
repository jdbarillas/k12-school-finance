with source as (

    select * from {{ source('census', 'census_district_flags') }}

)

-- The file has one flag per data item. Only the enrollment flag is used so far.
select
    _source_year || '-' || ncesid as district_year_id,
    cast(_source_year as integer) as fiscal_year,
    ncesid as nces_district_id,
    fl_v33 as enrollment_flag
from source

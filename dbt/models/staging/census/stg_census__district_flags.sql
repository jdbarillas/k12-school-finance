with source as (

    select * from {{ source('census', 'census_district_flags') }}

)

-- The file has one flag per data item. Only the enrollment flag is used so far.
select
    cast(_source_year as varchar) || '-' || coalesce(pid6, idcensus) as district_year_id,
    cast(_source_year as integer) as fiscal_year,
    coalesce(pid6, idcensus) as census_district_id,
    fl_v33 as enrollment_flag
from source

with source as (

    select * from {{ source('urban', 'urban_district_poverty') }}

)

select
    year || '-' || lpad(leaid, 7, '0') as district_saipe_year_id,
    -- Not converted to a fiscal year yet: how to pair SAIPE with finance data is still open.
    cast(year as integer) as saipe_year,
    lpad(leaid, 7, '0') as nces_district_id,
    district_name,
    lpad(fips, 2, '0') as state_fips,
    {{ urban_count('est_population_total') }} as population,
    {{ urban_count('est_population_5_17') }} as school_age_population,
    {{ urban_count('est_population_5_17_poverty') }} as school_age_population_in_poverty
from source

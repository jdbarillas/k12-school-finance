with source as (

    select * from {{ source('urban', 'urban_district_directory') }}

)

select
    cast(cast(year as integer) + 1 as varchar) || '-' || lpad(leaid, 7, '0') as district_year_id,
    -- Urban labels a school year by its fall; Census labels a fiscal year by its end.
    cast(year as integer) + 1 as fiscal_year,
    lpad(leaid, 7, '0') as nces_district_id,
    lea_name as district_name,
    lpad(fips, 2, '0') as state_fips,
    lpad(county_code, 5, '0') as county_fips,
    cast(agency_type as integer) as agency_type_code,
    cast(urban_centric_locale as integer) as locale_code,
    cast(latitude as double precision) as latitude,
    cast(longitude as double precision) as longitude,
    {{ urban_count('number_of_schools') }} as number_of_schools,
    {{ urban_count('enrollment') }} as enrollment,
    {{ urban_count('spec_ed_students') }} as special_education_students,
    {{ urban_count('english_language_learners') }} as english_learner_students,
    cast(teachers_total_fte as double precision) as teachers_fte
from source
-- Five rows hold only an ID: no name, state or agency type.
where agency_type is not null

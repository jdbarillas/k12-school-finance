with finance as (

    select
        *,
        row_number() over (partition by nces_district_id order by fiscal_year desc) as recency,
        min(fiscal_year) over (partition by nces_district_id) as first_fiscal_year
    from {{ ref('int_district_finance') }}

),

directory as (

    select * from {{ ref('stg_urban__district_directory') }}

)

-- One row per district, described as of its latest year in the finance survey.
select
    finance.nces_district_id,
    finance.district_name,
    finance.state_fips,
    states.state_abbreviation,
    states.state_name,
    finance.county_fips,
    school_levels.school_level,
    agency_types.agency_type,
    locales.locale,
    directory.latitude,
    directory.longitude,
    finance.first_fiscal_year,
    finance.fiscal_year as last_fiscal_year
from finance
left join directory on finance.district_year_id = directory.district_year_id
left join {{ ref('states') }} as states on finance.state_fips = states.state_fips
left join {{ ref('school_levels') }} as school_levels
    on finance.school_level_code = school_levels.school_level_code
left join {{ ref('agency_types') }} as agency_types
    on directory.agency_type_code = agency_types.agency_type_code
left join {{ ref('locales') }} as locales on directory.locale_code = locales.locale_code
where finance.recency = 1

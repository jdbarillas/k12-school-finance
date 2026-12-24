with source as (

    select
        cast(year as integer) + 1 as fiscal_year,
        lpad(leaid, 7, '0') as nces_district_id,
        cast(race as integer) as race_code,
        {{ urban_count('enrollment') }} as enrollment
    from {{ source('urban', 'urban_district_enrollment_race') }}

),

with_totals as (

    select
        *,
        max(case when race_code = 99 then enrollment end)
            over (partition by fiscal_year, nces_district_id) as district_enrollment,
        sum(case when race_code <> 99 then enrollment else 0 end)
            over (partition by fiscal_year, nces_district_id) as sum_of_races
    from source

),

flagged as (

    select
        *,
        -- The source stores missing race data as 0. Every group at 0 is only believable when the
        -- district's total is also 0.
        sum_of_races = 0 and coalesce(district_enrollment, 1) > 0 as is_race_missing
    from with_totals

)

select
    cast(fiscal_year as varchar) || '-' || nces_district_id || '-' || cast(race_code as varchar)
        as district_year_race_id,
    fiscal_year,
    nces_district_id,
    race_code,
    case when not is_race_missing then enrollment end as enrollment,
    district_enrollment,
    is_race_missing
from flagged
-- The total is a column here, not a row, so summing enrollment cannot count students twice.
where race_code <> 99

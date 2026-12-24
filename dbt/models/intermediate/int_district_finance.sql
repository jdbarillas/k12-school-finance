with finance as (

    select * from {{ ref('stg_census__district_finance') }}

),

flags as (

    select * from {{ ref('stg_census__district_flags') }}

)

select
    finance.*,
    flags.enrollment_flag,
    -- M = missing, N = not applicable. A zero with any other flag is a real zero, such as a
    -- service agency with no students of its own.
    case
        when finance.enrollment_as_published = 0 and flags.enrollment_flag in ('M', 'N') then null
        else finance.enrollment_as_published
    end as enrollment
from finance
left join flags on finance.district_year_id = flags.district_year_id

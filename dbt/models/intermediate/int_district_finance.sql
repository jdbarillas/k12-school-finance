with finance as (

    select * from {{ ref('stg_census__district_finance') }}

),

flags as (

    select * from {{ ref('stg_census__district_flags') }}

),

items as (

    select * from {{ ref('stg_census__district_items') }}

)

select
    finance.*,
    flags.enrollment_flag,
    -- M = missing, N = not applicable. A zero with any other flag is a real zero, such as a
    -- service agency with no students of its own.
    case
        when finance.enrollment_as_published = 0 and flags.enrollment_flag in ('M', 'N') then null
        else finance.enrollment_as_published
    end as enrollment,

    items.nonelementary_secondary_spending,
    items.payments_to_private_schools,
    items.payments_to_charter_schools,
    items.payments_to_other_school_systems,

    -- Census's per-pupil definition: leave out programs that are not elementary-secondary, and
    -- students who are not in this district's enrollment.
    finance.current_spending
    - items.nonelementary_secondary_spending
    - items.payments_to_private_schools
    - items.payments_to_charter_schools as current_spending_for_per_pupil
from finance
left join flags on finance.district_year_id = flags.district_year_id
left join items on finance.district_year_id = items.district_year_id

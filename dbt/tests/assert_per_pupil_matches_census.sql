-- Our per-pupil figure should reproduce the one Census publishes for each district. Census rounds
-- to the dollar, so allow $1 or 1%, whichever is larger.
select
    marts.district_year_id,
    marts.enrollment,
    marts.current_spending_per_pupil,
    finance.published_current_spending_per_pupil
from {{ ref('fct_district_finance') }} as marts
inner join {{ ref('int_district_finance') }} as finance
    on marts.district_year_id = finance.district_year_id
where
    marts.enrollment > 0
    and abs(marts.current_spending_per_pupil - finance.published_current_spending_per_pupil)
    > greatest(1, 0.01 * finance.published_current_spending_per_pupil)

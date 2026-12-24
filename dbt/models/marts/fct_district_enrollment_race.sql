with enrollment as (

    select * from {{ ref('stg_urban__district_enrollment_race') }}

),

finance as (

    select district_year_id, nces_district_id, fiscal_year from {{ ref('int_district_finance') }}

)

-- Only districts in the finance survey that year. This leaves out charter schools run by
-- nongovernmental operators, which have no finance data to compare with.
select
    enrollment.district_year_race_id,
    finance.district_year_id,
    finance.nces_district_id,
    finance.fiscal_year,
    races.race,
    enrollment.enrollment,
    enrollment.is_race_missing
from enrollment
inner join finance
    on
        enrollment.nces_district_id = finance.nces_district_id
        and enrollment.fiscal_year = finance.fiscal_year
inner join {{ ref('races') }} as races on enrollment.race_code = races.race_code

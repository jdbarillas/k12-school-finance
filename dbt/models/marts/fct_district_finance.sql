with finance as (

    select * from {{ ref('int_district_finance') }}

),

poverty as (

    select * from {{ ref('stg_urban__district_poverty') }}

)

select
    finance.district_year_id,
    finance.nces_district_id,
    finance.fiscal_year,
    -- MetricFlow needs a date. January 1 stands for the whole fiscal year: FY2024 is 2024-01-01.
    cast(cast(finance.fiscal_year as varchar) || '-01-01' as date) as fiscal_year_date,

    finance.enrollment,

    finance.total_revenue,
    finance.federal_revenue,
    finance.state_revenue,
    finance.local_revenue,
    finance.revenue_from_other_school_systems,
    finance.property_tax_revenue,

    finance.total_expenditure,
    finance.current_spending,
    finance.instruction_spending,
    finance.support_services_spending,
    finance.capital_outlay,
    finance.interest_on_debt,
    finance.payments_to_other_school_systems,
    finance.long_term_debt_outstanding,

    finance.current_spending_for_per_pupil,
    -- Null when there are no students. For a group of districts, divide the sums. Never average this.
    cast(
        finance.current_spending_for_per_pupil * 1.0 / nullif(finance.enrollment, 0)
        as decimal(18, 2)
    ) as current_spending_per_pupil,

    poverty.school_age_population,
    poverty.school_age_population_in_poverty
from finance
-- SAIPE covers a calendar year. Use the one in which the school year began.
left join poverty
    on
        finance.nces_district_id = poverty.nces_district_id
        and finance.fiscal_year - 1 = poverty.saipe_year

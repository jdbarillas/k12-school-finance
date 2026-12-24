with source as (

    select * from {{ source('census', 'census_district_finance') }}

),

renamed as (

    select
        cast(_source_year as integer) as fiscal_year,
        -- Census replaced IDCENSUS with PID6 in FY2022, so this ID does not link the two periods.
        coalesce(pid6, idcensus) as census_district_id,
        ncesid as nces_district_id,

        -- The NCES ID starts with the state. The county code is not safe for this: Rivendell, a
        -- Vermont school system, has a New Hampshire county.
        left(ncesid, 2) as state_fips,
        conum as county_fips,
        name as district_name,
        -- Not in the FY2020-21 files.
        schlev as school_level_code,

        -- Many zeros here mean "missing". Use int_district_finance, which applies the flag.
        {{ to_integer('enroll') }} as enrollment_as_published,

        {{ thousands_to_dollars('totalrev') }} as total_revenue,
        {{ thousands_to_dollars('tfedrev') }} as federal_revenue,
        {{ thousands_to_dollars('tstrev') }} as state_revenue,
        {{ thousands_to_dollars('tlocrev') }} as local_revenue,
        {{ thousands_to_dollars('locrprop') }} as property_tax_revenue,
        {{ thousands_to_dollars('locrosch') }} as revenue_from_other_school_systems,

        {{ thousands_to_dollars('totalexp') }} as total_expenditure,
        {{ thousands_to_dollars('tcurspnd') }} as current_spending,
        {{ thousands_to_dollars('tcurinst') }} as instruction_spending,
        {{ thousands_to_dollars('tcurssvc') }} as support_services_spending,
        {{ thousands_to_dollars('tcuronon') }} as other_current_spending,
        {{ thousands_to_dollars('tsalwage') }} as salaries_and_wages,
        {{ thousands_to_dollars('tempbene') }} as employee_benefits,
        {{ thousands_to_dollars('tcapout') }} as capital_outlay,
        {{ thousands_to_dollars('tpayoth') }} as payments_to_other_governments,
        {{ thousands_to_dollars('tintrst') }} as interest_on_debt,
        {{ thousands_to_dollars('debtout') }} as long_term_debt_outstanding,

        -- Census's own per-pupil figure, already in dollars. Kept to check our calculation.
        {{ to_integer('ppcstot') }} as published_current_spending_per_pupil

    from source

)

select
    cast(fiscal_year as varchar) || '-' || census_district_id as district_year_id,
    *
from renamed

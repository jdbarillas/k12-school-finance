{# Measure -> how to build it from district columns. Census leaves transactions between school systems
   out of state totals, so subtract them here too. #}
{% set measures = {
    'total_revenue': 'total_revenue - revenue_from_other_school_systems',
    'federal_revenue': 'federal_revenue',
    'state_revenue': 'state_revenue',
    'local_revenue': 'local_revenue - revenue_from_other_school_systems',
    'total_expenditure': 'total_expenditure - payments_to_other_school_systems',
    'current_spending': 'current_spending',
    'capital_outlay': 'capital_outlay',
} %}

with districts as (

    select
        state_fips,
        fiscal_year,
        {% for measure, expression in measures.items() %}
        sum({{ expression }}) as {{ measure }}{{ "," if not loop.last }}
        {% endfor %}
    from {{ ref('int_district_finance') }}
    group by state_fips, fiscal_year

),

published as (

    select totals.*, states.state_fips, states.state_name
    from {{ ref('stg_census__state_totals') }} as totals
    inner join {{ ref('states') }} as states on totals.area_name = states.state_name

),

compared as (

    {% for measure in measures %}
    select
        published.fiscal_year,
        published.state_fips,
        published.state_name,
        '{{ measure }}' as measure,
        published.{{ measure }} as published_amount,
        districts.{{ measure }} as district_amount
    from published
    left join districts
        on
            published.state_fips = districts.state_fips
            and published.fiscal_year = districts.fiscal_year
    {{ "union all" if not loop.last }}
    {% endfor %}

),

identified as (

    select
        *,
        cast(fiscal_year as varchar) || '-' || state_fips || '-' || measure
            as state_year_measure_id,
        abs(district_amount - published_amount)
        > {{ var('reconciliation_tolerance') }} * abs(published_amount) as is_over_tolerance
    from compared

)

select
    identified.state_year_measure_id,
    identified.fiscal_year,
    identified.state_fips,
    identified.state_name,
    identified.measure,
    cast(identified.district_amount as bigint) as district_amount,
    cast(identified.published_amount as bigint) as published_amount,
    cast(identified.district_amount - identified.published_amount as bigint) as difference,
    case
        -- DC has no state revenue, so Census publishes (X).
        when identified.published_amount is null and identified.district_amount = 0
            then 'not applicable'
        when identified.is_over_tolerance and exceptions.reason is not null
            then 'known exception'
        when not identified.is_over_tolerance and exceptions.reason is null
            then 'within tolerance'
        -- Over the tolerance with no reason, a missing side, or an exception that is out of date.
        else 'unexplained'
    end as status,
    exceptions.reason as exception_reason
from identified
left join {{ ref('reconciliation_exceptions') }} as exceptions
    on identified.state_year_measure_id = exceptions.state_year_measure_id

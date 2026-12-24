{% docs __overview__ %}

# K-12 School Finance Pipeline

US school-district finance, enrollment and poverty data for fiscal years 2020-2024, modeled with dbt.

**Start with the marts**, under `k12_school_finance > models > marts`:

| Table | One row per |
|---|---|
| `dim_district` | district |
| `fct_district_finance` | district and fiscal year |
| `fct_district_enrollment_race` | district, fiscal year and race |
| `fct_state_reconciliation` | state, fiscal year and measure |

Use the round green button at the bottom right to see how tables depend on each other.

Metric definitions, data caveats, design decisions and source credits are in the
[GitHub repository](https://github.com/jdbarillas/k12-school-finance).

{% enddocs %}

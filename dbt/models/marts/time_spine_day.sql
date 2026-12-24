-- MetricFlow requires a calendar with one row per day, even though our data is yearly. It uses it to
-- line up each year with the year before. The end date is not included.
select cast(date_day as date) as date_day
from (
    {{ dbt.date_spine('day', "cast('2020-01-01' as date)", "cast('2025-01-01' as date)") }}
) as days

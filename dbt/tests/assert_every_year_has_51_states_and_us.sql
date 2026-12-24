select fiscal_year
from {{ ref('stg_census__state_totals') }}
group by fiscal_year
having count(*) <> 52 or sum(case when is_national_total then 1 else 0 end) <> 1

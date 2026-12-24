# Metric dictionary

The definitions live in [`_marts__models.yml`](../dbt/models/marts/_marts__models.yml), next to the tables they
use. MetricFlow turns them into SQL, so every tool that queries them gets the same calculation.

| Metric | Definition | US, FY2024 |
|---|---|---|
| `enrollment` | Fall enrollment. Blank where Census flags it missing or not applicable | 46,371,632 |
| `current_spending_per_pupil` | (Current spending - nonelementary-secondary programs - payments to private and charter schools) / enrollment | $17,619 |
| `current_spending_per_pupil_growth` | Change in per-pupil spending from the year before. Not adjusted for inflation | 6.6% |
| `federal_revenue_share` | Federal revenue / total revenue | 11.6% |
| `state_revenue_share` | State revenue / total revenue | 45.2% |
| `local_revenue_share` | Local revenue / total revenue | 43.2% |
| `instruction_share` | Instruction spending / all current spending | 58.8% |
| `school_age_poverty_rate` | Residents aged 5-17 in poverty / residents aged 5-17 (SAIPE) | 15.0% |

The totals behind these are metrics too, such as `current_spending` and `total_revenue`.

**Group by** fiscal year (`metric_time__year`), `district`, or a district's `state_abbreviation`, `state_name`,
`locale`, `agency_type`, `school_level` or `district_name`, each written as `district__locale` and so on.

## Rules to know

- **Shares and rates divide sums.** They are never averages of district figures, so large districts count for
  more. That is what makes them right for any group.
- **Revenue leaves out payments between school systems**, in both local and total revenue. This matches
  Census's state totals. A district that earns tuition from its neighbors shows less local revenue here than in
  its own reports.
- **Spending by systems with no students counts** in group per-pupil figures, as in Census's own. It was
  17.5% of Vermont's in FY2024, so compare states with care.
- **Instruction includes payments to private and charter schools**, because Census records them there. Per-pupil
  spending leaves them out.
- **Poverty describes residents, not enrolled students**, and comes from the calendar year in which the school
  year began. It is less reliable for small districts.
- **Locale, agency type and school level are each district's latest**, applied to every year.
- **January 1 stands for the whole fiscal year.** FY2024 appears as 2024-01-01.

## Query them

Build the project first: `mf` uses the last build.

```bash
uv run --env-file duckdb.env mf query --metrics current_spending_per_pupil,federal_revenue_share --group-by metric_time__year
```

```bash
uv run --env-file duckdb.env mf query --metrics current_spending_per_pupil --group-by district__locale,metric_time__year --order metric_time__year,-current_spending_per_pupil
```

Add `--explain` to see the SQL. For Snowflake, see [snowflake.md](snowflake.md).

# 0004: Semantic layer

Date: 2026-12-24. Status: accepted for Milestone 4.

## Decisions the owner made

| Question | Decision | Why |
|---|---|---|
| Payments between school systems in revenue shares | Left out | Matches Census's state totals. Counting them would raise the FY2024 local share from 43.2% to 44.0% |
| Instruction share divides by | All current spending | Both numbers come from Census, and the top is always part of the bottom |
| Extra metric | Growth in per-pupil spending | Revenue and debt per pupil were left out to keep the set small |

## Other choices and tradeoffs

| Choice | Why | Cost |
|---|---|---|
| Metrics defined in dbt, not in a BI tool | One reviewed definition for every tool | Users need a tool that can query MetricFlow |
| Metrics sit in the same YAML as the marts | The dbt 1.12 format. A column's type, tests and meaning are in one place | A long YAML file |
| Fiscal year stored as January 1 | MetricFlow needs a date. Using the real start would label FY2024 as 2023 | The date is a label, not a real event |
| A daily calendar table | MetricFlow refuses to run without one, even for yearly data | 1,827 rows with no other use |
| `DBT_TARGET` picks the database | `mf` has no `--target` option, so dbt and `mf` could otherwise use different databases | One more setting |

## Checks

- All 8 metrics equal SQL written separately against the raw files, for all 255 state-years and all 70,524
  district-years, including where values are blank.
- `mf validate-configs` reports 0 errors and 0 warnings.
- The same query gives the same answers on DuckDB and on the `fakesnow` emulator.
- On a real Snowflake account, the owner's run of 2026-12-24 passed all 98 dbt steps. A query of per-pupil
  spending and the federal revenue share gave the expected FY2024 values. The other metrics were not queried there.

## Sources

dbt docs for 1.12: [semantic models](https://docs.getdbt.com/docs/build/semantic-models),
[ratio metrics](https://docs.getdbt.com/docs/build/ratio),
[derived metrics](https://docs.getdbt.com/docs/build/derived),
[time spine](https://docs.getdbt.com/docs/build/metricflow-time-spine).

# 0002: dbt staging design

Date: 2026-12-24. Status: accepted for Milestone 2.

## Decisions the owner made

| Question | Decision | Why |
|---|---|---|
| Districts with 0 enrollment | Null where Census flags the value M (missing) or N (not applicable). Otherwise 0 stays 0 | The remaining zeros are real: in FY2024 all 198 are service agencies, vocational or special education systems, or systems that run no schools |
| Every race at 0 while the total is above 0 or missing | Null, plus an `is_race_missing` column | Percentages can't silently treat missing as zero, and the change stays visible |
| Units | Whole dollars, converted once in staging | Nobody can mix units later. Values are still only precise to the nearest thousand |

## Other choices and tradeoffs

| Choice | Why | Cost |
|---|---|---|
| dbt Core 1.12, not v2 | It supports the current semantic layer YAML. dbt's docs say v2 lacks some DuckDB features | An upgrade later |
| DuckDB reads Parquet in place; Snowflake will read loaded tables | One `source()` works on both | Snowflake needs a load step |
| Staging and intermediate models are views | Nothing to refresh, and the data is small | Recomputed on each query |
| The enrollment fix is in `int_district_finance`, not staging | It joins two files, and staging models here read one source each. The raw column is named `enrollment_as_published` as a warning | One extra model |
| Built-in tests only, no packages | Key columns such as `district_year_id` make `unique` enough | We write some tests by hand |
| State comes from the NCES ID | Present in all years. It equals the Census state code on all 42,270 rows that have both. The county code puts Rivendell, a Vermont system, in New Hampshire | None found |
| Race total is a column, not a row | Summing `enrollment` can't count students twice | Differs from the source's shape |
| Five directory rows dropped | They hold only an ID | The model has 98,582 rows and the source 98,587 |

## Loading Snowflake

| Choice | Why | Cost |
|---|---|---|
| Upload the same Parquet files DuckDB reads | Both databases start from identical data | The files must be on the computer that loads |
| Fill a `__loading` table, check its row count, then replace the real one | dbt never sees a half-loaded or short table | A few more SQL statements |
| Reload everything each time | Simple, and about 1.15 million rows is small | Would not suit large data |
| Match columns by name | Census changed its columns in FY2022 | None found |
| Key-pair sign-in, a limited role, and a 5-credit cap | No password in any file, and a mistake can't use up the trial | A one-time setup script |

## Keys

- `district_year_id` in Census models is the fiscal year plus the Census ID, which is unique within a year.
- `nces_district_id` links years and sources. About 99.7% of districts carry over from one year to the next.
- Census changed its own ID in FY2022, so that ID cannot link FY2021 to FY2022.

## Still open

- Pairing SAIPE years with fiscal years. The staging model keeps `saipe_year` until that is decided.
- Per-pupil spending. Current spending divided by enrollment is not what Census publishes: in FY2024 it is
  within $1 for 3,500 of 13,252 districts. Census leaves out programs outside elementary and secondary
  education, and students not in the district's enrollment. The metric needs its own definition.

## Sources

Census codes: [FY2024 technical documentation](https://www2.census.gov/programs-surveys/school-finances/tables/2024/secondary-education-finance/school24doc.docx).
Urban codes: [API codebook](https://educationdata.urban.org/api/v1/api-values/?format_name=race).

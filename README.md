# K-12 School Finance Pipeline

[![CI](https://github.com/jdbarillas/k12-school-finance/actions/workflows/ci.yml/badge.svg)](https://github.com/jdbarillas/k12-school-finance/actions/workflows/ci.yml)

Public finance data for about 14,000 US school systems a year, from source files to tested, documented metrics.

- **Trustworthy:** summed districts match the state totals Census publishes in 1,779 of 1,780 comparisons.
- **Defined once:** eight metrics, such as per-pupil spending, live in dbt and give every tool the same answer.
- **Tested on every change:** CI builds the whole project on the full data in under a minute.

## Architecture

```mermaid
flowchart LR
  census[Census Excel files] --> ingest
  urban[Education Data Portal API] --> ingest
  ingest["Python ingestion<br>k12-ingest"] --> raw["Raw Parquet<br>all text, unchanged"]
  raw --> db[("DuckDB<br>or Snowflake")]
  subgraph dbt
    staging["Staging<br>types, units, missing values"] --> marts["Marts<br>contracts, reconciliation"]
    marts --> metrics["Metrics<br>MetricFlow"]
  end
  db --> staging
  marts --> site[Docs site]
```

DuckDB is the default: free, local and used by CI. The same dbt models target Snowflake.

## Read more

| Document | What it covers |
|---|---|
| [Docs site](https://jdbarillas.github.io/k12-school-finance/) | Every table and column, and how they connect |
| [Project guide](docs/project-guide.md) | What each part does, why each language and tool is used, and a glossary |
| [Metric dictionary](docs/metrics.md) | What each metric means and how to query it |
| [Design decisions](docs/decisions) | Choices, tradeoffs and evidence for each milestone |
| [Governance charter](docs/governance-charter.md) | Who decides what, and the rules the data follows |
| [BI platform memo](docs/bi-platform-memo.md) | Which BI tool would suit a small finance team |
| [AI log](docs/ai-log.md) | What was delegated to an AI assistant, and what the owner decided and reviewed |

## Data

`k12-ingest` lands seven tables as Parquet for fiscal years 2020-2024:

| Table | Grain | Source |
|---|---|---|
| `census_district_finance` | district, year | [Census school finance survey](https://www.census.gov/programs-surveys/school-finances.html) |
| `census_district_flags` | district, year | Census |
| `census_district_items` | district, year | Census, all-items file |
| `census_state_totals` | state, year (plus a US row) | Census, summary Table 1 |
| `urban_district_directory` | district, year | [Education Data Portal](https://educationdata.urban.org/documentation/) (CCD) |
| `urban_district_enrollment_race` | district, race, year | Education Data Portal (CCD) |
| `urban_district_poverty` | district, year | Education Data Portal (SAIPE) |

## Run it

You need [uv](https://docs.astral.sh/uv/). No credentials are required.

```bash
uv sync
```

```bash
uv run k12-ingest
```

The Urban tables take over an hour. To skip that, download `k12-raw-data.tar` from this repository's
[Releases](../../releases) page into the repo root and unpack it instead:

```bash
tar -xf k12-raw-data.tar
```

Rerunning `k12-ingest` skips what has already landed and resumes a partly downloaded API table. Use `--refresh` to
download again, or `--tables` and `--fiscal-years` to load a subset.

Build and test the dbt models on DuckDB (from the repo root, after ingesting):

```bash
uv run dbt build --project-dir dbt --profiles-dir dbt
```

The database is `data/k12.duckdb`.

The whole project also passes on Snowflake: all 98 dbt steps, and a metric query that gave the expected FY2024 values
(the owner's run, December 24, 2026). To run it yourself, see [docs/snowflake.md](docs/snowflake.md).

Python checks:

```bash
uv run ruff check . && uv run mypy && uv run pytest
```

## Marts

| Table | One row per |
|---|---|
| `dim_district` | district |
| `fct_district_finance` | district and fiscal year |
| `fct_district_enrollment_race` | district, fiscal year and race |
| `fct_state_reconciliation` | state, fiscal year and measure |

All four have enforced contracts.

**Checked against published totals.** Summed districts match the state totals Census publishes in 1,779 of
1,780 comparisons (7 measures, 5 years), within 0.1%. The exception is Nebraska's FY2024 local revenue, where
the published figure is identical to Arkansas's and looks like a Census error. Any new gap fails the build.

## Metrics

Eight metrics, such as per-pupil spending and revenue shares, are defined once in dbt and queried with
MetricFlow. See the [metric dictionary](docs/metrics.md).

```bash
uv run --env-file duckdb.env mf query --metrics current_spending_per_pupil,federal_revenue_share --group-by metric_time__year
```

## Data caveats

- **Census publishes thousands of dollars.** The dbt models convert to whole dollars. Amounts are not adjusted for inflation or
  regional prices.
- **Two year labels.** Census uses the year a fiscal year ends; Urban uses the fall a school year
  starts. FY2024 is therefore paired with API year 2023. Tested on all districts for FY2020-2024:
  enrollment matches exactly for at least 99.5% of districts with that pairing, and for less than 2%
  when the same year number is used.
- **District revenue does not add up to the published state total, by design.** Census leaves payments
  between school systems out of state totals to avoid double counting.
- **Per-pupil spending follows Census's definition.** It leaves out community and adult programs, and payments
  to private and charter schools. It is extreme in very small districts. For a group of districts, divide the
  sums instead of averaging.
- **Census corrects past years, not always in every file format.** This project reads the Excel files. The
  FY2021 text files still hold figures from before the April 2024 correction.
- **Charter schools run by nongovernmental operators are outside the Census survey.**
- **Missing race data is recorded as 0, not as missing.** Where a district's total enrollment is missing
  (39-195 districts a year), every race count is 0. The same happens in 8-10 districts a year that do
  have a total. The largest is Los Angeles Unified in API year 2022: 427,795 students, and 0 in every
  race group. The dbt models set these to null and mark them with `is_race_missing`.
- **Raw files are untouched text**, including symbols such as `(X)` (not applicable).

## Attribution

- U.S. Census Bureau, Annual Survey of School System Finances. Census is the source of the original
  data only; calculations here are this project's own.
- Common Core of Data and Small Area Income and Poverty Estimates, via the Education Data Portal, Urban
  Institute, accessed December 24, 2026, <https://educationdata.urban.org/documentation/>, made available
  under the ODC Attribution License.

## License

The code is under the [MIT license](LICENSE). The data keeps its sources' terms.

This is a personal project using only public data.

# Project guide

What each part of this project does, which language or tool it uses, and why. For the evidence behind a choice,
see the [design decisions](decisions). For terms such as "semantic layer" or "SAIPE", see the
[glossary](#glossary).

## The short version

1. **Python** downloads public files and saves them unchanged.
2. **dbt** runs **SQL** that cleans the data, builds the final tables and tests them.
3. **MetricFlow** calculates the metrics from definitions kept in dbt.
4. **GitHub Actions** repeats the build and every test on each change.

DuckDB runs all of this on one computer. Snowflake is the cloud option for steps 2 and 3.

## Map of the repository

| Part | What it does | Written in | Without it |
|---|---|---|---|
| `src/k12_ingest/` | Downloads the source files, saves them as Parquet, and can load them into Snowflake | Python | No raw data |
| `tests/` | Checks the Python code on small made-up inputs | Python (pytest) | A parsing mistake could go unnoticed |
| `dbt/models/staging/` | One view per source table: clear names, types, whole dollars, missing values | SQL | Every later table would repeat the cleaning |
| `dbt/models/intermediate/` | Joins finance, flags and extra items for each district and year | SQL | The marts would repeat the join |
| `dbt/models/marts/` | The final tables, plus the metric definitions | SQL and YAML | Nothing ready to use |
| `dbt/macros/` | Small reusable conversions, such as thousands to dollars | SQL with Jinja | The same conversion written about 30 times |
| `dbt/seeds/` | Small lookup lists, such as states, and the accepted data gaps | CSV | Codes without names, and no record of exceptions |
| `dbt/tests/` | Checks that cover whole tables, such as our per-pupil figures against Census's | SQL | Wrong totals could pass |
| `dbt/profiles.yml` | Tells dbt how to reach DuckDB or Snowflake | YAML | dbt cannot connect |
| `setup/snowflake.sql` | Creates the Snowflake role, warehouse and spending limit | SQL | Manual setup in Snowflake |
| `.github/workflows/ci.yml` | Runs all checks on each pull request, and builds the docs site | YAML with shell commands | Checks depend on someone remembering |
| `pyproject.toml`, `uv.lock` | List the packages and fix their exact versions | TOML | Different computers could get different results |
| `duckdb.env`, `.env.example` | Settings for each database. Real credentials go in `.env`, which is never committed | Plain text | Settings typed by hand |
| `docs/` | Definitions, decisions and guides | Markdown | The reasons are lost |

## Why each language is used where it is

| Language | Used for | Why here, and not another |
|---|---|---|
| **Python** | Getting the data | It has to call an API, retry failed requests, resume downloads and read old Excel files. SQL is not made for that |
| **SQL** | Changing the data | Joins, sums and type changes are short and easy to review in SQL, and they run inside the database |
| **Jinja** | Reusing SQL in dbt | It lets one macro replace repeated SQL, and `ref()` tells dbt which table to build first |
| **YAML** | Describing tables, tests, metrics and CI | These are statements about what should be true, not calculations |

**Where Python stops and SQL starts:** Python saves each value as text and never corrects it. Every fix and
calculation happens in SQL, where it can be reviewed and tested.

## Why each tool is used

| Tool | Its job | Why this one | Cost of the choice |
|---|---|---|---|
| **uv** | Installs Python and packages | One command gives everyone the same versions | One more tool to install |
| **Parquet** | Stores the raw files | Small, keeps column names, and both databases can read it | Not readable in a text editor |
| **dbt Core** | Runs the SQL in order, tests it, documents it | Tests and documentation sit beside the models | Another layer to learn on top of SQL |
| **DuckDB** | The default database | Free, no account, and builds the project in seconds | One computer, not a shared service |
| **Snowflake** | The cloud database | The same models and tests pass on a shared warehouse | Costs credits, and needs its own testing |
| **MetricFlow** | Calculates the metrics | One definition for each metric, for any grouping | Business tools need extra setup to use it |
| **GitHub Actions** | Runs the checks | Built into GitHub, next to the code | Tests DuckDB only |

## Follow one number

Current spending per pupil, FY2024:

| Step | Where | Los Angeles Unified | All districts |
|---|---|---|---|
| 1. Raw current spending, in thousands | `census_district_finance`, column `TCURSPND` | 10,932,094 | 842,343,346 |
| 2. Raw amounts to leave out, in thousands | `census_district_items`, columns `NONELSEC`, `V91`, `V92` | 168,790 | 25,315,926 |
| 3. Convert to dollars | the staging models | $10,932,094,000 | $842,343,346,000 |
| 4. Subtract | `int_district_finance` | $10,763,304,000 | $817,027,420,000 |
| 5. Enrollment | `fct_district_finance` | 419,929 | 46,371,632 |
| 6. Divide | the mart (one district) or MetricFlow (any group) | **$25,631** | **$17,619** |

Step 2 leaves out programs that are not elementary or secondary, and payments to private and charter schools. This
is Census's own definition, and Census also publishes $17,619 for the country. For Los Angeles it publishes
$25,643, $12 more than ours. The build fails if any district differs from Census by more than both $1 and 1%.

The national figure divides one sum by another. Averaging the district figures would let a district with 50
students count as much as Los Angeles.

## What was left out, and why

| Tool | Why it is not here | When it would help |
|---|---|---|
| **Airflow** | The data changes about once a year, and the pipeline is a few commands in order | Many sources on different schedules |
| **Databricks, PySpark** | The raw data is 48 MB | Data too large for one computer |
| **Terraform** | The Snowflake setup is one short SQL file | Several environments or administrators |
| **R** | There is no statistical modeling here, and Python and SQL cover the rest | An analysis built on these tables |

These are possible next steps, not gaps in what the project set out to do.

## Glossary

**Data terms**

| Term | Meaning |
|---|---|
| **Semantic layer** | One shared place where metrics are defined, so every tool calculates them the same way |
| **Staging** | The first cleaning step: one tidy version of each source table, with nothing combined yet |
| **Mart** | A final table, ready for reports and analysis |
| **Fact and dimension** | A fact table (`fct_`) holds measurements, such as spending. A dimension table (`dim_`) describes things, such as districts |
| **Grain** | What one row stands for, such as one district in one year |
| **Data contract** | A promise about a table's columns and types. The build fails if the table breaks it |
| **Reconciliation** | Checking that our totals agree with the ones the source publishes |
| **CI (continuous integration)** | Automatic checks that run on every proposed change |

**School finance terms**

| Term | Meaning |
|---|---|
| **Current spending** | Day-to-day costs such as salaries and supplies. Leaves out construction, equipment and debt payments |
| **Per-pupil spending** | Current spending divided by enrollment, after leaving out the items in "Follow one number" above |
| **Fiscal year (FY)** | Named for the year it ends. FY2024 covers the 2023-24 school year |
| **School system** | Census's term for a government body responsible for public education, usually a school district. Some have no students, such as those that only collect taxes for other systems |
| **NCES ID** | The seven-character code the National Center for Education Statistics gives each district. It links the sources in this project |
| **CCD** | Common Core of Data, the federal directory and enrollment data for public schools |
| **SAIPE** | Small Area Income and Poverty Estimates, the Census Bureau's yearly poverty estimates, used here for school districts |

Sources: [Census survey documentation](https://www2.census.gov/programs-surveys/school-finances/technical-documentation/complete-technical-documentation/2024/school24doc.docx),
[Census school finance glossary](https://www.census.gov/programs-surveys/school-finances/about/glossary.html),
[SAIPE](https://www.census.gov/programs-surveys/saipe.html), [CCD](https://nces.ed.gov/ccd/).

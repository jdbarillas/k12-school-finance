# K-12 School Finance Pipeline

Public portfolio project: Python ingestion, dbt on DuckDB and Snowflake, semantic layer. Due 2027-01-13.
The owner must be able to defend every choice in an interview.

## Commands

- `uv sync`
- `uv run k12-ingest` (reruns skip landed files and resume; `--refresh` downloads again)
- `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest`

## Working rules

- One milestone at a time, on a branch. Explain key decisions and tradeoffs before moving on.
- Ask the owner about judgment calls: grain, metric definitions, missing or suppressed values.
- Claim something works only after running it, and show the command and result.
- Never invent data, column meanings or results. Cite the source documentation.
- No credentials in code or history, and nothing from the owner's employers.
- Ask before pushing to `main`, opening a pull request, making the repo public, or using Snowflake credits.
- Update `docs/ai-log.md` as work happens, and this file at the end of each session.

## Verified facts

- Census files for FY2020-24 have 14,077-14,136 districts. The ID column is `IDCENSUS` in FY2020-21 and
  `PID6` from FY2022. `NCESID` is in all years and is missing for 2-4 districts a year.
- API year = fiscal year - 1 (enrollment equal for 99.5%+ of districts). The directory matches 99.7%+ of
  Census districts; SAIPE matches about 92.5%.
- Published state revenue = district `TOTALREV - LOCROSCH`. FY2022-24 match in all 51 states.
- Reconciliation exceptions so far:
  - FY2021: Colorado current spending is 4.8% below published; Mississippi is about 1% above on several
    measures.
  - FY2024: Nebraska's published local revenue equals Arkansas's (1,164,342) and does not add up to
    Nebraska's own total. Probably a Census error.
  - Expenditure: subtracting `TPAYOTH` overshoots, because it also includes payments to non-school
    governments. The payments-to-school-systems item is only in the all-items file. Unresolved.
- 825-933 districts a year have zero enrollment. In FY2024 they hold 1.8% of current spending.
- Urban race enrollment stores missing as 0. All race counts are 0 where the total is null (502
  district-years) and in 8-10 districts a year with a real total, including Los Angeles Unified in API
  year 2022 (427,795 students). Race codes 1-7, 9 and 99 (total); code meanings still need a citation.
- Flag codes: R reported, S alternative source, A analyst adjustment, I imputed, M missing, N not
  applicable (`school24doc.docx`).

## Status

- Milestone 1 (ingestion): done, all 30 files landed and checked. In review as a pull request.
- `data/` is gitignored. A new workspace must rerun ingestion (Urban took about 75 minutes).
- Next, Milestone 2: dbt sources and staging on DuckDB. Pin dbt Core 1.12, which supports the latest
  semantic layer YAML. dbt's docs say v2 lacks some DuckDB features.
- Snowflake trial ends 2027-01-04, before the project is due. All Snowflake work must finish by then.
- Open: zero-enrollment and missing-value rules, including zeros that mean missing in the race table; how
  to pair SAIPE years; where CI gets its data.

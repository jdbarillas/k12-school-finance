# K-12 School Finance Pipeline

Public portfolio project: Python ingestion, dbt on DuckDB and Snowflake, semantic layer. Due 2027-01-13.
The owner must be able to defend every choice in an interview.

## Commands

- `uv sync`
- `uv run k12-ingest` (reruns skip landed files and resume; `--refresh` downloads again)
- `uv run dbt build --project-dir dbt --profiles-dir dbt` (from the repo root; paths depend on it)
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
  `PID6` from FY2022. `NCESID` is in all years; 2-4 systems a year have non-standard IDs such as `17D0001`. Its first two digits are
  the state.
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
  year 2022 (427,795 students).
- Flag codes: R reported, S alternative source, A analyst adjustment, I imputed, M missing, N not
  applicable (`school24doc.docx`).

## Status

- Milestone 1 (ingestion): merged.
- Milestone 2 (dbt staging on DuckDB): built and passing. The Snowflake loader (`k12-load-snowflake`) and the
  dbt Snowflake target pass against the `fakesnow` emulator. Neither has run on a real account.
- `data/` is gitignored. A new workspace must rerun ingestion (Urban took about 75 minutes).
- Next: the owner follows `docs/snowflake.md` to load data and run staging (target Dec 29), then Milestone 3 marts, contracts
  and reconciliation (Jan 2), then a full Snowflake run (Jan 3). The owner runs Snowflake on their own
  computer.
- Staging decisions are in `docs/decisions/0002-staging.md`.
- Snowflake trial ends 2027-01-04, before the project is due. All Snowflake work must finish by then.
- Open: the per-pupil definition (simple division does not match Census); how to pair SAIPE years; where CI
  gets its data.

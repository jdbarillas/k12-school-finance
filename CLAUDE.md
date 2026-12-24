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
  - Expenditure: published = district `TOTALEXP - Q11` (payments to other school systems). `Q11` is only in the
    all-items files (`elsecYY`), which are not ingested yet. Over 0.1% off: Colorado and Mississippi in FY2021,
    Louisiana in FY2022.
- With those formulas, 14 of 1,780 state, year and measure comparisons are off by more than 0.1%.
- Census per-pupil = (`TCURSPND` - `NONELSEC` - `V91` - `V92`) / enrollment. Checked on all five years: within 1%
  for every district but one. The last three items (nonelementary-secondary programs, payments to private and
  to charter schools) are only in the all-items files.
- Census's state per-pupil (summary Table 8) keeps the spending of systems with no students: within $1 in 242 of
  255 state-years, against 94 when those systems are left out.
- `elsec22.txt` is cut short at the source (1,729 rows). `elsec22.xls` is complete (14,105).
- 825-933 districts a year have zero enrollment. In FY2024 they hold 1.8% of current spending.
- Urban race enrollment stores missing as 0. All race counts are 0 where the total is null (502
  district-years) and in 8-10 districts a year with a real total, including Los Angeles Unified in API
  year 2022 (427,795 students).
- Flag codes: R reported, S alternative source, A analyst adjustment, I imputed, M missing, N not
  applicable (`school24doc.docx`).

## Status

- Milestone 1 (ingestion): merged.
- Milestone 2 (dbt staging): merged. Passes on DuckDB, and on Snowflake in the owner's run of 2026-12-24
  (`PASS=71`, 16.42 s).
- `data/` is gitignored. A new workspace must rerun ingestion (Urban took about 75 minutes).
- Next: Milestone 3 marts, contracts and reconciliation (Jan 2), then a full Snowflake run (Jan 3). The owner
  runs Snowflake on their own computer.
- Staging decisions are in `docs/decisions/0002-staging.md`.
- Snowflake trial ends 2027-01-04, before the project is due. All Snowflake work must finish by then.
- Open, evidence ready for the owner: whether to ingest the all-items files; how to pair SAIPE years; the
  reconciliation tolerance. Also open: where CI gets its data.

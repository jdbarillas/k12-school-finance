# K-12 School Finance Pipeline

Public portfolio project: Python ingestion, dbt on DuckDB and Snowflake, semantic layer. Due 2027-01-13.
The owner must be able to defend every choice in an interview.

## Commands

- `uv sync`
- `uv run k12-ingest` (reruns skip landed files and resume; `--refresh` downloads again)
- `uv run dbt build --project-dir dbt --profiles-dir dbt` (from the repo root; paths depend on it)
- `uv run --env-file duckdb.env mf query --metrics <m> --group-by metric_time__year` (after a build; `mf` uses the last
  one, and `DBT_TARGET` picks the database)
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
- Read Census's Excel files (`.xls` to FY2021, `.xlsx` from FY2022). FY2021 text files predate the April 2024
  correction; FY2022 `.xls` files hold older figures than `.xlsx`; `elsec22.txt` is cut short.
- Published state totals = summed districts, minus `LOCROSCH` (revenue) or `Q11` (expenditure). 1,775 of 1,780
  comparisons are exact. Only exception over 0.1%: Nebraska FY2024 local revenue, probably a Census error.
- Census per-pupil = (`TCURSPND` - `NONELSEC` - `V91` - `V92`) / enrollment. State figures keep the spending of
  systems with no students: within $1 of Table 8 in 243 of 255 state-years.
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
- `data/` is gitignored. A new workspace needs the release file, or must rerun ingestion (about 75 minutes).
- Milestone 3 (marts, contracts, reconciliation): merged.
- Milestone 4 (semantic layer): merged. `PASS=98`. Definitions are in `docs/metrics.md`.
- Full Snowflake run: done by the owner on 2026-12-24. `PASS=98`, and the FY2024 metric values matched.
- Milestone 5 (CI): merged. It reads the raw data from the release `data-2026-12-24`. Passes on pull requests
  and on `main`.
- Milestone 6 (docs site, charter, BI memo, license): merged.
- Public since 2026-12-25: <https://github.com/jdbarillas/k12-school-finance>. It is a clean copy. The original,
  with pull requests 1-7, is the private `k12-school-finance-archive`. Never push from the archive or make it public.
- CI publishes the docs site from `main`: <https://jdbarillas.github.io/k12-school-finance/>. `main` only changes
  through a pull request with both test jobs passing.
- Next: nothing required. Possible next steps are in `docs/project-guide.md`.
- Decisions are in `docs/decisions/`.
- Snowflake trial ends 2027-01-04. No Snowflake work is left.

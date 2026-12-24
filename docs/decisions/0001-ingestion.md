# 0001: Ingestion design

Date: 2026-12-24. Status: accepted for Milestone 1.

## Sources

| Table | Source | Why |
|---|---|---|
| `census_district_finance` | Census `elsecYYt` workbook | District revenue, spending and enrollment |
| `census_district_flags` | Census `elsecYYf` workbook | Says which values were reported, imputed or missing |
| `census_district_items` | Census `elsecYY` workbook | Detail for per-pupil spending and expenditure totals. Added in Milestone 3 |
| `census_state_totals` | Census `elsecYY_sumtables`, Table 1 | Published totals to reconcile against |
| `urban_district_directory` | Urban API, CCD directory | District type, location, locale, enrollment |
| `urban_district_enrollment_race` | Urban API, CCD enrollment | Student composition |
| `urban_district_poverty` | Urban API, SAIPE | School-age poverty |

**Finance comes from Census, not the Urban API.** The API lists district finance through 2020, and a
request for 2021 returned HTTP 200 with zero rows (checked 2026-12-24). Census has FY2024.

**The summary-item file (`t`) is the main finance table.** It has the totals most metrics need. The all-items
file adds the few columns it lacks. The FY2022 all-items text file is truncated on the Census server: 1,729
districts, ending partway through a row (checked 2026-12-24).

**Fiscal years 2020-2024.** Five years covers the COVID aid period with one break in the ID column.

## Decisions and tradeoffs

| Decision | Why | Cost |
|---|---|---|
| Land every column as text | IDs keep leading zeros. Codes such as `(X)`, `-1` and `-2` survive, so staging handles them in reviewed SQL | Every column needs a cast in staging |
| Read Census's Excel files, not its text files | Changed in Milestone 3: Census corrected FY2021 only in the Excel files. See [0003](0003-marts.md) | Slower to parse |
| One Parquet file per table and year | A year can be reloaded alone, and Census does reissue past years | Readers must union files with different columns |
| Keep source column names | Anyone can check them against the Census record layout | FY2020-21 have `IDCENSUS`; FY2022 on have `PID6`. Staging must bridge them |
| Write to a temporary file, then rename; write the `.meta.json` sidecar last | A crash can't leave a half-written table that looks finished | Two files per table-year |
| One API request at a time, with each page cached | The API stalls for minutes. A rerun fetches only the pages it lacks | Slower than parallel requests when the API is healthy |
| Retry timeouts, 429 and 5xx, up to 5 attempts; fail at once on other 4xx | Those errors are often temporary. A 404 means our URL is wrong | A dead API takes a while to give up |
| Fail when row counts, columns, titles or keys are not as expected | HTTP 200 does not mean the data is complete | A legitimate layout change needs a code change |

## How it behaved on the first full load (2026-12-24)

- The Census tables took seconds. The Urban tables took about 75 minutes, with 26 failed requests, 25 of
  them HTTP 524.
- Three of 15 Urban files ran out of retries. The other 12 landed anyway, and a rerun finished the three
  in under 20 seconds.
- Checks against sources ingestion does not use: every poverty and directory row matches Urban's bulk CSV
  on the columns compared (3 population and poverty counts; enrollment, special education, agency type
  and locale). Total enrollment in the race table equals the directory's total in every year.

## Year alignment

Census labels a fiscal year by its end. Urban labels a school year by its start. So API year 2023 is
paired with Census FY2024. See the README for the evidence.

Pairing SAIPE poverty by the same rule is provisional. It gets settled in Milestone 3.

## Source documentation

- [Census technical documentation, FY2024](https://www2.census.gov/programs-surveys/school-finances/tables/2024/secondary-education-finance/school24doc.docx): record layout, flag codes, state notes
- [Census methodology](https://www.census.gov/programs-surveys/school-finances/technical-documentation/methodology.html) and [errata](https://www.census.gov/programs-surveys/school-finances/data/errata-notes.html)
- [Education Data Portal documentation](https://educationdata.urban.org/documentation/): data licensed ODC-By 1.0

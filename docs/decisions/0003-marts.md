# 0003: Marts, contracts and reconciliation

Date: 2026-12-24. Status: accepted for Milestone 3.

## Decisions the owner made

| Question | Decision | Evidence |
|---|---|---|
| Per-pupil spending | Census's definition: (current spending - nonelementary-secondary programs - payments to private schools - payments to charter schools) / enrollment | Reproduces Census's figure for every district with students, within $1 or 1% |
| Systems with no students, in state and national figures | Their spending counts | Matches Census's state figure (Table 8) within $1 in 243 of 255 state-years. Leaving them out: 94 |
| Poverty year | SAIPE year = fiscal year - 1, the year the school year began | Covers 97.6-98.1% of districts with students |
| Reconciliation tolerance | 0.1%, plus a written list of exceptions | See below |

## Reconciliation

`fct_state_reconciliation` compares summed districts with the state totals Census publishes: 7 measures, 51
states and 5 years. DC has no state revenue, which leaves 1,780 comparisons.

- 1,775 match exactly, and 4 more are within 0.002%.
- 1 is a known exception: Nebraska's FY2024 local revenue. The published figure is identical to Arkansas's
  and does not add up to Nebraska's own total. Probably a Census error.

The build fails on any other gap over the tolerance. It also fails if a listed exception stops being one.

**The correction behind this.** The first version of this check had 13 more exceptions. Census corrected FY2021
in April 2024 but updated only its Excel files, and we were reading the older text files. FY2022 all-items
has the reverse trap: its `.xls` holds older figures than its `.xlsx`. Ingestion now reads the workbooks, and
those exceptions are gone.

## Marts

| Mart | Grain |
|---|---|
| `dim_district` | District, as of its latest year in the survey |
| `fct_district_finance` | District and fiscal year |
| `fct_district_enrollment_race` | District, fiscal year and race |
| `fct_state_reconciliation` | State, fiscal year and measure |

| Choice | Why | Cost |
|---|---|---|
| Contracts on all four marts | The build stops if a column's name or type changes, before a dashboard breaks | Every column is listed in YAML |
| One wide finance fact, with poverty counts in it | Same grain, so there is nothing to gain from splitting it | Poverty and finance come from different sources |
| `dim_district` keeps only the latest attributes | Simple, and no current question needs an old locale | A district's history of names and types is lost |
| The race mart covers finance districts only | Its use is comparison with finance | Leaves out charter schools run by nongovernmental operators |
| `district_year_id` uses the NCES ID everywhere | One key joins every model. Staging first used the Census ID, which changed in FY2022 | None found |

## Known limits

- 12 of 255 state per-pupil figures differ from Table 8 by more than $1. The largest is Vermont in FY2021
  (-3.1%); the rest are under 1%. Census's state notes describe different enrollment counts for some states,
  which may be why. Not investigated.
- Per-pupil spending is extreme in tiny districts. Compare groups by dividing sums, and be careful with
  districts under about 100 students.

## Sources

- [FY2024 technical documentation](https://www2.census.gov/programs-surveys/school-finances/tables/2024/secondary-education-finance/school24doc.docx): item codes, per-pupil definition, treatment of payments between school systems
- [Census errata notes](https://www.census.gov/programs-surveys/school-finances/data/errata-notes.html): dates of the FY2020-FY2023 corrections
- [SAIPE school district estimates](https://www.census.gov/programs-surveys/saipe/technical-documentation/methodology/school-districts/overview-school-district.html)

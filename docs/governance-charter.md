# Data governance charter (draft)

**Purpose.** Keep this project's numbers traceable, consistently defined and honest about their limits.
**Scope.** The raw files, dbt models, metrics and documentation in this repository. Owner: Joshua David Barillas.

## Who decides

| Decision | Who | Where it is recorded |
|---|---|---|
| Metric definitions, table grain, missing values | Owner | `docs/decisions/`, `docs/metrics.md` |
| Merging a change | Owner, after review | Pull request |
| Accepting a known data gap | Owner | `dbt/seeds/reconciliation_exceptions.csv` |
| Drafting code and documents | AI assistant, reviewed by the owner | `docs/ai-log.md` |

This is a one-person project, so nobody independent reviews the owner's decisions. The written record and the
automated checks are the substitute.

## Rules

1. **One definition per metric.** Metrics are defined in dbt and described in the metric dictionary. A change to
   a definition updates both in the same pull request.
2. **Raw data is never edited.** Values are stored as published, with their source address and download time.
   Fixes happen in dbt, where they can be seen.
3. **Missing is not zero.** Missing values become null, and a flag marks the cases where the source recorded them
   as 0.
4. **Totals must match the publisher.** Summed districts must be within 0.1% of Census's published state totals.
   Every exception is listed with a reason. A new gap, or a listed one that no longer applies, fails the build.
5. **Table structure is a contract.** The four main marts have fixed columns and types. An unplanned change fails
   the build.
6. **Every change is tested.** Each pull request runs the full build on the full data.
7. **Data versions are fixed.** CI uses a dated file with a checksum. Newer data arrives through a pull request.

## Privacy, access and licensing

- Public data only, at district level or above. No student or employee records, and nothing from the owner's
  employers.
- No credentials in the repository. Snowflake settings come from environment variables.
- Each source is credited under its terms in the README. The MIT license covers the code, not the data.

## Upkeep

The owner checks Census and the Education Data Portal for new years and corrections once a year, and updates this
charter when a rule changes.

**Known gap:** GitHub does not yet block a merge when a check fails. A branch rule on `main` is planned for when
the repository becomes public.

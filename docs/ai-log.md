# AI delegation log

What I delegated to an AI coding assistant (Claude Code), and what I reviewed, changed or rejected.
Entries under "My review" record my own review.

## 2026-12-24: planning and Milestone 1 (ingestion)

**Delegated**
- Checking what each source covers, against the live files and API
- A milestone plan, which I approved before any code was written
- The ingestion package, its tests, and drafts of the docs in this repo

**What the assistant got wrong, and how it was caught**
- The first parser for the state totals workbook read the title from the wrong cell. The unit tests
  passed because the test fixture repeated the same wrong assumption. The run on real files failed on
  the title check. Both the parser and the fixture were corrected.
- It sent several API requests at once while exploring, and most timed out. The ingestion code makes one
  request at a time.
- It first described API retries as usually fast. The full load showed some pages failing five times, so
  the comment was corrected.

**What the data checks found**
- Los Angeles Unified has 0 in every race group for API year 2022, although its total is 427,795. The
  assistant found this by comparing race sums with district totals.

**Changes requested during pull request review**
- Beginner-friendly comments in the Python files. The assistant wrote them and confirmed that only
  comment lines were added. While checking them it corrected two that were inaccurate.

**My review**
- [x] Read every file in the pull request. Asked for beginner-friendly comments in the Python code.

## 2026-12-24: Milestone 2 (dbt staging)

**Delegated**
- Profiling the landed data and drafting the staging models, tests and decision record
- The Snowflake load script and setup guide. The assistant tested them against the `fakesnow` emulator only.
  It has no access to my Snowflake account.

**What I decided**
- Zero enrollment becomes null only where Census flags it as missing or not applicable
- All-zero race counts become null, with a flag column
- Dollar amounts are whole dollars

**What the assistant got wrong, and how it was caught**
- Its Milestone 1 notes said some NCES IDs were missing. Profiling showed they are non-standard IDs, and
  the notes were corrected.
- Its first dbt commit included `dbt/.user.yml`, a random ID dbt creates on each machine. It was removed
  and ignored in the next commit.

**My review**
- [x] Reviewed. No changes. 

## 2026-12-24: First Snowflake run, and evidence for Milestone 3

**What I did**
- Set up Snowflake on my own computer and ran the dbt build: 71 of 71 passed in 16.42 seconds

**Delegated**
- Working out how Census calculates per-pupil spending and state totals. The assistant tested formulas from the
  Census documentation against Census's published figures.

## 2026-12-24: Milestone 3 (marts and reconciliation)

**Delegated**
- The all-items ingestion, marts, contracts, reconciliation and their tests

**What I decided**
- Per-pupil spending uses Census's definition, and systems with no students count in state figures
- SAIPE poverty estimates pair with the year the school year began
- State totals must match within 0.1%, with a written list of exceptions

**What the assistant got wrong, and how it was caught**
- It had blamed Census for differences in Colorado, Mississippi, Kansas and Louisiana. While adding the new
  file it noticed two editions that disagreed, compared file dates and Census's errata notes, and found we were
  reading outdated files. With the corrected ones, all of those differences disappeared.
- When I chose the tolerance, the question listed those four states as known exceptions. Only Nebraska is left.

**My review**
- [x] Reviewed. No changes. 

## 2026-12-24: Milestone 4 (semantic layer)

**Delegated**
- The metric definitions in dbt, their checks and the metric dictionary

**What I decided**
- Revenue shares leave out payments between school systems
- Instruction share divides by all current spending
- Added per-pupil growth. Left out revenue per pupil and debt per pupil

**What the assistant got wrong, and how it was caught**
- It first used a yearly calendar table. MetricFlow rejected it and needs a daily one.
- It set up metric queries without a way to choose the database. A rehearsal on the Snowflake emulator failed,
  and one setting now controls both dbt and MetricFlow.

**My review**
- [x] Reviewed. No changes.

## 2026-12-24: Milestone 5 (CI)

**Delegated**
- The GitHub Actions workflow and the packaged copy of the raw data

**What I decided**
- CI gets its data from a file on the repository's Releases page

**What I did**
- [x] Published the release. The assistant's session is not allowed to create one.

**My review**
- [x] Reviewed. No changes.

## 2026-12-24: Milestone 6 (docs site and documents)

**Delegated**
- The docs site, the README's architecture section, and drafts of the governance charter and BI platform memo

**What I decided**
- MIT license
- The charter covers this project, not an invented organization
- The BI memo is for a small finance team, and includes Hex

**Limits I know about**
- The memo rests on vendor documentation and list prices. No tool was tried. Some prices came from search results,
  because the assistant could not open those pages.

**My review**
- [x] Reviewed, no changes.

## 2026-12-24: Project guide and full Snowflake run

**Delegated**
- A guide to what each part of the project does and why each language and tool is used, with a glossary. Both
  were my ideas.

**What I decided**
- Airflow, Databricks and Terraform stay out of scope, listed as possible next steps

**What I ran**
- The full project on my own Snowflake account, using the release data. All 98 dbt steps passed, and the metric
  query gave the expected values.

**My review**
- [x] Reviewed, no change.

## 2026-12-25: Going public

**Delegated**
- Copying the clean history to a new repository, and checking it for credentials and personal data

**What I decided**
- Publish a clean copy and keep the original private, instead of waiting for GitHub Support

**What I did**
- Created the new repository, published the data release, made the repository public, turned on the docs site and
  protected `main`

**What the assistant got wrong, and how it was caught**
- It pointed me to a GitHub Support form that deletes whole repositories. I showed it the form before submitting
  anything.

**My review**
- [x] Reviewed, no changes.

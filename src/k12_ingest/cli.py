"""Command line entry point: ``k12-ingest``."""

import argparse
import logging
import shutil
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

import httpx

from k12_ingest import census, urban
from k12_ingest.http import make_client
from k12_ingest.storage import DataQualityError, is_landed, parquet_path

logger = logging.getLogger("k12_ingest")

# range stops before its last number, so this is 2020, 2021, 2022, 2023 and 2024.
FISCAL_YEARS = range(2020, 2025)

# Urban labels a school year by its fall: API year 2023 is 2023-24, which is Census FY2024.
URBAN_YEAR_OFFSET = -1


# A Job pairs the function that loads a table with the year adjustment that table needs.
# Callable[[inputs], output] is the type hint for "a function".
@dataclass(frozen=True)
class Job:
    ingest: Callable[[httpx.Client, Path, str, int], int]
    year_offset: int


# Every table we can load. The last line adds one entry per Urban table: {... for ...} builds a
# dictionary, and ** merges it into this one.
JOBS = {
    "census_district_finance": Job(census.ingest, 0),
    "census_district_flags": Job(census.ingest, 0),
    "census_district_items": Job(census.ingest, 0),
    "census_state_totals": Job(census.ingest, 0),
    **{table: Job(urban.ingest, URBAN_YEAR_OFFSET) for table in urban.TABLES},
}


def run(
    client: httpx.Client,
    root: Path,
    tables: Sequence[str],
    fiscal_years: Sequence[int],
    refresh: bool = False,
) -> list[str]:
    """Land every table-year. One failure does not stop the rest; returns what failed."""
    failures: list[str] = []
    for table in tables:
        job = JOBS[table]
        for fiscal_year in fiscal_years:
            year = fiscal_year + job.year_offset
            label = f"{table} {year}"
            # --refresh discards saved pages and downloads again. Otherwise, skip what we already
            # have. Being safe to run twice with the same result is called "idempotent".
            if refresh:
                shutil.rmtree(root / "_page_cache" / f"{table}_{year}", ignore_errors=True)
            elif is_landed(parquet_path(root, table, year)):
                logger.info("%s: already landed, skipping", label)
                continue
            # Catch only the errors we expect (network and bad data). A bug in our own code still
            # stops the program, so it can't be mistaken for a download problem.
            try:
                logger.info("%s: %s rows", label, f"{job.ingest(client, root, table, year):,}")
            except (httpx.HTTPError, DataQualityError) as exc:
                logger.error("%s: FAILED %s: %s", label, type(exc).__name__, exc)
                failures.append(label)
    return failures


# Reads the command line options, runs the load, and returns an exit code: 0 means success and 1
# means something failed. Tools such as GitHub Actions use that code to pass or fail a step.
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tables", nargs="+", choices=sorted(JOBS), default=list(JOBS))
    parser.add_argument(
        "--fiscal-years", nargs="+", type=int, choices=FISCAL_YEARS, default=list(FISCAL_YEARS)
    )
    parser.add_argument("--out", type=Path, default=Path("data/raw"))
    parser.add_argument("--refresh", action="store_true", help="re-download what is already landed")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # httpx logs every request. Show only its warnings, to keep our own messages readable.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    # "with" closes the client's connections when the block ends, even if there was an error.
    with make_client() as client:
        failures = run(client, args.out, args.tables, args.fiscal_years, args.refresh)
    if failures:
        logger.error("%d failed: %s. Rerun to resume.", len(failures), ", ".join(failures))
        return 1
    return 0


# True only when this file is run directly, not when another file imports it.
if __name__ == "__main__":
    sys.exit(main())

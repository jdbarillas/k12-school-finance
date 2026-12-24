"""Copy the landed Parquet files into Snowflake: ``k12-load-snowflake``.

Run ``k12-ingest`` first. ``--dry-run`` prints the SQL without connecting, so it uses no credits.
"""

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from pathlib import Path

import pyarrow.parquet as pq
import snowflake.connector
from snowflake.connector.cursor import SnowflakeCursor

from k12_ingest.cli import FISCAL_YEARS, JOBS
from k12_ingest.storage import DataQualityError, is_landed, parquet_path

logger = logging.getLogger("k12_ingest")

# The dbt sources look for the raw tables in this schema.
RAW_SCHEMA = "RAW"
STAGE = f"{RAW_SCHEMA}.K12_LOAD"

# Snowflake connection option -> the environment variable that holds it. dbt/profiles.yml reads the
# same variables, so the loader and dbt always connect to the same place.
SETTINGS = {
    "account": "SNOWFLAKE_ACCOUNT",
    "user": "SNOWFLAKE_USER",
    "private_key_file": "SNOWFLAKE_PRIVATE_KEY_PATH",
    "role": "SNOWFLAKE_ROLE",
    "warehouse": "SNOWFLAKE_WAREHOUSE",
    "database": "SNOWFLAKE_DATABASE",
}


def connection_settings() -> dict[str, str]:
    """Read the connection settings, or name the ones that are missing."""
    missing = [variable for variable in SETTINGS.values() if not os.environ.get(variable)]
    if missing:
        # Print the names only. Values never go into messages or logs.
        raise SystemExit(f"Set these environment variables first: {', '.join(missing)}")
    return {option: os.environ[variable] for option, variable in SETTINGS.items()}


def landed_files(root: Path, table: str) -> list[Path]:
    """All years of one table. A missing year is an error, not a smaller table."""
    years = [fiscal_year + JOBS[table].year_offset for fiscal_year in FISCAL_YEARS]
    files = [parquet_path(root, table, year) for year in years]
    missing = [file.name for file in files if not is_landed(file)]
    if missing:
        raise DataQualityError(f"run k12-ingest first; not landed: {', '.join(missing)}")
    return files


def columns_of(files: Sequence[Path]) -> list[str]:
    """Every column found in any year. Census added and removed columns over time."""
    # A dictionary keeps the first-seen order and drops repeats. Names are uppercase because that is
    # how Snowflake reads names written without quotes, as the dbt models do.
    return list({name.upper(): None for file in files for name in pq.read_schema(file).names})


def load_statements(table: str, files: Sequence[Path], columns: Sequence[str]) -> list[str]:
    """SQL that fills a separate loading table, leaving the real one alone."""
    loading = f"{RAW_SCHEMA}.{table}__loading"
    # Every raw column is text, as in the Parquet files. dbt converts types later.
    column_list = ", ".join(f'"{column}" varchar' for column in columns)
    return [
        # TRANSIENT skips Snowflake's 7-day recovery copy, which we would pay to store. We can
        # always reload from the Parquet files.
        f"create or replace transient table {loading} ({column_list})",
        # PUT uploads files from this computer to the stage, a holding area inside Snowflake.
        *(
            f"put 'file://{file.resolve().as_posix()}' @{STAGE}/{table}/ auto_compress = false"
            for file in files
        ),
        # Match by name, not position, because the columns differ between years. A column that a
        # year does not have becomes null. Any bad file stops the load.
        f"copy into {loading} from @{STAGE}/{table}/ file_format = (type = parquet)"
        " match_by_column_name = case_insensitive on_error = abort_statement",
    ]


def publish_statements(table: str) -> list[str]:
    """SQL that replaces the real table in one step, so dbt never sees a half-loaded one."""
    loading = f"{RAW_SCHEMA}.{table}__loading"
    # CLONE copies the table's definition and points at the same data, so it is instant.
    return [
        f"create or replace transient table {RAW_SCHEMA}.{table} clone {loading}",
        f"drop table {loading}",
    ]


# A temporary stage disappears when the session ends, so old files can't be loaded by mistake.
SETUP_STATEMENTS = [
    f"create schema if not exists {RAW_SCHEMA}",
    f"create or replace temporary stage {STAGE}",
]


def load_table(cursor: SnowflakeCursor, table: str, files: Sequence[Path]) -> int:
    """Load one table and return its row count, or raise if any rows went missing."""
    for statement in load_statements(table, files, columns_of(files)):
        cursor.execute(statement)

    expected = sum(pq.read_metadata(file).num_rows for file in files)
    cursor.execute(f"select count(*) from {RAW_SCHEMA}.{table}__loading")
    row = cursor.fetchone()
    loaded = row[0] if isinstance(row, tuple) else None
    if loaded != expected:
        raise DataQualityError(f"{table}: {loaded} rows in Snowflake, {expected} in the files")

    for statement in publish_statements(table):
        cursor.execute(statement)
    return expected


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, default=Path("data/raw"))
    parser.add_argument("--dry-run", action="store_true", help="print the SQL; do not connect")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # The connector logs its own connection details. Show only its warnings.
    logging.getLogger("snowflake").setLevel(logging.WARNING)

    # Check that every file is here before connecting, so a missing one can't cost credits.
    try:
        files = {table: landed_files(args.raw, table) for table in JOBS}
    except DataQualityError as exc:
        logger.error("%s", exc)
        return 1

    if args.dry_run:
        for statement in SETUP_STATEMENTS:
            print(f"{statement};")
        for table, paths in files.items():
            for statement in load_statements(table, paths, columns_of(paths)):
                print(f"{statement};")
            for statement in publish_statements(table):
                print(f"{statement};")
        return 0

    settings = connection_settings()
    # "with" closes the connection at the end, even after an error.
    with snowflake.connector.connect(**settings) as connection, connection.cursor() as cursor:
        for statement in SETUP_STATEMENTS:
            cursor.execute(statement)
        for table, paths in files.items():
            logger.info("%s: %s rows", table, f"{load_table(cursor, table, paths):,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

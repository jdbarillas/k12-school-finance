"""Census Annual Survey of School System Finances (F-33).

We read the Excel workbooks, not the text files. When Census corrected FY2021 in April 2024 it
updated only the workbooks, and FY2022's all-items text file is cut off partway.

Record layout and flag codes: school24doc.docx, in the FY2024 folder under BASE_URL.
"""

import hashlib
import io
import re
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import httpx
from python_calamine import CalamineWorkbook

from k12_ingest.http import get
from k12_ingest.storage import DataQualityError, Provenance, Row, land, parquet_path

# All Census files live under this address, in one folder per fiscal year.
BASE_URL = "https://www2.census.gov/programs-surveys/school-finances/tables"

# FY2020-2024 files have 14,077 to 14,136 districts. The floor catches a file that is cut off.
MIN_DISTRICTS = 13_000

# Table 1 has blank spacer columns; these are the positions that hold data.
TABLE_1_COLUMNS = {
    0: "geographic_area",
    2: "total_revenue",
    3: "federal_revenue",
    4: "state_revenue",
    5: "local_revenue",
    6: "total_expenditure",
    7: "current_spending",
    8: "capital_outlay",
    9: "other_expenditure",
    10: "debt_outstanding",
    11: "cash_and_securities",
}
# The column titles we expect at each position. If Census moves a column, the titles stop matching
# and the load fails, instead of quietly putting numbers under the wrong name.
TABLE_1_HEADERS = {
    2: "Total",
    3: "From federal sources",
    4: "From state sources",
    5: "From local sources",
    6: "Total",
    7: "Current spending",
    8: "Capital outlay",
    9: "Other 2",
    10: "Debt outstanding at end of fiscal year",
    11: "Cash and securities",
}
TABLE_1_GROUPS = {2: "Elementary-secondary revenue 1", 6: "Elementary-secondary expenditure 1"}
AREAS = 52  # United States, 50 states, DC


# Letters after "elsecYY" in the workbook's name, for each table we load.
SUFFIXES = {
    "census_district_finance": "t",
    "census_district_flags": "f",
    "census_district_items": "",
    "census_state_totals": "_sumtables",
}
# Columns each district file must have.
REQUIRED = {
    "census_district_finance": ["NCESID", "ENROLL", "TOTALREV", "LOCROSCH", "TOTALEXP", "TCURSPND"],
    "census_district_flags": ["NCESID", "FL_V33"],
    "census_district_items": ["NCESID", "V33", "TOTALEXP", "V91", "V92", "NONELSEC", "Q11"],
}


# Builds a workbook's name, such as "elsec24t". fiscal_year % 100 keeps the last two digits
# (2024 -> 24), and :02d pads to two digits (2005 -> "05").
def file_stem(table: str, fiscal_year: int) -> str:
    return f"elsec{fiscal_year % 100:02d}{SUFFIXES[table]}"


def file_url(table: str, fiscal_year: int) -> str:
    # Census switched from .xls to .xlsx in FY2022. It also offers .xls files for FY2022, but those
    # hold the figures from before the May 2025 correction.
    extension = "xlsx" if fiscal_year >= 2022 else "xls"
    folder = f"{BASE_URL}/{fiscal_year}/secondary-education-finance"
    return f"{folder}/{file_stem(table, fiscal_year)}.{extension}"


# Converts one Excel cell to text. The leading underscore means "only used inside this file".
def _cell(value: object) -> str:
    # Excel stores whole numbers as floats; drop the artificial ".0".
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def read_sheet(content: bytes, sheet: str) -> list[list[str]]:
    """Read one worksheet as text: a list of rows, each a list of cells."""
    # calamine reads both Excel formats (.xls and .xlsx). BytesIO lets it read from memory, so we
    # don't need to save the workbook to disk first.
    workbook = CalamineWorkbook.from_filelike(io.BytesIO(content))
    rows = workbook.get_sheet_by_name(sheet).to_python(skip_empty_area=False)
    return [[_cell(value) for value in row] for row in rows]


def parse_districts(
    grid: list[list[str]], fiscal_year: int, required: Sequence[str], min_rows: int = MIN_DISTRICTS
) -> tuple[list[str], list[Row]]:
    """Turn a district sheet into rows, or raise if it looks wrong."""
    header = grid[0]
    # Subtracting sets leaves the required columns that are not in the file. ":=" stores the result
    # in `missing` and tests it in the same line. An empty set counts as False.
    if missing := set(required) - set(header):
        raise DataQualityError(f"FY{fiscal_year}: missing columns {sorted(missing)}")
    # "&" keeps what two sets have in common. Census renamed its ID column in FY2022, so either is
    # fine.
    if not {"PID6", "IDCENSUS"} & set(header):
        raise DataQualityError(f"FY{fiscal_year}: no Census district ID column")

    # zip pairs each column name with its value; dict turns the pairs into one row.
    rows: list[Row] = [dict(zip(header, values, strict=True)) for values in grid[1:]]
    if len(rows) < min_rows:
        raise DataQualityError(f"FY{fiscal_year}: {len(rows)} districts, expected {min_rows}+")
    # A blank in a required column usually means the row was cut off.
    for number, row in enumerate(rows, start=2):
        if blank := [name for name in required if not row[name]]:
            raise DataQualityError(f"FY{fiscal_year} row {number}: no value for {blank}")

    # YRDATA is the file's own two-digit year. Check that we got the year we asked for.
    # The FY2020-21 finance files don't have this column, so they skip the check.
    years = {row["YRDATA"] for row in rows if "YRDATA" in row}
    if years - {f"{fiscal_year % 100:02d}"}:
        raise DataQualityError(f"FY{fiscal_year}: file contains YRDATA {sorted(map(str, years))}")
    return header, rows


def parse_table_1(grid: list[list[str]], fiscal_year: int) -> tuple[list[str], list[Row]]:
    """Parse summary Table 1 (published state totals, thousands of dollars).

    grid[4][2] is the fifth row, third column, because Python counts from 0.
    """
    # First, check that this really is Table 1 for the right year.
    title = " ".join(cell for cell in grid[0] if cell)
    if not (title.startswith("Table 1") and title.endswith(f"Fiscal Year {fiscal_year}")):
        raise DataQualityError(f"FY{fiscal_year}: unexpected Table 1 title {title!r}")
    # Next, check the group titles that span several columns (revenue and expenditure).
    for col, expected in TABLE_1_GROUPS.items():
        if grid[4][col] != expected:
            raise DataQualityError(f"FY{fiscal_year}: Table 1 group {col} is {grid[4][col]!r}")
    # Then check every column title.
    for col, expected in TABLE_1_HEADERS.items():
        # Column titles are split over rows 5-8; the group titles sit above the totals.
        parts = [grid[r][col] for r in range(4, 8) if grid[r][col] != TABLE_1_GROUPS.get(col)]
        found = " ".join(part for part in parts if part)
        if found != expected:
            raise DataQualityError(
                f"FY{fiscal_year}: Table 1 column {col} is {found!r}, expected {expected!r}"
            )

    # Data rows are the ones whose label is padded with dot leaders ("Alabama......").
    rows: list[Row] = [
        {name: line[col].rstrip(".") for col, name in TABLE_1_COLUMNS.items()}
        for line in grid
        if re.search(r"\.{3,}$", line[0])
    ]
    # A set drops repeats. Checking both counts catches a missing state and a repeated one.
    areas = {row["geographic_area"] for row in rows}
    if len(rows) != AREAS or len(areas) != AREAS:
        raise DataQualityError(f"FY{fiscal_year}: Table 1 has {len(rows)} areas, expected {AREAS}")
    return list(TABLE_1_COLUMNS.values()), rows


# Downloads one table for one year, checks it, and saves it. Returns the number of rows.
def ingest(client: httpx.Client, root: Path, table: str, fiscal_year: int) -> int:
    # Step 1: download the workbook.
    url = file_url(table, fiscal_year)
    response = get(client, url)

    # Step 2: read the right sheet, then check it. District sheets are named after the file.
    if table == "census_state_totals":
        columns, rows = parse_table_1(read_sheet(response.content, "1"), fiscal_year)
    else:
        grid = read_sheet(response.content, file_stem(table, fiscal_year))
        columns, rows = parse_districts(grid, fiscal_year, REQUIRED[table])

    # Step 3: record where the data came from, then save both files.
    meta = Provenance(
        source_url=url,
        extracted_at=datetime.now(UTC).isoformat(timespec="seconds"),
        source_year=fiscal_year,
        row_count=len(rows),
        source_last_modified=response.headers.get("last-modified"),
        source_sha256=hashlib.sha256(response.content).hexdigest(),
    )
    land(parquet_path(root, table, fiscal_year), columns, rows, meta)
    return len(rows)

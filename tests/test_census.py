import pytest

from k12_ingest.census import (
    TABLE_1_COLUMNS,
    _cell,
    file_url,
    parse_districts,
    parse_table_1,
)
from k12_ingest.storage import DataQualityError

# A tiny made-up sheet in the real layout. Small examples make failures easy to read.
REQUIRED = ["NCESID", "TOTALREV"]
HEADER = ["PID6", "NAME", "NCESID", "YRDATA", "TOTALREV"]
ROW = ["000123", "EXAMPLE DISTRICT", "0100240", "24", "89891"]


# Shortcut so each test only states what is different about its sheet.
def parse(grid: list[list[str]], min_rows: int = 1) -> list[dict[str, str | None]]:
    return parse_districts(grid, 2024, REQUIRED, min_rows)[1]


# The extension matters: FY2022's .xls files hold figures from before a Census correction.
@pytest.mark.parametrize(
    ("table", "year", "ending"),
    [
        ("census_district_finance", 2021, "/2021/secondary-education-finance/elsec21t.xls"),
        ("census_district_items", 2022, "/2022/secondary-education-finance/elsec22.xlsx"),
        ("census_state_totals", 2024, "/2024/secondary-education-finance/elsec24_sumtables.xlsx"),
    ],
)
def test_file_url(table: str, year: int, ending: str) -> None:
    assert file_url(table, year).endswith(ending)


def test_keeps_leading_zeros() -> None:
    [row] = parse([HEADER, ROW])
    assert row["PID6"] == "000123"
    assert row["NCESID"] == "0100240"


# Excel stores numbers as floats. IDs are stored as text, so they pass through unchanged.
def test_cells_become_exact_text() -> None:
    assert [_cell(v) for v in (89891.0, 0.5, "0100240", "", 7)] == [
        "89891",
        "0.5",
        "0100240",
        "",
        "7",
    ]


def test_accepts_the_pre_2022_id_column() -> None:
    assert parse([["IDCENSUS", "NCESID", "TOTALREV"], ["01500100100000", "0100240", "1"]])


# parametrize runs the same test once per line below: a bad sheet, the minimum row count, and the
# error message we expect. The ids are the names shown in pytest's output.
@pytest.mark.parametrize(
    ("grid", "min_rows", "message"),
    [
        ([HEADER, ROW], 2, "expected 2"),
        ([HEADER, ROW, ["000124", "CUT OFF", "", "", ""]], 1, "row 3: no value for"),
        ([["PID6", "NCESID"], ["1", "2"]], 1, "missing columns"),
        ([["NCESID", "TOTALREV"], ["X", "1"]], 1, "no Census district ID"),
        ([HEADER, [*ROW[:3], "23", "1"]], 1, "YRDATA"),
    ],
    ids=["too-few-rows", "cut-off-row", "missing-column", "no-id", "wrong-year"],
)
def test_rejects_bad_files(grid: list[list[str]], min_rows: int, message: str) -> None:
    with pytest.raises(DataQualityError, match=message):
        parse(grid, min_rows)


def table_1() -> list[list[str]]:
    """Same header layout as the published FY2020-2024 workbooks, with made-up amounts."""
    blank = [""] * 12
    grid = [
        ["Table 1.", "Summary of Finances by State: Fiscal Year 2024", *[""] * 10],
        ["(Thousand dollars.)", *[""] * 11],
        blank,
        blank,
        ["Geographic area", "", "Elementary-secondary revenue 1", "", "", "",
         "Elementary-secondary expenditure 1", "", "", "", "Debt", ""],
        [*[""] * 10, "outstanding", ""],
        ["", "", "", "From federal", "From state", "From local", "", "Current", "Capital", "",
         "at end of", "Cash and"],
        ["", "", "Total", "sources", "sources", "sources", "Total", "spending", "outlay",
         "Other 2", "fiscal year", "securities"],
        blank,
    ]  # fmt: skip
    for n in range(52):
        grid.append([f"Area {n}.....", "", *[str(n * 10 + c) for c in range(9)], "(X)"])
    grid.append(["Note: footnote text.", *[""] * 11])
    return grid


def test_table_1_maps_columns_and_keeps_symbols() -> None:
    columns, rows = parse_table_1(table_1(), 2024)
    assert columns == list(TABLE_1_COLUMNS.values())
    assert len(rows) == 52
    assert rows[1]["geographic_area"] == "Area 1"
    assert rows[1]["total_revenue"] == "10"
    assert rows[1]["current_spending"] == "15"
    assert rows[1]["cash_and_securities"] == "(X)"


def test_table_1_rejects_wrong_year() -> None:
    with pytest.raises(DataQualityError, match="title"):
        parse_table_1(table_1(), 2023)


# The next two tests break a good table in one way each and check that we notice.
def test_table_1_rejects_swapped_columns() -> None:
    grid = table_1()
    grid[6][3], grid[6][4] = grid[6][4], grid[6][3]
    with pytest.raises(DataQualityError, match="column 3"):
        parse_table_1(grid, 2024)


def test_table_1_rejects_a_missing_state() -> None:
    grid = table_1()
    del grid[20]
    with pytest.raises(DataQualityError, match="51 areas"):
        parse_table_1(grid, 2024)

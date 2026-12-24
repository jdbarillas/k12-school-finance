import pytest

from k12_ingest.census import (
    TABLE_1_COLUMNS,
    file_url,
    parse_district_csv,
    parse_table_1,
)
from k12_ingest.storage import DataQualityError

# A tiny made-up file in the same format as the real one. Small examples make failures easy to read.
REQUIRED = ["NAME", "TOTALREV"]
HEADER = '"PID6","NAME","NCESID","YRDATA","TOTALREV"\n'
ROW = '"000123","EXAMPLE, DISTRICT","0100240","24",89891\n'


# Shortcut so each test only states what is different about its file.
def parse(text: str, min_rows: int = 1) -> list[dict[str, str | None]]:
    return parse_district_csv(text.encode(), 2024, REQUIRED, min_rows)[1]


def test_file_url() -> None:
    assert file_url(2024, "t.txt").endswith("/2024/secondary-education-finance/elsec24t.txt")


def test_keeps_leading_zeros_and_quoted_commas() -> None:
    [row] = parse(HEADER + ROW)
    assert row["PID6"] == "000123"
    assert row["NCESID"] == "0100240"
    assert row["NAME"] == "EXAMPLE, DISTRICT"


def test_accepts_the_pre_2022_id_column() -> None:
    assert parse('"IDCENSUS","NAME","TOTALREV"\n"01500100100000","X",1\n')


# parametrize runs the same test once per line below: a bad file, the minimum row count, and the
# error message we expect. The ids are the names shown in pytest's output.
@pytest.mark.parametrize(
    ("text", "min_rows", "message"),
    [
        (HEADER + ROW, 2, "expected 2"),
        (HEADER + ROW + '"000124","CUT OFF"', 1, "2 fields, header has 5"),
        ('"PID6","NAME"\n"1","X"\n', 1, "missing columns"),
        ('"NAME","TOTALREV"\n"X",1\n', 1, "no Census district ID"),
        (HEADER + ROW.replace('"24"', '"23"'), 1, "YRDATA"),
    ],
    ids=["too-few-rows", "truncated-row", "missing-column", "no-id", "wrong-year"],
)
def test_rejects_bad_files(text: str, min_rows: int, message: str) -> None:
    with pytest.raises(DataQualityError, match=message):
        parse(text, min_rows)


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

from pathlib import Path

import pytest

from k12_ingest import snowflake_load
from k12_ingest.cli import FISCAL_YEARS
from k12_ingest.storage import DataQualityError, Provenance, land, parquet_path


# Lands a small file for every fiscal year. The first year lacks the "new" column, as in the real
# Census files.
def land_all_years(root: Path, table: str) -> None:
    for year in FISCAL_YEARS:
        columns = ["id"] if year == FISCAL_YEARS[0] else ["id", "new"]
        meta = Provenance("u", "t", year, 1)
        land(parquet_path(root, table, year), columns, [{"id": "1", "new": "x"}], meta)


# Stands in for a Snowflake cursor: it records the SQL and reports a row count we choose.
class FakeCursor:
    def __init__(self, row_count: int) -> None:
        self.row_count = row_count
        self.statements: list[str] = []

    def execute(self, statement: str) -> None:
        self.statements.append(statement)

    def fetchone(self) -> tuple[int]:
        return (self.row_count,)


def test_columns_cover_every_year(tmp_path: Path) -> None:
    land_all_years(tmp_path, "census_district_finance")
    files = snowflake_load.landed_files(tmp_path, "census_district_finance")
    assert snowflake_load.columns_of(files) == [
        "ID",
        "_SOURCE_YEAR",
        "_SOURCE_URL",
        "_EXTRACTED_AT",
        "NEW",
    ]


def test_a_missing_year_is_an_error(tmp_path: Path) -> None:
    table = "census_district_finance"
    land_all_years(tmp_path, table)
    parquet_path(tmp_path, table, 2022).unlink()
    with pytest.raises(DataQualityError, match="census_district_finance_2022"):
        snowflake_load.landed_files(tmp_path, table)


# The real table must be replaced only after the row count matches.
@pytest.mark.parametrize(("row_count", "published"), [(5, True), (4, False)])
def test_table_is_replaced_only_when_row_counts_match(
    tmp_path: Path, row_count: int, published: bool
) -> None:
    table = "census_district_finance"
    land_all_years(tmp_path, table)
    files = snowflake_load.landed_files(tmp_path, table)
    cursor = FakeCursor(row_count)
    if published:
        assert snowflake_load.load_table(cursor, table, files) == 5  # type: ignore[arg-type]
    else:
        with pytest.raises(DataQualityError, match="4 rows in Snowflake, 5 in the files"):
            snowflake_load.load_table(cursor, table, files)  # type: ignore[arg-type]
    assert any(" clone " in statement for statement in cursor.statements) is published


def test_missing_settings_are_named(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in snowflake_load.SETTINGS.values():
        monkeypatch.setenv(variable, "secret-value")
    monkeypatch.delenv("SNOWFLAKE_ROLE")
    with pytest.raises(SystemExit) as error:
        snowflake_load.connection_settings()
    assert "SNOWFLAKE_ROLE" in str(error.value)
    assert "secret-value" not in str(error.value)

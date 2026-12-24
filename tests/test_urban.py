from pathlib import Path
from typing import Any

import httpx
import pyarrow.parquet as pq
import pytest

from k12_ingest import urban
from k12_ingest.http import MAX_ATTEMPTS
from k12_ingest.storage import DataQualityError, is_landed, parquet_path

TABLE = "urban_district_poverty"
FIRST = f"{urban.BASE_URL}/saipe/2023/"
SECOND = f"{FIRST}?page=2"

Page = dict[str, Any]


# A made-up API result split over two pages, shaped like the real API's replies.
def two_pages() -> dict[str, Page]:
    return {
        FIRST: {
            "count": 3,
            "next": SECOND,
            "results": [{"leaid": "0100002", "rate": 0.1}, {"leaid": "0100005", "rate": None}],
        },
        SECOND: {"count": 3, "next": None, "results": [{"leaid": "0100006", "rate": -2}]},
    }


# Stands in for the real API. Tests can mark addresses as "down" and see which ones were requested.
class FakeApi:
    def __init__(self, pages: dict[str, Page]) -> None:
        self.pages = pages
        self.down: set[str] = set()
        self.calls: list[str] = []

    def client(self) -> httpx.Client:
        return httpx.Client(transport=httpx.MockTransport(self.handle))

    def handle(self, request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        self.calls.append(url)
        if url in self.down:
            raise httpx.ReadTimeout("stalled")
        return httpx.Response(200, json=self.pages[url])


# tmp_path is a built-in pytest fixture: a new empty folder for each test.
def test_combines_pages_and_keeps_missing_codes(tmp_path: Path) -> None:
    api = FakeApi(two_pages())
    assert urban.ingest(api.client(), tmp_path, TABLE, 2023) == 3

    rows = pq.read_table(parquet_path(tmp_path, TABLE, 2023)).to_pylist()
    assert [row["leaid"] for row in rows] == ["0100002", "0100005", "0100006"]
    # Nulls stay null and coded negatives stay visible; dbt staging decides what they mean.
    assert [row["rate"] for row in rows] == ["0.1", None, "-2"]
    assert {row["_source_year"] for row in rows} == {"2023"}


# The key test for reruns: page 2 fails, then the next run asks only for page 2.
def test_rerun_resumes_after_an_outage(tmp_path: Path) -> None:
    api = FakeApi(two_pages())
    api.down = {SECOND}
    with pytest.raises(httpx.ReadTimeout):
        urban.ingest(api.client(), tmp_path, TABLE, 2023)
    assert api.calls == [FIRST] + [SECOND] * MAX_ATTEMPTS
    assert not is_landed(parquet_path(tmp_path, TABLE, 2023))

    api.down, api.calls = set(), []
    assert urban.ingest(api.client(), tmp_path, TABLE, 2023) == 3
    assert api.calls == [SECOND]


def test_rejects_a_short_result_and_clears_the_cache(tmp_path: Path) -> None:
    pages = two_pages()
    pages[SECOND]["results"] = []
    api = FakeApi(pages)
    with pytest.raises(DataQualityError, match="got 2 rows"):
        urban.ingest(api.client(), tmp_path, TABLE, 2023)

    api.pages = two_pages()
    assert urban.ingest(api.client(), tmp_path, TABLE, 2023) == 3


def test_rejects_rows_repeated_across_pages(tmp_path: Path) -> None:
    pages = two_pages()
    pages[SECOND]["results"] = [{"leaid": "0100002", "rate": 0.1}]
    with pytest.raises(DataQualityError, match="duplicate"):
        urban.ingest(FakeApi(pages).client(), tmp_path, TABLE, 2023)


def test_rejects_an_empty_year(tmp_path: Path) -> None:
    """The API answers 200 with zero rows for years it does not have."""
    empty: dict[str, Page] = {FIRST: {"count": 0, "next": None, "results": []}}
    with pytest.raises(DataQualityError, match="got 0 rows"):
        urban.ingest(FakeApi(empty).client(), tmp_path, TABLE, 2023)


def test_refuses_to_follow_a_link_to_another_host(tmp_path: Path) -> None:
    pages = two_pages()
    pages[FIRST]["next"] = "https://elsewhere.test/page2"
    with pytest.raises(DataQualityError, match="leaves the API"):
        urban.ingest(FakeApi(pages).client(), tmp_path, TABLE, 2023)

"""Urban Institute Education Data API (https://educationdata.urban.org/documentation/).

The API serves 10,000 rows a page, ignores a smaller ``limit``, and can stall for minutes. Pages
are fetched one at a time and cached until the table-year lands, so a rerun resumes.
"""

import gzip
import json
import os
import shutil
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

from k12_ingest.http import get
from k12_ingest.storage import DataQualityError, Provenance, Row, land, parquet_path

BASE_URL = "https://educationdata.urban.org/api/v1/school-districts"


# Describes one API table: its address, and its key (the columns that together identify one row).
@dataclass(frozen=True)
class UrbanTable:
    path: str
    key: tuple[str, ...]


# "{year}" is a placeholder that ingest() fills in. Adding a table here also adds it to the command
# line tool.
TABLES = {
    "urban_district_directory": UrbanTable("ccd/directory/{year}/", ("leaid",)),
    # Grade 99 is the all-grades total.
    "urban_district_enrollment_race": UrbanTable(
        "ccd/enrollment/{year}/grade-99/race/", ("leaid", "race", "sex")
    ),
    "urban_district_poverty": UrbanTable("saipe/{year}/", ("leaid",)),
}


# Turns a value into text but keeps None as None, so "missing" doesn't become the word "None".
def _text(value: Any) -> str | None:
    return None if value is None else str(value)


# Gets one page, from our saved copy if we have it, otherwise from the API.
def _load_page(client: httpx.Client, url: str, cache_file: Path) -> dict[str, Any]:
    if cache_file.exists():
        cached: dict[str, Any] = json.loads(gzip.decompress(cache_file.read_bytes()))
        return cached
    page: dict[str, Any] = get(client, url).json()
    # "<=" on sets asks "is everything on the left also on the right?" A normal response always has
    # these three keys.
    if not {"count", "next", "results"} <= page.keys():
        raise DataQualityError(f"{url}: unexpected response keys {sorted(page)}")
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    # Save the page (compressed) under a temporary name, then rename it, so a crash can't leave a
    # broken page for the next run to trust.
    tmp = cache_file.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(json.dumps(page).encode()))
    os.replace(tmp, cache_file)
    return page


def fetch_all(
    client: httpx.Client, first_url: str, cache_dir: Path, key: tuple[str, ...]
) -> list[Row]:
    """Follow ``next`` links, then prove the result is complete and free of duplicates."""
    # The API splits results into pages. Each page has the total row count, some results, and the
    # address of the next page (or None on the last page).
    records: list[dict[str, Any]] = []
    counts: set[int] = set()
    url: str | None = first_url
    number = 1
    while url:
        # The next address comes from the API's reply, so make sure it still points to the same API.
        if not url.startswith(BASE_URL):
            raise DataQualityError(f"Next link leaves the API: {url}")
        page = _load_page(client, url, cache_dir / f"page_{number:04d}.json.gz")
        counts.add(page["count"])
        records.extend(page["results"])
        url = page["next"]
        number += 1

    # Every page should report the same count, and it should equal the number of rows we collected.
    # This also catches years the API doesn't have, which come back as a success with zero rows.
    if counts != {len(records)} or not records:
        raise DataQualityError(f"{first_url}: got {len(records)} rows, API count {sorted(counts)}")
    # Paging without a guaranteed sort order can repeat one row and drop another.
    # Build the key for every row and put them in a set, which drops repeats. If the set is smaller
    # than the list, some rows appeared twice.
    if len({tuple(record[k] for k in key) for record in records}) != len(records):
        raise DataQualityError(f"{first_url}: duplicate {key} across pages")
    return [{name: _text(value) for name, value in record.items()} for record in records]


# Downloads every page of one table for one year, checks it, and saves it.
def ingest(client: httpx.Client, root: Path, table: str, api_year: int) -> int:
    # "spec" holds this table's address and key columns.
    spec = TABLES[table]
    url = f"{BASE_URL}/{spec.path.format(year=api_year)}"
    cache_dir = root / "_page_cache" / f"{table}_{api_year}"
    try:
        rows = fetch_all(client, url, cache_dir, spec.key)
    except DataQualityError:
        # Bad pages must not poison the next run. Network failures keep the cache.
        shutil.rmtree(cache_dir, ignore_errors=True)
        raise
    meta = Provenance(
        source_url=url,
        extracted_at=datetime.now(UTC).isoformat(timespec="seconds"),
        source_year=api_year,
        row_count=len(rows),
    )
    land(parquet_path(root, table, api_year), list(rows[0]), rows, meta)
    shutil.rmtree(cache_dir, ignore_errors=True)
    return len(rows)

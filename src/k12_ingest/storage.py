"""Write raw tables as all-string Parquet, atomically, with a provenance sidecar."""

import json
import os
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

# One row of data: column name -> value. Every value is text, or None when the source had no value.
Row = dict[str, str | None]


# Our own error type. It separates "the download worked but the data looks wrong" from network
# errors, because the two need different responses.
class DataQualityError(Exception):
    """The source responded, but the content is incomplete or not in the expected shape."""


# A dataclass is a small class that only holds values; Python writes the __init__ for us.
# frozen=True makes it read-only after creation. This one records where a file came from.
@dataclass(frozen=True)
class Provenance:
    source_url: str
    extracted_at: str
    source_year: int
    row_count: int
    # Census reissues past years, so record which edition we loaded.
    source_last_modified: str | None = None
    # A SHA-256 hash is a fingerprint of the file. If Census changes the file, the hash changes.
    source_sha256: str | None = None


# Path objects use "/" to join folders, so this gives, for example,
# data/raw/census_state_totals/census_state_totals_2024.parquet
def parquet_path(root: Path, table: str, year: int) -> Path:
    return root / table / f"{table}_{year}.parquet"


# The "sidecar" is a small JSON file next to the Parquet file that holds its Provenance.
def meta_path(parquet: Path) -> Path:
    return parquet.with_suffix(".meta.json")


def is_landed(parquet: Path) -> bool:
    # The sidecar is written last, so its presence means the pair is complete.
    return parquet.exists() and meta_path(parquet).exists()


def land(parquet: Path, columns: Sequence[str], rows: Sequence[Row], meta: Provenance) -> None:
    """Replace one table-year. Readers see the old file or the new one, never a partial one."""
    # Parquet stores data by column, but we have a list of rows, so turn it around: for each column,
    # collect that column's value from every row. row.get(c) gives None if a row lacks the column.
    data: dict[str, list[str | None]] = {c: [row.get(c) for row in rows] for c in columns}
    # Add three columns saying where each row came from. The underscore marks them as ours, not the
    # source's. [x] * n repeats the same value for every row.
    data["_source_year"] = [str(meta.source_year)] * len(rows)
    data["_source_url"] = [meta.source_url] * len(rows)
    data["_extracted_at"] = [meta.extracted_at] * len(rows)
    # Declare every column as text. Otherwise pyarrow would guess, and an ID like "0100240" could
    # lose its leading zero later.
    schema = pa.schema([(name, pa.string()) for name in data])

    parquet.parent.mkdir(parents=True, exist_ok=True)
    sidecar = meta_path(parquet)
    # Delete the old sidecar first. If we crash after this point, is_landed() returns False and the
    # next run downloads the file again.
    sidecar.unlink(missing_ok=True)

    # Write to a temporary name, then rename. A rename happens all at once (it is "atomic"), so
    # nobody can open a half-written file.
    tmp = parquet.with_suffix(".parquet.tmp")
    pq.write_table(pa.table(data, schema=schema), tmp, compression="zstd")
    os.replace(tmp, parquet)

    tmp_meta = sidecar.with_suffix(".json.tmp")
    tmp_meta.write_text(json.dumps(asdict(meta), indent=2) + "\n")
    os.replace(tmp_meta, sidecar)

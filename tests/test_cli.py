from pathlib import Path

import httpx
import pytest

from k12_ingest import cli
from k12_ingest.storage import DataQualityError, Provenance, is_landed, land, parquet_path


# Swaps in a fake loader that fails for one year, then checks which years run() asks for.
def test_run_skips_landed_refreshes_and_survives_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []

    def fake_ingest(client: httpx.Client, root: Path, table: str, year: int) -> int:
        calls.append(year)
        if year == 2021:
            raise DataQualityError("short file")
        land(parquet_path(root, table, year), ["a"], [{"a": "1"}], Provenance("u", "t", year, 1))
        return 1

    monkeypatch.setattr(cli, "JOBS", {"demo": cli.Job(fake_ingest, -1)})
    with httpx.Client() as client:
        # Fiscal years 2021-2023 map to API years 2020-2022; the bad year does not stop the rest.
        assert cli.run(client, tmp_path, ["demo"], [2021, 2022, 2023]) == ["demo 2021"]
        assert calls == [2020, 2021, 2022]

        calls.clear()
        cli.run(client, tmp_path, ["demo"], [2021, 2022, 2023])
        assert calls == [2021]

        calls.clear()
        cli.run(client, tmp_path, ["demo"], [2021], refresh=True)
        assert calls == [2020]


# Imitates a crash between writing the data file and its sidecar.
def test_parquet_without_sidecar_is_not_landed(tmp_path: Path) -> None:
    path = parquet_path(tmp_path, "demo", 2024)
    land(path, ["a"], [{"a": "1"}], Provenance("u", "t", 2024, 1))
    assert is_landed(path)
    path.with_suffix(".meta.json").unlink()
    assert not is_landed(path)

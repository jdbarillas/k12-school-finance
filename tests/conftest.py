import pytest

from k12_ingest import http


# pytest loads conftest.py automatically. A fixture is setup code for tests, and autouse=True
# applies it to every test. This one replaces the pause between retries with "do nothing", so tests
# are fast. monkeypatch undoes the change after each test.
@pytest.fixture(autouse=True)
def no_retry_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(http.get.retry, "sleep", lambda seconds: None)

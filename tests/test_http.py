import httpx
import pytest

from k12_ingest.http import MAX_ATTEMPTS, get

# These tests never use the internet. A fake server returns whatever each test asks for.
URL = "https://example.test/data"


# Builds a client whose replies follow a script: client_returning(503, 200) fails once, then works.
# It also returns the list of requests made, so a test can count the attempts.
def client_returning(*outcomes: int | Exception) -> tuple[httpx.Client, list[str]]:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        outcome = outcomes[min(len(calls), len(outcomes) - 1)]
        calls.append(str(request.url))
        if isinstance(outcome, Exception):
            raise outcome
        return httpx.Response(outcome, text="ok")

    return httpx.Client(transport=httpx.MockTransport(handler)), calls


# pytest runs every function whose name starts with test_. An assert that is False fails the test.
def test_recovers_from_timeout_429_and_5xx() -> None:
    client, calls = client_returning(httpx.ReadTimeout("stalled"), 429, 503, 200)
    assert get(client, URL).text == "ok"
    assert len(calls) == 4


def test_gives_up_after_max_attempts() -> None:
    client, calls = client_returning(503)
    # pytest.raises passes only if the code inside raises this error.
    with pytest.raises(httpx.HTTPStatusError):
        get(client, URL)
    assert len(calls) == MAX_ATTEMPTS


def test_does_not_retry_a_wrong_url() -> None:
    client, calls = client_returning(404)
    with pytest.raises(httpx.HTTPStatusError):
        get(client, URL)
    assert len(calls) == 1

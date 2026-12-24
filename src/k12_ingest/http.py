"""HTTP GET with bounded retries for transient failures."""

import logging

import httpx
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential_jitter,
)

# A logger prints messages with a time and severity. __name__ is this module's name, so each
# message shows which file it came from.
logger = logging.getLogger(__name__)

# The Urban API stalls on some pages until its proxy answers 524 after about 125 seconds. A
# later retry usually works, so wait long enough to see the 524 instead of cutting it off.
TIMEOUT = httpx.Timeout(180.0, connect=15.0)
MAX_ATTEMPTS = 5


# A client is a reusable connection. Creating it once and sharing it is faster than opening a new
# connection for every download.
def make_client() -> httpx.Client:
    return httpx.Client(
        timeout=TIMEOUT,
        follow_redirects=True,
        headers={"User-Agent": "k12-school-finance-pipeline/0.1"},
    )


# "Transient" means temporary: the same request might work if we try again.
# Status codes: 429 = too many requests, 5xx = the server had a problem, other 4xx = our mistake.
def is_transient(exc: BaseException) -> bool:
    """Retry network errors, 429 and 5xx. Any other 4xx means our request is wrong."""
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, httpx.TransportError)


# The @retry decorator wraps get() so it runs again when it fails:
# - retry: only for the temporary errors described above
# - stop: give up after MAX_ATTEMPTS tries
# - wait: pause longer after each failure, plus a random bit ("jitter"), so we don't hammer a
#   server that is already struggling
# - before_sleep: log a warning, so retries are visible
# - reraise: if every try fails, show the original error instead of a generic retry error
@retry(
    retry=retry_if_exception(is_transient),
    stop=stop_after_attempt(MAX_ATTEMPTS),
    wait=wait_exponential_jitter(multiplier=2, max=60),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
def get(client: httpx.Client, url: str) -> httpx.Response:
    response = client.get(url)
    # httpx does not treat a 404 or 503 as an error by itself. This line turns a bad status into an
    # exception, which is what lets @retry see it.
    response.raise_for_status()
    return response

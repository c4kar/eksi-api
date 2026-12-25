import pytest
import requests

import eksi_api.client as client_module
from eksi_api import (
    EksiError,
    EksiSozlukClient,
    LoginRequiredError,
    NotFoundError,
    RateLimitedError,
)


def make_response(status: int, headers: dict | None = None) -> requests.Response:
    resp = requests.Response()
    resp.status_code = status
    resp.url = "https://eksisozluk.com/test"
    resp._content = b"ok"
    resp.headers.update(headers or {})
    return resp


class FakeSession:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = 0
        self.headers = {}

    def get(self, url, **kwargs):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


@pytest.fixture
def sleeps(monkeypatch):
    recorded: list[float] = []
    monkeypatch.setattr(client_module.time, "sleep", recorded.append)
    return recorded


def make_client(outcomes, **kwargs):
    client = EksiSozlukClient(**kwargs)
    client.session = FakeSession(outcomes)
    return client


def test_success_needs_no_retry(sleeps):
    client = make_client([make_response(200)])
    assert client._get("https://eksisozluk.com/").status_code == 200
    assert client.session.calls == 1
    assert sleeps == []


def test_retries_503_then_succeeds_with_exponential_backoff(sleeps):
    client = make_client([make_response(503), make_response(503), make_response(200)])
    assert client._get("https://eksisozluk.com/").status_code == 200
    assert client.session.calls == 3
    assert sleeps == [1.0, 2.0]


def test_retry_after_header_is_honored(sleeps):
    client = make_client([make_response(429, {"Retry-After": "7"}), make_response(200)])
    client._get("https://eksisozluk.com/")
    assert sleeps == [7.0]


def test_429_after_retries_raises_rate_limited(sleeps):
    client = make_client([make_response(429, {"Retry-After": "3"})] * 2, max_retries=1)
    with pytest.raises(RateLimitedError) as info:
        client._get("https://eksisozluk.com/")
    assert info.value.retry_after == 3.0
    assert client.session.calls == 2


def test_404_raises_not_found_without_retry(sleeps):
    client = make_client([make_response(404)])
    with pytest.raises(NotFoundError):
        client._get("https://eksisozluk.com/yok")
    assert client.session.calls == 1


def test_other_http_errors_raise_eksi_error(sleeps):
    client = make_client([make_response(403)])
    with pytest.raises(EksiError):
        client._get("https://eksisozluk.com/")


def test_network_errors_are_retried_then_wrapped(sleeps):
    boom = requests.ConnectionError("down")
    client = make_client([boom, boom], max_retries=1)
    with pytest.raises(EksiError):
        client._get("https://eksisozluk.com/")
    assert client.session.calls == 2


def test_voting_requires_login():
    client = EksiSozlukClient()
    with pytest.raises(LoginRequiredError):
        client.vote_entry(1, 1)
    with pytest.raises(PermissionError):
        client.remove_vote_entry(1)

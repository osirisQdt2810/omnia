"""What a request says it is, and what a refused one tells the learner."""

from __future__ import annotations

import io
import urllib.error
import urllib.request

import pytest

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.system.network.transport import RetryPolicy, UrllibHttpClient


def _client() -> UrllibHttpClient:
    return UrllibHttpClient(retry=RetryPolicy(max_attempts=1))


@pytest.fixture
def refused(monkeypatch):
    """Sends a request the service refuses with ``body``; its error, and the request."""

    def send(
        body: bytes, **headers: str
    ) -> tuple[ProviderError, urllib.request.Request]:
        sent = []

        def urlopen(req, timeout):
            sent.append(req)
            raise urllib.error.HTTPError("https://x", 403, "no", {}, io.BytesIO(body))

        monkeypatch.setattr(urllib.request, "urlopen", urlopen)
        with pytest.raises(ProviderError) as caught:
            _client().post_json("https://x", {}, headers=headers)
        return caught.value, sent[0]

    return send


def test_a_request_names_omnia_not_python(refused):
    _error, request = refused(b"")
    assert request.get_header("User-agent") == "Omnia-Anki-Add-on"


def test_a_callers_own_name_is_kept(refused):
    _error, request = refused(b"", **{"User-Agent": "Mozilla/5.0"})
    assert request.get_header("User-agent") == "Mozilla/5.0"


@pytest.mark.parametrize(
    ("body", "said"),
    [
        (
            b'{"error": {"message": "Key limit exceeded", "code": 403}}',
            "Key limit exceeded",
        ),
        (b'{"error": "no such model"}', "no such model"),
        (b"<!doctype html><title> Access denied </title><p>...", "Access denied"),
        (b'["odd"]', '["odd"]'),
        (b"plain words", "plain words"),
    ],
)
def test_an_error_says_the_services_words_not_its_page(refused, body, said):
    error, _request = refused(body)
    assert str(error) == f"HTTP 403 from https://x: {said}"
    assert error.body == body

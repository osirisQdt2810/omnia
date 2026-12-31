"""Tests for ``POST /translate``: a selection in another language, for the clippers.

A real server on loopback, driven over a real socket: the route, its limits and its guards are
what is tested, and the translator behind it is a fake.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

import pytest

from omnia.plugins.general.word_lookup.server import (
    MAX_TRANSLATE_CHARS,
    LookupService,
    TranslateUnavailableError,
)
from omnia.plugins.intelligence.translate.translating import (
    MAX_CHARACTERS,
    TranslateError,
)

_ANSWER = {
    "text": "Hello",
    "translation": "Xin chào\nbạn",
    "target": "Vietnamese",
    "source": "English",
}


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _post(port: int, body, **headers):
    raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/translate",
        data=raw,
        method="POST",
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


class _Translator:
    """Records what it was asked, and answers or raises."""

    def __init__(self, fail: Exception | None = None) -> None:
        self.fail = fail
        self.asked: list[tuple] = []

    def __call__(self, text, target, refresh):
        self.asked.append((text, target, refresh))
        if self.fail is not None:
            raise self.fail
        return _ANSWER


@pytest.fixture
def serve():
    """Start a service on a free loopback port and always stop it."""
    started: list[LookupService] = []

    def make(translate=None) -> int:
        service = LookupService(
            lambda word, client: {"word": word}, translate=translate, port=_free_port()
        )
        assert service.start(), "the service did not bind"
        started.append(service)
        return service.port

    yield make
    for service in started:
        service.stop()


class TestTranslatingASelection:
    def test_the_translation_comes_back_as_the_contract_says(self, serve):
        translator = _Translator()

        status, body = _post(
            serve(translator),
            {"text": " Hello ", "target": "Vietnamese", "client": "web_clipper"},
        )

        assert (status, body) == (200, _ANSWER)
        assert translator.asked == [("Hello", "Vietnamese", False)]

    def test_refresh_and_an_unknown_language_are_passed_on(self, serve):
        translator = _Translator()

        status, _body = _post(
            serve(translator), {"text": "Hello", "target": "Swahili", "refresh": True}
        )

        assert status == 200
        assert translator.asked == [("Hello", "Swahili", True)]


class TestWhatItRefuses:
    @pytest.mark.parametrize("body", [{"text": "  "}, {}, ["text"], b"not json"])
    def test_a_body_with_nothing_to_translate_is_a_400(self, serve, body):
        translator = _Translator()

        status, answer = _post(serve(translator), body)

        assert status == 400 and answer["error"]
        assert translator.asked == []

    def test_a_selection_past_the_limit_is_a_400_that_says_it(self, serve):
        translator = _Translator()
        port = serve(translator)

        assert _post(port, {"text": "x" * MAX_TRANSLATE_CHARS})[0] == 200
        status, body = _post(port, {"text": "x" * (MAX_TRANSLATE_CHARS + 1)})

        assert status == 400
        assert "5,000" in body["error"]
        assert len(translator.asked) == 1

    def test_the_longest_selection_fits_the_body_limit_in_any_script(self, serve):
        # Each of these is escaped to twelve bytes of JSON.
        status, _body = _post(
            serve(_Translator()), {"text": "😀" * MAX_TRANSLATE_CHARS}
        )

        assert status == 200

    def test_the_route_and_the_feature_hold_the_same_limit(self):
        assert MAX_TRANSLATE_CHARS == MAX_CHARACTERS == 5000

    def test_a_web_pages_request_is_refused(self, serve):
        translator = _Translator()
        port = serve(translator)

        status, body = _post(port, {"text": "x"}, Origin="https://example.com")

        assert status == 403 and "web page" in body["error"]
        assert translator.asked == []
        assert _post(port, {"text": "x"}, Origin="chrome-extension://abc")[0] == 200


class TestTellingOffApartFromBroken:
    def test_translate_off_is_a_503_that_names_the_switch(self, serve):
        off = _Translator(TranslateUnavailableError("Translate is switched off"))

        for port in (serve(None), serve(off)):
            status, body = _post(port, {"text": "Hello"})
            assert status == 503 and "switched off" in body["error"]

    def test_a_failed_model_is_a_502_with_its_sentence(self, serve):
        failing = _Translator(TranslateError("Could not translate that — HTTP 401"))

        status, body = _post(serve(failing), {"text": "Hello"})

        assert (status, body) == (502, {"error": "Could not translate that — HTTP 401"})

    def test_an_unexpected_error_is_a_500_that_leaks_nothing(self, serve):
        status, body = _post(
            serve(_Translator(ValueError("an internal detail"))), {"text": "Hello"}
        )

        assert (status, body) == (500, {"error": "the translation failed"})

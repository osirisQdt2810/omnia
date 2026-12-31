"""Tests for ``GET /features``: which of its buttons a clipper shows.

A real server on loopback, driven over a real socket, as the other endpoints are.
"""

from __future__ import annotations

import json
import socket
import urllib.error
import urllib.request

import pytest

from omnia.plugins.general.word_lookup.server import LookupService

_ALL_ON = {
    "lookup": True,
    "add_note": True,
    "regenerate": True,
    "fix_phrase": True,
    "translate": True,
}


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _get(port: int, path: str):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


@pytest.fixture
def serve():
    started: list[LookupService] = []

    def make(features=None) -> int:
        service = LookupService(
            lambda word, client: {"word": word},
            features=features,
            port=_free_port(),
        )
        assert service.start(), "the service did not bind"
        started.append(service)
        return service.port

    yield make
    for service in started:
        service.stop()


class TestTheFeaturesRoute:
    def test_it_answers_the_clippers_own_switches(self, serve):
        asked: list[str] = []

        def features(client: str) -> dict[str, bool]:
            asked.append(client)
            return {**_ALL_ON, "fix_phrase": False}

        status, body = _get(serve(features), "/features?client=web_clipper")

        assert status == 200
        assert body == {**_ALL_ON, "fix_phrase": False}
        assert asked == ["web_clipper"]

    def test_no_client_is_asked_about_as_an_empty_one(self, serve):
        asked: list[str] = []

        _get(serve(lambda client: asked.append(client) or _ALL_ON), "/features")

        assert asked == [""]

    def test_without_anything_wired_every_button_it_can_answer_is_on(self, serve):
        assert _get(serve(), "/features?client=desktop_clipper") == (
            200,
            {**_ALL_ON, "translate": False},
        )

    def test_a_failure_is_a_500_not_a_dialog(self, serve):
        def broken(_client: str) -> dict[str, bool]:
            raise RuntimeError("boom")

        status, body = _get(serve(broken), "/features?client=web_clipper")

        assert status == 500 and body == {"error": "features failed"}

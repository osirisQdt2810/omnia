"""A fake ``omnia_infer.client.transport.Transport``: canned responses, no socket."""

from __future__ import annotations

import json

import pytest


class FakeTransport:
    """Answers each ``request()`` with the next of a scripted list of ``(status, payload)``.

    ``payload`` is a dict (JSON-encoded) or raw ``bytes`` (sent as-is — a speech reply).
    """

    def __init__(self, responses: list) -> None:
        self._responses = list(responses)
        self.calls: list[tuple[str, str, bytes | None]] = []
        #: Each call's headers, in the order of :attr:`calls`.
        self.headers: list[dict[str, str]] = []

    def request(self, method, url, *, headers, body, timeout):
        from omnia.core.intelligence.providers.infer.contract import TransportResponse

        self.calls.append((method, url, body))
        self.headers.append(dict(headers))
        status, payload = self._responses.pop(0)
        raw = (
            payload
            if isinstance(payload, bytes)
            else json.dumps(payload).encode("utf-8")
        )
        return TransportResponse(status, {}, raw)

    def stream(self, method, url, *, headers, body, timeout):
        raise NotImplementedError("not used by these tests")


@pytest.fixture
def fake_transport():
    return FakeTransport

"""A fake omnia-infer 0.8 behind the client's ``Transport``: answers by route, records calls.

``FakeInferServer`` is a ``Transport`` (``request``/``stream``) that answers each
``"METHOD /path"`` (the query string is kept in the call, never matched) from a table: a
``(status, payload)`` pair, or a list of them answered in turn (the last one repeats). An
unrouted request is a 404 as FastAPI answers it (``{"detail": "Not Found"}``), except
``GET /health``, which says omnia-infer 0.8.0 unless a test routes it. Shared by the provider,
card and model list tests: "HTTP mocked through ``Transport``".
"""

from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlsplit

#: FastAPI's own answer for a route the server does not have.
NOT_A_ROUTE = (404, {"detail": "Not Found"})
#: omnia-infer 0.8's ``/health``.
HEALTHY = (200, {"status": "ok", "version": "0.8.0"})


def job(
    job_id: str = "j1", kind: str = "fetch", state: str = "running", **extra: Any
) -> dict[str, Any]:
    """One ``Job`` as the server sends it."""
    return {"id": job_id, "kind": kind, "target": "", "state": state, **extra}


def refusal(code: str, message: str = "refused", **extra: Any) -> dict[str, Any]:
    """omnia-infer's error envelope for ``code``."""
    return {"error": {"message": message, "type": code, "code": code, **extra}}


class FakeInferServer:
    """A routed ``Transport`` (see the module docstring)."""

    def __init__(self, routes: dict[str, Any] | None = None) -> None:
        self.routes: dict[str, Any] = dict(routes or {})
        self.calls: list[tuple[str, str, Any]] = []
        #: Each call's headers, in the order of :attr:`calls`.
        self.headers: list[dict[str, str]] = []

    def request(self, method, url, *, headers, body, timeout):
        from omnia.core.intelligence.providers.infer.contract import TransportResponse

        parts = urlsplit(url)
        self.calls.append(
            (method, parts.path + (f"?{parts.query}" if parts.query else ""), body)
        )
        self.headers.append(dict(headers))
        status, payload = self._answer(f"{method} {parts.path}")
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return TransportResponse(status, {}, raw)

    def stream(self, method, url, *, headers, body, timeout):
        raise NotImplementedError("not used by these tests")

    def _answer(self, route: str) -> tuple[int, Any]:
        default = HEALTHY if route == "GET /health" else NOT_A_ROUTE
        answer = self.routes.get(route, default)
        if isinstance(answer, list):
            return answer.pop(0) if len(answer) > 1 else answer[0]
        return answer

    def sent(self, method: str, path: str) -> list[Any]:
        """The decoded JSON bodies of every ``method path`` call (query strings ignored)."""
        return [
            json.loads(body) if body else None
            for m, p, body in self.calls
            if m == method and p.split("?")[0] == path
        ]

    def asked(self, method: str, path: str) -> int:
        """How many times ``method path`` was called."""
        return len(self.sent(method, path))

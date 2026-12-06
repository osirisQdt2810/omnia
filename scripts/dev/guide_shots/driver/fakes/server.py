"""No network in a shot, and a canned omnia-infer server behind every endpoint (:class:`CannedServer`).

Every HTTP request Omnia makes goes through one transport seam, ``UrllibHttpClient._open`` (and
its streaming twin), the seam its own tests and benchmark substitute. For the length of a shot
the harness substitutes it too: a request to an omnia-infer endpoint (``/capabilities``,
``/setup``, ``/setup/job``, ``/settings``, ``/models``) is answered by a canned server, and any
other request fails as if offline. No picture can then depend on, or reveal, a real server.

The canned server is an omnia-infer 0.5 that runs each model in its own mode (ADR-067): two text
models and two speech models, one of each downloaded, the text model served on the GPU and the
speech model on the CPU. Its setup job is the shot's ``server_job`` fake: ``idle`` (no job),
``fetching`` (a model download part-way) or ``done``; a model picked on the card starts a fetch.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.parse
from copy import deepcopy
from typing import Any, Optional

#: The models the canned server offers, per kind and mode: one of each kind is downloaded.
_TEXT = [
    {"id": "qwen2.5-1.5b-instruct", "size_mb": 1100, "needs_mib": 2048},
    {"id": "llama-3.2-3b-instruct", "size_mb": 2000, "needs_mib": 4096},
]
_STT = [
    {"id": "whisper-small", "size_mb": 460, "needs_mib": 1024, "language": "multi"},
    {"id": "whisper-medium", "size_mb": 1530, "needs_mib": 2560, "language": "multi"},
]
#: What it serves: the 0.4 keys older clients read, and each model with its own mode (0.5).
_SERVED = {
    "mode": "gpu",
    "text": "qwen2.5-1.5b-instruct",
    "stt": ["whisper-small"],
    "choices": {
        "text": {"model": "qwen2.5-1.5b-instruct", "mode": "gpu", "runs_on": "gpu"},
        "stt": [{"model": "whisper-small", "mode": "cpu", "runs_on": "cpu"}],
    },
    "on_gpu": ["qwen2.5-1.5b-instruct"],
}


def _models(models: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    return [
        {
            **model,
            "runs_on": mode,
            "fits": True,
            "recommended": index == 0,
            "present": index == 0,
        }
        for index, model in enumerate(models)
    ]


#: ``GET /capabilities``: what the canned server's machine can run.
CAPABILITIES: dict[str, Any] = {
    "version": "0.5.0",
    "os": "Linux",
    "arch": "x86_64",
    "current_mode": "gpu",
    "modes": {
        "cpu": {"supported": True, "backend": "llama.cpp (CPU)", "engine_ready": True},
        "gpu": {"supported": True, "backend": "llama.cpp (CUDA)", "engine_ready": True},
    },
    "models": {
        "text": {mode: _models(_TEXT, mode) for mode in ("cpu", "gpu")},
        "stt": {mode: _models(_STT, mode) for mode in ("cpu", "gpu")},
    },
    "models_present": [_TEXT[0]["id"], _STT[0]["id"]],
    "selection": _SERVED,
    "control": {"can_setup": True},
    "engines": {"faster_whisper": {"installed": True}},
    "disk": {"free_mib": 51200},
}
#: The setup job each ``server_job`` fake shows.
JOBS: dict[str, dict[str, Any]] = {
    "idle": {"state": "idle"},
    "fetching": {
        "id": "job-1",
        "state": "fetching",
        "step": "model",
        "name": _TEXT[1]["id"],
        "percent": 45,
        "done": 900,
        "total": 2000,
    },
    "done": {"id": "job-1", "state": "done", "step": "load", "percent": 100},
}
_SETTINGS = {"idle_timeout_minutes": 30, "default_idle_timeout_minutes": 30}


class CannedServer:
    """The transport every shot's HTTP requests go to (see the module docstring)."""

    def __init__(self) -> None:
        self._job = "idle"
        self._saved: list[tuple[str, Any]] = []

    def apply(self, job: str) -> None:
        """Answer every request from the canned server, its setup job at ``job``."""
        from omnia.core.network.http.urllib_client import UrllibHttpClient

        self._job = job
        server = self

        def open_(_client: Any, request: Any) -> bytes:
            return server.respond(request)

        def open_stream(_client: Any, request: Any, _timeout: Any = None) -> Any:
            return io.BytesIO(server.respond(request))

        for name, stand_in in (("_open", open_), ("_open_stream", open_stream)):
            self._saved.append((name, UrllibHttpClient.__dict__[name]))
            setattr(UrllibHttpClient, name, stand_in)

    def withdraw(self) -> None:
        """Let requests go out again (only outside a shot)."""
        from omnia.core.network.http.urllib_client import UrllibHttpClient

        for name, real in reversed(self._saved):
            setattr(UrllibHttpClient, name, real)
        self._saved.clear()
        self._job = "idle"

    def respond(self, request: Any) -> bytes:
        """The body for ``request`` (a ``urllib.request.Request``), as JSON bytes.

        Raises:
            urllib.error.URLError: Not an omnia-infer endpoint: as if offline.
        """
        method = request.get_method()
        path = urllib.parse.urlsplit(request.full_url).path.rstrip("/")
        body = self.answer(method, path, request.data)
        if body is None:
            raise urllib.error.URLError("no network while a guide picture is taken")
        return json.dumps(body).encode("utf-8")

    def answer(
        self, method: str, path: str, data: Optional[bytes] = None
    ) -> Optional[dict[str, Any]]:
        """What the canned server answers ``method path``; None for anything it is not."""
        if path.endswith("/capabilities") and method == "GET":
            return deepcopy(CAPABILITIES)
        if path.endswith("/setup/job") and method == "DELETE":
            self._job = "idle"
            return {
                "job": {"id": "job-1", "state": "cancelled"},
                "selection": deepcopy(_SERVED),
            }
        if path.endswith("/setup"):
            if method == "PUT":
                self._job = "fetching"
            return {"job": deepcopy(JOBS[self._job]), "selection": deepcopy(_SERVED)}
        if path.endswith("/stop") and method == "POST":
            return {"stopped": True}
        if path.endswith("/settings"):
            sent = json.loads(data) if method == "PUT" and data else {}
            return {**_SETTINGS, **sent}
        if path.endswith("/models") and method == "GET":
            ids = [model["id"] for model in (*_TEXT, *_STT)]
            return {
                "object": "list",
                "data": [{"id": i, "object": "model"} for i in ids],
            }
        return None

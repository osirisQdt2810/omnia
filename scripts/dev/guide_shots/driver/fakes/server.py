"""No network in a shot, and a canned omnia-infer server behind every endpoint (:class:`CannedServer`).

Every HTTP request Omnia makes goes through one transport seam, ``UrllibHttpClient._open`` (and
its streaming twin), the seam its own tests and benchmark substitute. For the length of a shot
the harness substitutes it too: a request to an omnia-infer endpoint (its 0.8 ``/admin`` and
``/v1`` routes, ``/health``) is answered by a canned server, and any other request fails as if
offline. No picture can then depend on, or reveal, a real server.

The canned server is an omnia-infer 0.8 that runs each model in a mode of its own (ADR-067): two
text models and two speech models supported, one of each installed, the text model loaded on
the GPU now, and a third text model whose runtime is not prepared yet. Its job is the shot's
``server_job`` fake: ``idle`` (no job), ``fetching`` (a download part-way), ``done``, or
``preparing`` (the second text model's runtime part-way, as a Download on the card does);
a model downloaded from the card starts a fetch, and a removal is done at once.
"""

from __future__ import annotations

import io
import json
import urllib.error
import urllib.parse
from copy import deepcopy
from typing import Any, Optional

_DISK = {"weights_mib": 1560, "envs_mib": 1400, "free_mib": 51200}


def _mode(
    weights: str, size: int, loaded: bool = False, env: str = "prepared"
) -> dict[str, Any]:
    return {
        "availability": "available",
        "env": env,
        "env_mib": 150,
        "supported": env == "prepared",
        "installed": weights == "present",
        "weights": weights,
        "weights_mib": size,
        "loaded": loaded,
    }


def _model(
    model_id: str,
    kind: str,
    name: str,
    size: int,
    present: bool,
    on_gpu: bool = False,
    env: str = "prepared",
) -> dict:
    weights = "present" if present else "absent"
    # A Whisper model reads a prompt and scores candidate transcripts (omnia-infer 1.3).
    capabilities = ["prompt", "word_timestamps", "score"] if kind == "stt" else []
    return {
        "id": model_id,
        "kind": kind,
        "name": name,
        "licence": "Apache-2.0",
        "size_mib": size,
        "modes": {
            "cpu": _mode(weights, size, env=env),
            "gpu": _mode(weights, size, loaded=on_gpu, env=env),
        },
        "language": "multi" if kind == "stt" else "",
        "installed_mib": size if present else 0,
        "capabilities": capabilities,
    }


#: ``GET /admin/models``: what the canned server supports; one of each kind installed, the
#: text model loaded on the GPU now; Gemma's runtime is not prepared (no endpoint lists it).
MODELS: list[dict[str, Any]] = [
    _model("qwen2.5-1.5b-instruct", "text", "Qwen2.5 1.5B Instruct", 1100, True, True),
    _model("llama-3.2-3b-instruct", "text", "Llama 3.2 3B Instruct", 2000, False),
    _model("gemma-2-2b-it", "text", "Gemma 2 2B", 1600, False, env="not_prepared"),
    _model("whisper-small", "stt", "Whisper small", 460, True),
    _model("whisper-medium", "stt", "Whisper medium", 1530, False),
]
#: ``GET /admin/machine``: a Linux server with one GPU.
MACHINE: dict[str, Any] = {
    "os": "linux",
    "arch": "x86_64",
    "python": "3.12.3",
    "cpu": {"cores": 16},
    "ram_mib": 64000,
    "gpus": [
        {
            "backend": "cuda",
            "index": 0,
            "name": "NVIDIA GPU",
            "memory_total_mib": 24000,
        }
    ],
    "mode_support": {"cpu": {"supported": True}, "gpu": {"supported": True}},
}
#: The install job each ``server_job`` fake shows (``idle``: none).
JOBS: dict[str, Optional[dict[str, Any]]] = {
    "idle": None,
    "fetching": {
        "id": "job-1",
        "kind": "fetch",
        "target": "llama-3.2-3b-instruct",
        "state": "running",
        "percent": 45.0,
    },
    "done": {
        "id": "job-1",
        "kind": "fetch",
        "target": "llama-3.2-3b-instruct",
        "state": "done",
        "percent": 100.0,
    },
    "preparing": {
        "id": "job-3",
        "kind": "prepare",
        "target": "llama-3.2-3b-instruct",
        "state": "running",
        "percent": 42.0,
    },
}
#: What a removal answers: done at once, with what it freed.
REMOVED: dict[str, Any] = {
    "id": "job-2",
    "kind": "remove",
    "target": "whisper-small",
    "state": "done",
    "percent": 100.0,
    "freed_mib": 460,
}
_SETTINGS = {"idle": {"minutes": 30, "by_device": {}}, "queue": {}}


class CannedServer:
    """The transport every shot's HTTP requests go to (see the module docstring)."""

    def __init__(self) -> None:
        self._job = "idle"
        self._saved: list[tuple[str, Any]] = []

    def apply(self, job: str) -> None:
        """Answer every request from the canned server, its install job at ``job``."""
        from omnia.core.system.network.transport.stdlib import UrllibHttpClient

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
        from omnia.core.system.network.transport.stdlib import UrllibHttpClient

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

    def models(self) -> list[dict[str, Any]]:
        """:data:`MODELS`, the runtime a ``preparing`` job works on shown preparing."""
        models = deepcopy(MODELS)
        job = JOBS[self._job]
        if job is not None and job["kind"] == "prepare":
            for model in models:
                if model["id"] == job["target"]:
                    for state in model["modes"].values():
                        state.update(env="preparing", supported=False, job_id=job["id"])
        return models

    def answer(self, method: str, path: str, data: Optional[bytes] = None) -> Any:
        """What the canned server answers ``method path``; None for anything it is not."""
        job = JOBS[self._job]
        if path.endswith("/health"):
            return {"status": "ok", "version": "0.8.0"}
        if path.endswith("/admin/machine"):
            return deepcopy(MACHINE)
        if path.endswith("/admin/models") and method == "GET":
            return {"models": self.models(), "disk": dict(_DISK), "can_manage": True}
        if path.endswith("/fetch") and method == "POST":
            self._job = "fetching"
            return deepcopy(JOBS["fetching"])
        if "/admin/models/" in path and method == "DELETE":
            return deepcopy(REMOVED)
        if path.endswith("/admin/jobs") and method == "GET":
            return [deepcopy(job)] if job is not None else []
        if "/admin/jobs/" in path:
            if method == "DELETE":
                self._job = "idle"
                return {**deepcopy(JOBS["fetching"]), "state": "cancelled"}
            return deepcopy(job) if job is not None else None
        if path.endswith("/admin/stop") and method == "POST":
            return {"stopped": True}
        if path.endswith("/admin/settings"):
            sent = json.loads(data) if method == "PUT" and data else {}
            return {**_SETTINGS, **sent}
        if path.endswith("/v1/models") and method == "GET":
            return {
                "object": "list",
                "data": [
                    {"id": m["id"], "object": "model"}
                    for m in self.models()
                    if any(mode["supported"] for mode in m["modes"].values())
                ],
            }
        return None

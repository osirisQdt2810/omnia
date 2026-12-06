"""Remote control of a self-hosted endpoint: free its GPU now, set how long a model stays, and
choose its mode and models.

A server of the user's own (omnia-infer) loads a model onto the GPU on first use and stops it
after it has sat idle for a while. Optional endpoints let Omnia steer it from the Keys card, all
at the server ROOT rather than under the OpenAI API path:

- ``GET  {root}/settings`` -> ``{"idle_timeout_minutes", "default_idle_timeout_minutes"}``
- ``PUT  {root}/settings`` with ``{"idle_timeout_minutes": N}`` (1..1440) -> the same shape; with
  ``"device": "gpu"`` (0.5+) only the GPU's models get N, read back from
  ``device_idle_timeout_minutes``
- ``POST {root}/stop`` -> ``{"stopped": true}``; with ``{"device": "gpu"}`` (0.5+) only the
  models on the GPU stop
- ``GET  {root}/capabilities`` -> the machine's CPU/GPU modes and its models per kind (0.3+)
- ``GET  {root}/setup`` -> what it serves and its last setup job (0.4+)
- ``PUT  {root}/setup`` with ``{"mode"?, "text"?, "stt"?, "load"?}`` -> 202 and the job; an admin
  key only (403 ``forbidden`` otherwise). From 0.5 each kind may name its own mode:
  ``{"text": {"model", "mode"}, "stt": [{"model", "mode"}], "image": {...}}``
- ``DELETE {root}/setup/job`` -> cancels the job's download (an admin key)

A refusal carries ``{"error": {"message", "type"}}``: :class:`ServerRefusedError` keeps both, so
a caller can show the code's words and the server's own sentence.

They are an extension, not part of the OpenAI shape: a stock server (vLLM, Ollama, LM Studio)
answers 404, which :class:`RemoteControlUnsupportedError` reports as a fact about the server rather
than as a failure. Pure: no ``aqt``/``anki``; the HTTP client is injected. Calls block, so run
them off the Qt main thread.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from omnia.core.network.http import HttpClient
from omnia.core.providers.errors import ProviderError


class RemoteControlUnsupportedError(ProviderError):
    """The server answered 404: it has no remote control. Not an error to show as one."""


class ServerRefusedError(ProviderError):
    """The server refused with ``{"error": {"message", "type"}}``; ``code`` is the type."""

    def __init__(self, message: str, *, status_code: int | None, code: str) -> None:
        super().__init__(message, status_code=status_code)
        self.code = code


@dataclass(frozen=True)
class ServerSettings:
    """How long an idle model keeps its GPU, now and by the server's own default (minutes).

    Kept as the server's numbers, fractions included: its config file may say 7.5, and only a
    value Omnia sends is held to whole minutes.
    """

    idle_timeout_minutes: float
    default_idle_timeout_minutes: float

    @classmethod
    def from_answer(cls, payload: Any) -> ServerSettings:
        """Read a ``/settings`` answer: the GPU's own timeout where the server keeps one per
        device (0.5+), else the one every model has.

        Raises:
            ProviderError: when the answer is not one.
        """
        values: list[float] = []
        for key in ("idle_timeout_minutes", "default_idle_timeout_minutes"):
            value = payload.get(key) if isinstance(payload, dict) else None
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                    f"Not a settings answer: {str(payload)[:200]}"
                )
            values.append(value)
        devices = payload.get("device_idle_timeout_minutes")
        gpu = devices.get("gpu") if isinstance(devices, dict) else None
        if isinstance(gpu, (int, float)) and not isinstance(gpu, bool):
            values[0] = gpu
        return cls(values[0], values[1])

    def to_payload(self) -> dict[str, float]:
        """The shape the page receives — the server's own."""
        return {
            "idle_timeout_minutes": self.idle_timeout_minutes,
            "default_idle_timeout_minutes": self.default_idle_timeout_minutes,
        }


class ServerControl:
    """The remote-control endpoints of one server, addressed by the card's Base URL + key."""

    def __init__(self, base_url: str, api_key: str, http: HttpClient) -> None:
        self._root = self.root_url(base_url)
        self._api_key = api_key
        self._http = http

    @staticmethod
    def root_url(base_url: str) -> str:
        """The server root: ``base_url`` without trailing slashes and one trailing ``/v1``.

        Only a whole ``/v1`` segment goes; any other path (``/custom``, the ``/api`` of
        ``/api/v1``) is where the user put the server, so it stays.
        """
        url = base_url.strip().rstrip("/")
        if url.endswith("/v1"):
            url = url[: -len("/v1")].rstrip("/")
        return url

    @classmethod
    def same_server(cls, one: str, other: str) -> bool:
        """Whether two Base URLs reach the same server (``localhost`` is ``127.0.0.1``)."""

        def where(url: str) -> str:
            return cls.root_url(url).lower().replace("://localhost", "://127.0.0.1")

        return bool(where(one)) and where(one) == where(other)

    def settings(self) -> ServerSettings:
        """The idle timeout now in force, and the server's default."""
        url = f"{self._root}/settings"
        return ServerSettings.from_answer(
            self._call(url, lambda: self._http.get_json(url, headers=self._headers()))
        )

    def set_idle_timeout(
        self, minutes: int, device: str | None = None
    ) -> ServerSettings:
        """Keep an idle model on the GPU for ``minutes`` (the server accepts 1..1440).

        ``device="gpu"`` (0.5+) sets it for the GPU's models only; None for every model, as an
        older server always does. The range is the server's to enforce: its refusal comes back
        with its own message.
        """
        url = f"{self._root}/settings"
        payload: dict[str, Any] = {"idle_timeout_minutes": minutes}
        if device:
            payload["device"] = device
        return ServerSettings.from_answer(
            self._call(
                url,
                lambda: self._http.put_json(url, payload, headers=self._headers()),
            )
        )

    def capabilities(self) -> dict[str, Any] | None:
        """What the server's machine can run (omnia-llm 0.3+), or None for an older server.

        ``GET {root}/capabilities``: the modes (CPU, GPU) with their backend or the reason one
        cannot run, the models per kind and mode, and (0.4+) whether this key may change them.
        A server without it answers 404, which is an older server or another kind, not a
        failure: None.

        Raises:
            ProviderError: The server refused (a wrong key) or could not be reached.
        """
        url = f"{self._root}/capabilities"
        try:
            return self._call(
                url, lambda: self._http.get_json(url, headers=self._headers())
            )
        except RemoteControlUnsupportedError:
            return None

    def stop(self, device: str | None = None) -> None:
        """Stop the server's running models now, freeing its GPU.

        ``device="gpu"`` (omnia-infer 0.5+) stops only the models on the GPU, so a speech model
        on the CPU keeps serving; None stops every one, as an older server always does.
        """
        url = f"{self._root}/stop"
        body = {"device": device} if device else {}
        self._call(
            url, lambda: self._http.post_json(url, body, headers=self._headers())
        )

    def setup_status(self) -> dict[str, Any] | None:
        """What the server serves and its last setup job (omnia-infer 0.4+), or None for an
        older server (404).

        Raises:
            ProviderError: The server refused (a wrong key) or could not be reached.
        """
        url = f"{self._root}/setup"
        try:
            return self._call(
                url, lambda: self._http.get_json(url, headers=self._headers())
            )
        except RemoteControlUnsupportedError:
            return None

    def request_setup(
        self,
        *,
        mode: str | None = None,
        text: str | None = None,
        stt: Sequence[str] | None = None,
        load: bool = True,
    ) -> dict[str, Any] | None:
        """Ask the server to switch to ``mode`` and serve ``text`` / ``stt`` (None keeps each).

        It answers at once (202) with the job it started, which :meth:`setup_status` follows.
        None for an older server (404).

        Raises:
            ServerRefusedError: Refused with a code (``forbidden``, ``busy``, ``disk_full``…).
            ProviderError: The server could not be reached.
        """
        body: dict[str, Any] = {"load": load}
        if mode is not None:
            body["mode"] = mode
        if text is not None:
            body["text"] = text
        if stt is not None:
            body["stt"] = list(stt)
        url = f"{self._root}/setup"
        try:
            return self._call(
                url, lambda: self._http.put_json(url, body, headers=self._headers())
            )
        except RemoteControlUnsupportedError:
            return None

    def select_models(
        self, selection: dict[str, Any], *, load: bool = True
    ) -> dict[str, Any] | None:
        """Ask the server (0.5+) to serve each kind's model in its own mode.

        ``selection`` is ``{"text": {"model", "mode"}, "stt": [{"model", "mode"}], "image":
        {...}}``; a kind left out keeps its current choice. Answered like
        :meth:`request_setup` (202 and the job; None for a server without the setup API).

        Raises:
            ServerRefusedError: Refused with a code (``unsupported_mode`` names the kind).
            ProviderError: The server could not be reached.
        """
        body: dict[str, Any] = {**selection, "load": load}
        url = f"{self._root}/setup"
        try:
            return self._call(
                url, lambda: self._http.put_json(url, body, headers=self._headers())
            )
        except RemoteControlUnsupportedError:
            return None

    def cancel_setup(self) -> dict[str, Any] | None:
        """Cancel the running setup job's download; the server's config stays as it was.

        None for an older server (404), as :meth:`setup_status` answers.

        Raises:
            ServerRefusedError: ``no_job`` / ``too_late`` (409), ``forbidden`` (403).
            ProviderError: The server could not be reached.
        """
        url = f"{self._root}/setup/job"
        try:
            return self._call(
                url, lambda: self._http.delete_json(url, headers=self._headers())
            )
        except RemoteControlUnsupportedError:
            return None

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self._api_key}"}

    @staticmethod
    def _call(url: str, request: Callable[[], dict[str, Any]]) -> dict[str, Any]:
        """Run ``request``; a 404 becomes :class:`RemoteControlUnsupportedError`, and a refusal
        carrying ``{"error": {"message"}}`` is re-raised with just that message.

        The message is what the user can act on ("must be from 1 to 1440"); the HTTP client's
        own wording wraps it in a status line and the full address.
        """
        try:
            return request()
        except ProviderError as exc:
            if exc.status_code == 404:
                raise RemoteControlUnsupportedError(
                    "This server does not support remote control.", status_code=404
                ) from exc
            message, code = ServerControl._server_error(exc, url)
            if not message:
                raise
            raise ServerRefusedError(
                message, status_code=exc.status_code, code=code
            ) from exc

    @staticmethod
    def _server_error(exc: ProviderError, url: str) -> tuple[str, str]:
        """The ``error.message`` and ``error.type`` of the body behind ``exc`` (``""`` each
        when there is none)."""
        prefix = f"HTTP {exc.status_code} from {url}: "
        text = str(exc)
        if not text.startswith(prefix):
            return "", ""
        try:
            body = json.loads(text[len(prefix) :])
        except ValueError:
            return "", ""
        error = body.get("error") if isinstance(body, dict) else None
        if not isinstance(error, dict) or not error.get("message"):
            return "", ""
        return str(error["message"]), str(error.get("type") or "")

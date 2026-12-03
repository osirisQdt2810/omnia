"""An OpenAI-compatible voice whose server Omnia can start itself in a managed venv (ADR-005).

viet-tts and kokoro are the same shape: a PyTorch model that cannot live in Anki's interpreter,
served from an add-on-managed venv as a localhost ``/v1/audio/speech`` endpoint, OR — when the
user says so — a server they run elsewhere. :class:`ManagedServerTTS` owns that flow once:

1. **managed** → ask the :class:`NativeRuntimeManager` to start/reuse the server (it raises the
   "enable it in Advanced" error when the runtime is not installed, before anything else runs);
2. :meth:`_after_start` — a hook for what must happen between "listening" and "speak" (kokoro
   waits there for its first-use weights download);
3. POST the OpenAI-compatible request at the address just returned, through the transport
   :meth:`_server_http` chooses;
4. a failed request names the server it went to.

A subclass whose server serialises inference gives itself a :attr:`REQUEST_GATE` lock. Every
call on the managed path then holds it, so a batch generating on eight threads keeps a
single request in flight instead of eight that queue in the server past their own timeout and
get re-sent while the server is still working on them.

Pure module — no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import contextlib
import threading
from typing import ClassVar, Optional

from omnia.core.i18n import Text, message_of
from omnia.core.network.http import HttpClient
from omnia.core.providers.errors import ProviderError
from omnia.core.providers.tts.openai_compatible import OpenAICompatibleTTS
from omnia.core.providers.tts.speed import NORMAL
from omnia.core.runtime.native_runtime import (
    NativeRuntimeManager,
    NativeRuntimeSpec,
    default_manager,
)


class ManagedServerTTS(OpenAICompatibleTTS):
    """Template for a voice served by a managed sidecar, or by a server at ``base_url``.

    Subclasses set :attr:`SPEC` and :attr:`SERVER_LABEL`, build themselves with
    ``managed=...``, and may override :meth:`_after_start` / :meth:`_server_http`.
    """

    #: The sidecar runtime this voice starts when managed.
    SPEC: ClassVar[NativeRuntimeSpec]
    #: How error messages name the server ("viet-tts", "Kokoro").
    SERVER_LABEL: ClassVar[str] = ""
    #: Held around every managed request when set: one request in flight per process (see the
    #: module docstring). A subclass sets its OWN lock; None means requests run concurrently.
    REQUEST_GATE: ClassVar[Optional[threading.Lock]] = None

    def __init__(
        self,
        *,
        managed: bool,
        manager: Optional[NativeRuntimeManager] = None,
        api_key: str,
        base_url: str,
        model: str,
        voice: str,
        http: Optional[HttpClient] = None,
        response_format: str = "mp3",
    ) -> None:
        """Initialise the provider. Pure construction: nothing is started.

        Args:
            managed: Start/reuse the managed sidecar (True) or use ``base_url`` as-is (False).
            manager: Native runtime manager (injected by tests; default: the process one).
            api_key: Sent as a Bearer token; neither managed server checks it.
            base_url: The server to use when not managed.
            model: The ``model`` field of the request.
            voice: Default voice id.
            http: Transport for the unmanaged path (and, by default, the managed one).
            response_format: The audio container to ask for.
        """
        super().__init__(
            api_key=api_key,
            base_url=base_url,
            model=model,
            voice=voice,
            http=http,
            response_format=response_format,
        )
        self._managed = managed
        self._manager = manager

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = NORMAL,
    ) -> bytes:
        if not self._managed:
            return self._speak(text, voice, speed, self._base_url, self._http)
        with self.REQUEST_GATE or contextlib.nullcontext():
            host, port = (self._manager or default_manager()).ensure_running(self.SPEC)
            root = f"http://{host}:{port}"
            self._after_start(root, text)
            return self._speak(
                text, voice, speed, f"{root}/v1", self._server_http(text)
            )

    def _after_start(self, root: str, text: str) -> None:
        """Run between "the server is listening" and the request (nothing by default).

        Args:
            root: ``http://host:port`` of the managed server.
            text: What is about to be spoken.
        """

    def _server_http(self, text: str) -> HttpClient:
        """The transport for a request to the MANAGED server (the injected one by default)."""
        return self._http

    def _speak(
        self,
        text: str,
        voice: Optional[str],
        speed: float,
        base_url: str,
        http: HttpClient,
    ) -> bytes:
        try:
            return self._post_speech(
                text, voice=voice, speed=speed, base_url=base_url, http=http
            )
        except ProviderError as exc:
            raise ProviderError(
                Text(
                    "{error}. Is the {server} server reachable at {url}?",
                    "{error}. Server {server} có kết nối được tại {url} không?",
                ).format(error=message_of(exc), server=self.SERVER_LABEL, url=base_url),
                status_code=exc.status_code,
            ) from exc

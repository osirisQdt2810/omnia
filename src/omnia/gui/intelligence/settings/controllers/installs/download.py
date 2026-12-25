"""An endpoint card's model rows in 🔑 Keys, and the downloads they start (omnia-infer 0.8).

An omnia-infer endpoint lists every model it supports (offered, and its runtime prepared), each
installed for a mode or not (``/admin/models``), and whether the card's key may install and
remove them (``can_manage``). Each model row of the card (Text, Image, Speech, Sound, Sentence
embedding, Text in pictures) is a model list beside a CPU | GPU control, drawn from it, for this computer's
omnia-infer and a remote one alike. The unit installed is a model in a mode:

* ``endpoint_capabilities`` reads it and pushes it to ``window.__snEndpointCapabilities``: the
  supported models per kind and mode, each "Installed · 1.5 GB" or "Download · 1.6 GB", what
  is loaded now, and whether this key may install and remove (``control``); ``{unsupported}``
  for a server that is not an omnia-infer (the card keeps its plain model lists); an
  omnia-infer older than 0.8 is said;
* ``endpoint_models`` lists an endpoint's models of a kind for the page's model pickers
  (:class:`~omnia.core.intelligence.providers.hub.views.ModelListRequest`), and a TTS model's
  voices;
* ``endpoint_install`` is a model's **Download** in its row's list, in the row's mode: ONE
  button whatever the model needs. A model whose runtime is not prepared yet (``preparable``,
  omnia-infer 1.1, ADR-100) has it prepared first (``POST /admin/models/{id}/prepare``; on a
  remote card only once the learner confirmed it, ``confirmed``), then its weights fetched
  (``POST /admin/models/{id}/fetch``), the two followed as one bar
  (:class:`~omnia.core.system.native_runtimes.omnia_infer.report.DownloadShare`).
  ``endpoint_job`` follows the downloads (the card asks about once a second) and
  ``endpoint_job_cancel`` cancels one; each pushes to ``window.__snEndpointSetup``. When a
  download is done, its row's model and mode are written onto the card (``text_model`` /
  ``text_mode``, …), so every feature using the endpoint uses them; the payload's
  ``remembered`` says which (the card's rows follow it). A sounds model (kind ``phonemes``,
  ADR-101) is downloaded the same way but written nowhere: it is never the card's speech
  model, and the Pronunciation check's Sounds mode lists it once it is installed. The
  downloads are kept on the card (``pending_pick``:
  ``"<job>|<kind>|<model>|<mode>|<phase>|<runtime MiB>|<weights MiB>"`` entries joined by
  ``;``, ``phase`` ``prepare`` or ``fetch``), so one still running when Anki closes is written
  onto the card when the card next reads it. A download or a prepare that failed or was
  cancelled changes nothing.

The key: the card's API key, the one key it has (``can_manage`` says what it may do); the
managed endpoint's own key is already an admin one. Every refusal shows Omnia's words for its
code (``409 model_not_prepared`` says where the model is prepared), never a bare status.

The managed server may not be running: a download starts it first (the runtime's waker, which
refuses with "press Restart" when the learner stopped it); merely drawing the card never does.

Every call runs off the Qt thread (``uses_collection=False``); results come back by push. A
profile close stops a call between two requests to the server
(:data:`~omnia.core.system.concurrency.shutdown.SHUTDOWN`); the downloads themselves go on on
the server and are settled the next time the card reads them. Only loaded inside Anki.
"""

from __future__ import annotations

import dataclasses
import json
import threading
from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.intelligence.providers.stt.phonemes import PhonemeModels
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.core.system.concurrency.shutdown import SHUTDOWN, StopSignal
from omnia.core.system.native_runtimes.omnia_infer.report import (
    DownloadShare,
    JobStatus,
)
from omnia.gui.intelligence.settings.context import AiSettingsContext
from omnia.gui.intelligence.settings.controllers.installs.card import EndpointCard

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.system.native_runtimes.omnia_infer import OmniaInferRuntime

_MODES = ("cpu", "gpu")
#: The kinds a card's rows install a model for, and the card field each is written to.
_KIND_FIELDS = {
    "text": "text_model",
    "image": "image_model",
    "stt": "stt_model",
    "tts": "tts_model",
    "embeddings": "embedding_model",
    "ocr": "ocr_model",
    "vad": "vad_model",
    # A sounds model is downloaded from the Speech row, but never written onto the card.
    "phonemes": "",
}
#: The card field each kind's mode is written to.
_MODE_FIELDS = {
    "text": "text_mode",
    "image": "image_mode",
    "stt": "stt_mode",
    "tts": "tts_mode",
    "embeddings": "embedding_mode",
    "ocr": "ocr_mode",
    "vad": "vad_mode",
}
_ENDED = ("done", "failed", "cancelled")


_PHASES = ("prepare", "fetch")


@dataclass(frozen=True)
class _Download:
    """One Download a card started: its job, the row it goes onto when done, whether the job
    prepares the model's runtime (its fetch follows) or fetches its weights, and the two
    parts' sizes (one bar for both, :class:`DownloadShare`).
    """

    job_id: str
    kind: str
    model: str
    mode: str
    phase: str = "fetch"
    runtime_mib: int = 0
    weights_mib: int = 0

    def entry(self) -> str:
        return (
            f"{self.job_id}|{self.kind}|{self.model}|{self.mode}|{self.phase}"
            f"|{self.runtime_mib}|{self.weights_mib}"
        )

    @classmethod
    def read(cls, entry: str) -> Optional[_Download]:
        parts = entry.split("|")
        if (
            len(parts) != 7
            or not parts[0]
            or parts[1] not in _KIND_FIELDS
            or parts[4] not in _PHASES
            or not (parts[5].isdigit() and parts[6].isdigit())
        ):
            return None
        job_id, kind, model, mode, phase = parts[:5]
        return cls(job_id, kind, model, mode, phase, int(parts[5]), int(parts[6]))

    def payload(self, status: JobStatus) -> dict[str, Any]:
        """``status`` of its job as the card draws it: the whole Download's bar."""
        share = DownloadShare(self.runtime_mib, self.weights_mib)
        return {
            **share.overall(status, self.phase).payload(),
            "model": self.model,
            "row": self.kind,
        }


class ModelDownloadController:
    """An endpoint card's model rows: read the server, download on Save, follow the jobs.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        runtime: Returns the process-wide omnia-infer runtime; injected by tests.
        admin: Builds the :class:`InferAdmin` a call goes through, given whether the card just
            drew (``auto``: gives up fast); injected by tests (a mocked ``Transport``).
    """

    #: Guards the read-check-write of a card's ``pending_pick`` (the downloads its Save
    #: started): only a done download writes onto the card, only its row, once; any end of it
    #: (done, failed, cancelled, gone) forgets it.
    _pending_lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(
        self,
        ctx: AiSettingsContext,
        runtime: Optional[Callable[[], OmniaInferRuntime]] = None,
        admin: Optional[Callable[[bool], InferAdmin]] = None,
    ) -> None:
        self._ctx = ctx
        self._card = EndpointCard(ctx)
        self._runtime_factory = runtime
        self._admin_factory = admin

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "endpoint_capabilities": self.on_endpoint_capabilities,
            "endpoint_install": self.on_endpoint_install,
            "endpoint_job": self.on_endpoint_job,
            "endpoint_job_cancel": self.on_endpoint_job_cancel,
            "endpoint_models": self.on_endpoint_models,
        }

    def on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models (or a TTS model's voices) for the page's pickers."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        return ModelListRequest(self._ctx.repo.llm_settings, self._ctx.eval_js)(data)

    # --- reading ---------------------------------------------------------------------------
    def on_endpoint_capabilities(self, data: dict[str, Any]) -> None:
        """Ask the card's server what it can run (off-thread; pushed back).

        ``auto`` (the card just drew) gives up fast and never starts the managed server; its
        Try again (offered beside a failure) starts it when the learner left it running.
        """
        from omnia.core.intelligence.providers.infer import NotInferServerError

        provider = str(data.get("provider", ""))
        config = self._card.config_of(provider, data)
        if not config["base_url"] or not config["api_key"]:
            self._push("__snEndpointCapabilities", provider, {"unsupported": True})
            return
        auto = bool(data.get("auto"))
        managed = self._is_managed(provider)

        def ask() -> dict[str, Any]:
            if managed and not self._woken(start=not auto):
                return {"managed": True, "not_running": True}
            try:
                caps = self._admin(auto).catalog(config, engines=True)
            except NotInferServerError:
                return {"unsupported": True}
            return {**caps.payload(), "managed": managed}

        anki_compat.run_in_background(
            ask,
            on_success=lambda payload: self._push(
                "__snEndpointCapabilities", provider, payload
            ),
            on_failure=lambda exc: self._push(
                "__snEndpointCapabilities", provider, self._card.failure_of(exc)
            ),
            uses_collection=False,
        )

    # --- downloading -----------------------------------------------------------------------
    def on_endpoint_install(self, data: dict[str, Any]) -> None:
        """Start the Download of each pick (a prepare first, for one whose runtime is not
        prepared); pushes the first.

        ``picks``: ``{kind: {model, mode, prepare?, runtime_mib?, weights_mib?}}``. Anything
        else is refused whole: nothing is sent. ``confirmed``: the learner confirmed preparing
        a remote server (ADR-100).
        """
        provider = str(data.get("provider", ""))
        config = self._card.config_of(provider, data)
        if not config["base_url"]:
            self._push("__snEndpointSetup", provider, {"unsupported": True})
            return
        picks = self._picks(data.get("picks"))
        if not picks:
            self._push(
                "__snEndpointSetup",
                provider,
                {
                    "error": t(
                        "The server did not accept the request.",
                        "Server không nhận yêu cầu.",
                    ),
                    "error_code": "bad_request",
                },
            )
            return
        managed = self._is_managed(provider)
        confirmed = data.get("confirmed") is True

        def request(stop: StopSignal) -> dict[str, Any]:
            from omnia.core.intelligence.providers.endpoints import EndpointModelLister

            if managed:
                self._woken(start=True)
            admin = self._admin(False)
            started: list[_Download] = []
            try:
                for pick in picks:
                    if stop.cancelled:
                        break  # the profile is closing: nothing more is started
                    if pick.phase == "prepare":
                        job = admin.prepare(
                            config, pick.model, (pick.mode,), remote_confirmed=confirmed
                        )
                    else:
                        job = admin.install(config, pick.model, pick.mode)
                    started.append(dataclasses.replace(pick, job_id=job.id))
            finally:
                # Kept even when a later row is refused: the ones started go on downloading.
                if started:
                    with type(self)._pending_lock:
                        self._keep(provider, [*self._pending(provider), *started])
                    # What the server has installed is changing: pickers ask again.
                    EndpointModelLister.forget()
            return self._progress(provider, config, admin, stop)

        self._run(provider, request)

    @staticmethod
    def _picks(raw: Any) -> list[_Download]:
        """A page's ``picks`` as Downloads not started yet (no job id); ``[]`` when it is not
        one. A sounds model picked from the Speech row is a ``phonemes`` one: never written
        onto the card as its speech model."""
        if not isinstance(raw, dict) or not raw:
            return []
        picks: list[_Download] = []
        for kind, value in raw.items():
            if kind not in _KIND_FIELDS or not isinstance(value, dict):
                return []
            model, mode = value.get("model"), value.get("mode")
            prepare = value.get("prepare", False)
            sizes = [value.get("runtime_mib", 0), value.get("weights_mib", 0)]
            if (
                not isinstance(model, str)
                or not model
                or mode not in _MODES
                or not isinstance(prepare, bool)
                or not all(isinstance(n, int) and n >= 0 for n in sizes)
            ):
                return []
            if kind == "stt" and PhonemeModels.hears_sounds_only(model):
                kind = "phonemes"
            picks.append(
                _Download(
                    "",
                    kind,
                    model,
                    str(mode),
                    "prepare" if prepare else "fetch",
                    sizes[0] if prepare else 0,
                    sizes[1],
                )
            )
        return picks

    def on_endpoint_job(self, data: dict[str, Any]) -> None:
        """Read the card's downloads (``job_id`` first when given): a done one goes onto the
        card; the payload is the one still running, else how the last one ended."""
        provider = str(data.get("provider", ""))
        config = self._card.config_of(provider, data)

        def read(stop: StopSignal) -> dict[str, Any]:
            return self._progress(provider, config, self._admin(True), stop)

        self._run(provider, read)

    def on_endpoint_job_cancel(self, data: dict[str, Any]) -> None:
        """Cancel one download; the server keeps what it had installed."""
        provider = str(data.get("provider", ""))
        config = self._card.config_of(provider, data)
        job_id = str(data.get("job_id") or "")

        def cancel(stop: StopSignal) -> dict[str, Any]:
            admin = self._admin(False)
            if job_id and not stop.cancelled:
                admin.cancel_job(config, job_id)
            return self._progress(provider, config, admin, stop)

        self._run(provider, cancel)

    # --- following -------------------------------------------------------------------------
    def _progress(
        self,
        provider: str,
        config: dict[str, str],
        admin: InferAdmin,
        stop: Optional[StopSignal] = None,
    ) -> dict[str, Any]:
        """Settle every download that ended; the payload of the first still running (with what
        was written onto the card meanwhile), else of the last that ended, else idle. A prepare
        that is done starts its download in its place; one that failed or was cancelled ends
        there, writing nothing."""
        from omnia.core.intelligence.providers.infer import InferRefusedError

        remembered: dict[str, str] = {}
        running: Optional[dict[str, Any]] = None
        ended: Optional[dict[str, Any]] = None
        for download in self._pending(provider):
            if stop is not None and stop.cancelled:
                break  # the profile is closing: the rest are settled at the next read
            try:
                status = JobStatus.read(admin.job(config, download.job_id))
            except InferRefusedError as exc:
                if exc.code != "not_found":
                    raise
                # The server no longer knows it (it restarted): nothing to write.
                self._forget(provider, download)
                continue
            payload = download.payload(status)
            if status.state not in _ENDED:
                running = running or payload
                continue
            if download.phase == "prepare" and status.state == "done":
                if stop is not None and stop.cancelled:
                    break  # its download starts at the next read, not on the way out
                fetch = self._fetch_after(provider, config, admin, download)
                if fetch is not None:
                    running = running or fetch
                continue
            if self._forget(provider, download) and status.state == "done":
                remembered.update(self._remember(provider, download))
            ended = payload
        found = running or ended or JobStatus.read(None).payload()
        if remembered:
            from omnia.core.intelligence.providers.endpoints import EndpointModelLister

            # The server has other models installed now: every picker asks it again.
            EndpointModelLister.forget()
            found["remembered"] = remembered
        found["left"] = len(self._pending(provider))
        return found

    def _fetch_after(
        self,
        provider: str,
        config: dict[str, str],
        admin: InferAdmin,
        prepared: _Download,
    ) -> Optional[dict[str, Any]]:
        """The fetch a prepare that is done hands over to: started, and kept on the card in
        the prepare's place; its payload (the whole Download's). None when another thread
        already did it.

        Raises:
            InferRefusedError: The server refused the download (its words reach the card); the
                prepare is forgotten, nothing is written.
        """
        with type(self)._pending_lock:
            pending = self._pending(provider)
            if prepared not in pending:
                return None
            try:
                job = admin.install(config, prepared.model, prepared.mode)
            except Exception:
                self._keep(provider, [d for d in pending if d != prepared])
                raise
            fetch = dataclasses.replace(prepared, job_id=job.id, phase="fetch")
            self._keep(provider, [fetch if d == prepared else d for d in pending])
        return fetch.payload(JobStatus.read(job))

    def _pending(self, provider: str) -> list[_Download]:
        """The card's downloads not settled yet."""
        sub = self._ctx.repo.llm_settings().subsection(provider)
        raw = str(getattr(sub, "pending_pick", "") or "")
        found = (_Download.read(entry) for entry in raw.split(";") if entry)
        return [download for download in found if download is not None]

    def _forget(self, provider: str, download: _Download) -> bool:
        """Drop ``download`` from the card's pending ones; False when another thread did."""
        with type(self)._pending_lock:
            pending = self._pending(provider)
            if download not in pending:
                return False
            self._keep(provider, [d for d in pending if d != download])
            return True

    def _keep(self, provider: str, downloads: list[_Download]) -> None:
        """Write the card's pending downloads, on the main thread: a config write reloads what
        every provider reads."""
        value = ";".join(download.entry() for download in downloads)
        repo = self._ctx.repo
        anki_compat.call_on_main_and_wait(
            lambda: repo.set_provider_fields(
                "llm", provider, [("pending_pick", "text", value)]
            )
        )

    def _remember(self, provider: str, download: _Download) -> dict[str, str]:
        """Point the card's row at the model just installed, in its mode; the fields set (none
        for a sounds model)."""
        if not _KIND_FIELDS[download.kind]:
            return {}
        wanted = {
            _KIND_FIELDS[download.kind]: download.model,
            _MODE_FIELDS[download.kind]: download.mode,
        }
        repo = self._ctx.repo
        anki_compat.call_on_main_and_wait(
            lambda: repo.set_provider_fields(
                "llm", provider, [(key, "text", value) for key, value in wanted.items()]
            )
        )
        return wanted

    # --- helpers ---------------------------------------------------------------------------
    def _run(
        self, provider: str, action: Callable[[StopSignal], dict[str, Any]]
    ) -> None:
        """Run ``action`` off the Qt thread with a stop the profile close sets; push its
        payload to the card."""

        def guarded() -> Optional[dict[str, Any]]:
            with SHUTDOWN.scope() as stop:
                if stop.cancelled:
                    return None  # queued behind the close: nothing is asked or started
                return action(stop)

        def done(payload: Optional[dict[str, Any]]) -> None:
            if payload is not None:
                self._push("__snEndpointSetup", provider, payload)

        anki_compat.run_in_background(
            guarded,
            on_success=done,
            on_failure=lambda exc: self._push(
                "__snEndpointSetup", provider, self._card.failure_of(exc)
            ),
            uses_collection=False,
        )

    def _is_managed(self, provider: str) -> bool:
        """Whether the card is this computer's omnia-infer (an endpoint at its address)."""
        from omnia.core.system.native_runtimes.omnia_infer import ServedEndpoints

        return bool(provider) and ServedEndpoints(self._ctx.repo).is_served(provider)

    def _woken(self, *, start: bool) -> bool:
        """Whether this computer's omnia-infer answers; started first when ``start``.

        Raises:
            ProviderError: ``start`` and it may not be started (stopped, not installed).
        """
        runtime = self._runtime()
        if runtime.endpoint() is not None:
            return True
        if not start:
            return False
        runtime.wake()
        return True

    def _runtime(self) -> OmniaInferRuntime:
        if self._runtime_factory is not None:
            return self._runtime_factory()
        from omnia.core.system.native_runtimes.omnia_infer import default_runtime

        return default_runtime(self._ctx.repo)

    def _admin(self, auto: bool) -> InferAdmin:
        """The admin calls, never waking a runtime (:meth:`_woken` does, when it may)."""
        if self._admin_factory is not None:
            return self._admin_factory(auto)
        from omnia.core.intelligence.providers.infer import InferAdmin

        return InferAdmin.for_endpoint(self._ctx.repo, timeout=8 if auto else 30)

    def _push(self, hook: str, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.{hook}({json.dumps(provider)}, {json.dumps(payload)});"
        )

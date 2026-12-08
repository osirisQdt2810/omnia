"""The AI settings window's endpoint model rows controller: one path, local or remote.

An omnia-infer 0.6 endpoint says what it offers to pick (its prepared models, ``/admin/models``,
with its modes and what it serves) and lets an admin key pick (``PUT /admin/selection``, which
downloads missing weights, then loads). Each model row of the endpoint's card in 🔑 Keys (Text,
Image, Speech, Sound, Sentence embedding) is a model list beside a CPU | GPU control, drawn from it
(ADR-067), and this controller is its door to the server — for this computer's omnia-infer and a
remote one alike:

* ``endpoint_capabilities`` reads it and pushes it to ``window.__snEndpointCapabilities``: the
  prepared models per kind and mode, each Ready or "downloads N MB", what is served in which
  mode, and whether this key may pick (``control``); ``{unsupported}`` for a server that is not
  an omnia-infer (the card keeps its plain model lists); an omnia-infer older than 0.7 is said;
* ``endpoint_models`` lists an endpoint's models of a kind for the page's model pickers
  (:class:`~omnia.core.intelligence.providers.hub.views.ModelListRequest`, pushed to ``omniaModelSourceLoaded``);
* ``endpoint_pick`` is the card's Save of its picks: ONE ``PUT /admin/selection`` with every row
  that changed (a pick that was not saved sends nothing); ``endpoint_job`` follows the job it
  starts (the card asks about once a second) and ``endpoint_job_cancel`` cancels it; each pushes
  the job to ``window.__snEndpointSetup``. When the job a pick on the card started is done, what the server now serves for the kinds it asked for, and their modes, are written
  onto the card (``text_model`` / ``text_mode``, …), so every feature using the endpoint uses
  them; the payload's ``remembered`` says which (the card's rows follow it). The pick is kept on
  the card (``pending_pick``), so one still running when Anki closes is written onto the card when
  the card next reads it. A finished job no pick of the card asked for changes nothing.

The key: a remote card's optional admin key (``admin_token``) when it has one, else its API key;
the managed endpoint's own key is already an admin one. Every refusal shows Omnia's words for its
code (``409 model_not_prepared`` says where the model is prepared), never a bare status.

The managed server may not be running: a learner's pick starts it first (the runtime's waker,
which refuses with "press Restart" when they stopped it); merely drawing the card never does.

Every call runs off the Qt thread (``uses_collection=False``); results come back by push. Only
loaded inside Anki.
"""

from __future__ import annotations

import json
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, ClassVar, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.gui.intelligence.settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer import InferAdmin
    from omnia.core.system.native_runtimes.omnia_infer import (
        OmniaInferRuntime,
        ServedSelection,
    )

logger = get_logger("ai_settings")

_MODES = ("cpu", "gpu")
#: The kinds a card's rows select a model for, and the card field each is written to.
_KIND_FIELDS = {
    "text": "text_model",
    "image": "image_model",
    "stt": "stt_model",
    "tts": "tts_model",
    "embeddings": "embedding_model",
}


class EndpointSetupController:
    """An endpoint card's model rows: read the server, pick on Save, follow the job.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        runtime: Returns the process-wide omnia-infer runtime; injected by tests.
        admin: Builds the :class:`InferAdmin` a call goes through, given whether the card just
            drew (``auto``: gives up fast); injected by tests (a mocked ``Transport``).
    """

    #: Guards the read-check-clear of a card's ``pending_pick`` (the job a pick on the card
    #: started, and the kinds it asked for): only that job writes onto the card, only those
    #: kinds, once; any end of it (done, failed, cancelled, gone) forgets it. Kept on the card,
    #: so a pick still running when Anki closes is finished by the next session's first read.
    _asked_lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(
        self,
        ctx: AiSettingsContext,
        runtime: Optional[Callable[[], OmniaInferRuntime]] = None,
        admin: Optional[Callable[[bool], InferAdmin]] = None,
    ) -> None:
        self._ctx = ctx
        self._runtime_factory = runtime
        self._admin_factory = admin

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "endpoint_capabilities": self.on_endpoint_capabilities,
            "endpoint_pick": self.on_endpoint_pick,
            "endpoint_job": self.on_endpoint_job,
            "endpoint_job_cancel": self.on_endpoint_job_cancel,
            "endpoint_models": self.on_endpoint_models,
        }

    def on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models of a kind for the page's model pickers (pushed back)."""
        from omnia.core.intelligence.providers.hub.views import ModelListRequest

        return ModelListRequest(self._ctx.repo.llm_settings, self._ctx.eval_js)(data)

    # --- reading ---------------------------------------------------------------------------
    def on_endpoint_capabilities(self, data: dict[str, Any]) -> None:
        """Ask the card's server what it offers to pick (off-thread; pushed back).

        ``auto`` (the card just drew) gives up fast and never starts the managed server; its
        Try again (offered beside a failure) starts it when the learner left it running.
        """
        from omnia.core.intelligence.providers.infer import NotInferServerError

        provider = str(data.get("provider", ""))
        config = self._config(provider, data)
        if not config["base_url"] or not config["api_key"]:
            self._push("__snEndpointCapabilities", provider, {"unsupported": True})
            return
        auto = bool(data.get("auto"))
        managed = self._is_managed(provider)

        def ask() -> dict[str, Any]:
            if managed and not self._woken(start=not auto):
                return {"managed": True, "not_running": True}
            try:
                caps = self._admin(auto).catalog(config)
            except NotInferServerError:
                return {"unsupported": True}
            return {**caps.payload(), "managed": managed}

        anki_compat.run_in_background(
            ask,
            on_success=lambda payload: self._push(
                "__snEndpointCapabilities", provider, payload
            ),
            on_failure=lambda exc: self._push(
                "__snEndpointCapabilities", provider, self._error(exc)
            ),
            uses_collection=False,
        )

    # --- picking ---------------------------------------------------------------------------
    def on_endpoint_pick(self, data: dict[str, Any]) -> None:
        """Send the card's saved picks in ONE ``PUT /admin/selection``; pushes the job.

        ``selection``: ``{kind: {model, mode}}`` for each row the learner changed and saved
        (``""`` as a speech or voice row's model stops serving the model the row showed,
        ``shown``). Each pick is
        merged into what the server serves now (:class:`SelectionPlan`): a speech or voice
        pick keeps every other model the server serves for that kind. Nothing else is sent.
        """
        provider = str(data.get("provider", ""))
        config = self._config(provider, data)
        if not config["base_url"]:
            self._push("__snEndpointSetup", provider, {"unsupported": True})
            return
        picks = self._picks(data.get("selection"))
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

        def request() -> dict[str, Any]:
            from omnia.core.intelligence.providers.endpoints import EndpointModelLister
            from omnia.core.intelligence.providers.infer import SelectionPlan
            from omnia.core.system.native_runtimes.omnia_infer import (
                JobStatus,
                ServedSelection,
            )

            if managed:
                self._woken(start=True)
            admin = self._admin(False)
            served = ServedSelection.read(admin.selection(config))
            plan = SelectionPlan(served)
            for kind, model, mode, shown in picks:
                if model:
                    plan.choose(kind, model, mode)
                else:
                    plan.drop(kind, shown)
            job = admin.pick(config, plan.update())
            # What the server serves is changing: a model list kept from before must not go
            # on badging the old selection as served.
            EndpointModelLister.forget()
            with type(self)._asked_lock:
                self._keep_ask(provider, job.id, plan.kinds)
            return self._settled(provider, config, JobStatus.read(job))

        self._run(provider, request)

    @staticmethod
    def _picks(raw: Any) -> list[tuple[str, str, str, str]]:
        """A page's ``selection`` as ``(kind, model, mode, shown)`` picks; ``[]`` when it is
        not one (empty, an unknown kind or mode, a model that is not a string, or "none" for a
        kind served as one model). ``shown``: the model a cleared row showed."""
        from omnia.core.intelligence.providers.infer.admin import LIST_KINDS

        if not isinstance(raw, dict) or not raw:
            return []
        picks: list[tuple[str, str, str, str]] = []
        for kind, value in raw.items():
            if kind not in _KIND_FIELDS or not isinstance(value, dict):
                return []
            model, mode = value.get("model"), value.get("mode")
            shown = value.get("shown", "")
            if not isinstance(model, str) or mode not in _MODES:
                return []
            if not model and (kind not in LIST_KINDS or not shown):
                return (
                    []
                )  # one model per kind has no "none"; a cleared row names its model
            picks.append((kind, model, str(mode), str(shown)))
        return picks

    def on_endpoint_job(self, data: dict[str, Any]) -> None:
        """Read the pick's job (``job_id``, else this session's, else the running one); a
        finished pick's models go onto the card."""
        provider = str(data.get("provider", ""))
        config = self._config(provider, data)
        job_id = str(data.get("job_id") or "")

        def read() -> dict[str, Any]:
            from omnia.core.intelligence.providers.infer import InferRefusedError
            from omnia.core.system.native_runtimes.omnia_infer import JobStatus

            admin = self._admin(True)
            wanted = job_id or self._asked_id(provider)
            if wanted:
                try:
                    job = admin.job(config, wanted)
                except InferRefusedError as exc:
                    if exc.code != "not_found":
                        raise
                    # The server no longer knows it (it restarted): nothing to settle.
                    with type(self)._asked_lock:
                        if self._asked_id(provider) == wanted:
                            self._keep_ask(provider, "", frozenset())
                    return JobStatus.read(None).payload()
                return self._settled(provider, config, JobStatus.read(job))
            picks = [job for job in admin.jobs(config) if job.kind == "selection"]
            # A running pick first, else a queued one: never the list's order.
            found = next((j for j in picks if j.state == "running"), None) or next(
                (j for j in picks if j.state == "queued"), None
            )
            return JobStatus.read(found).payload()

        self._run(provider, read)

    def on_endpoint_job_cancel(self, data: dict[str, Any]) -> None:
        """Cancel the pick's job; the server keeps what it served."""
        provider = str(data.get("provider", ""))
        config = self._config(provider, data)
        job_id = str(data.get("job_id") or "") or self._asked_id(provider)

        def cancel() -> dict[str, Any]:
            from omnia.core.system.native_runtimes.omnia_infer import JobStatus

            return self._settled(
                provider,
                config,
                JobStatus.read(self._admin(False).cancel_job(config, job_id)),
            )

        self._run(provider, cancel)

    # --- helpers ---------------------------------------------------------------------------
    def _run(self, provider: str, action: Callable[[], dict[str, Any]]) -> None:
        anki_compat.run_in_background(
            action,
            on_success=lambda payload: self._push(
                "__snEndpointSetup", provider, payload
            ),
            on_failure=lambda exc: self._push(
                "__snEndpointSetup", provider, self._error(exc)
            ),
            uses_collection=False,
        )

    def _asked(self, provider: str) -> Optional[tuple[str, frozenset[str]]]:
        """The card's unsettled pick: its job id and the kinds it asked for, or None."""
        sub = self._ctx.repo.llm_settings().subsection(provider)
        raw = str(getattr(sub, "pending_pick", "") or "")
        job_id, _, kinds = raw.partition("|")
        if not job_id:
            return None
        return job_id, frozenset(k for k in kinds.split(",") if k)

    def _asked_id(self, provider: str) -> str:
        asked = self._asked(provider)
        return asked[0] if asked else ""

    def _keep_ask(self, provider: str, job_id: str, kinds: frozenset[str]) -> None:
        """Write (or, with no ``job_id``, clear) the card's unsettled pick, on the main thread:
        a config write reloads what every provider reads."""
        value = f"{job_id}|{','.join(sorted(kinds))}" if job_id else ""
        repo = self._ctx.repo
        anki_compat.call_on_main_and_wait(
            lambda: repo.set_provider_fields(
                "llm", provider, [("pending_pick", "text", value)]
            )
        )

    def _settled(
        self, provider: str, config: dict[str, str], status: Any
    ) -> dict[str, Any]:
        """The job as the card draws it; this session's finished pick written onto the card."""
        from omnia.core.intelligence.providers.endpoints import EndpointModelLister

        payload: dict[str, Any] = status.payload()
        if status.running or status.state not in ("done", "failed", "cancelled"):
            return payload
        # Polls, a Cancel and the pick run on threads of their own: the check and the take
        # are one step, so exactly one of them settles the pick it read.
        with type(self)._asked_lock:
            asked = self._asked(provider)
            if asked is None or asked[0] != status.job_id:
                return payload
            self._keep_ask(provider, "", frozenset())
        if status.state != "done":
            return payload
        # The server serves other models now: every picker asks it again.
        EndpointModelLister.forget()
        from omnia.core.system.native_runtimes.omnia_infer import ServedSelection

        served = ServedSelection.read(self._admin(True).selection(config))
        payload["remembered"] = self._remember(provider, served, asked[1])
        return payload

    def _remember(
        self, provider: str, selection: ServedSelection, kinds: frozenset[str]
    ) -> dict[str, str]:
        """Point the card's models (and their modes) at what the server serves now — only
        ``kinds``, those the pick asked for; the fields set."""
        wanted: dict[str, str] = {}
        for kind in sorted(kinds & set(_KIND_FIELDS)):
            served = selection.first(kind)
            field = _KIND_FIELDS[kind]
            wanted[field] = served.model if served else ""
            wanted[field.replace("_model", "_mode")] = served.mode if served else ""
        repo = self._ctx.repo
        current = repo.llm_settings().subsection(provider)
        if current is None:
            return {}
        changed = [
            (key, "text", value)
            for key, value in wanted.items()
            if str(getattr(current, key, "") or "") != value
        ]
        if changed:
            # On the main thread: a config write reloads what every provider reads.
            anki_compat.call_on_main_and_wait(
                lambda: repo.set_provider_fields("llm", provider, changed)
            )
        return wanted

    def _config(self, provider: str, data: dict[str, Any]) -> dict[str, str]:
        """The endpoint as ``InferAdmin`` takes it: what the card holds now (saved or not),
        else what is saved; the admin key over the API key."""
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(data.get("base_url") or getattr(sub, "base_url", "") or "")
        admin = str(data.get("admin_token") or getattr(sub, "admin_token", "") or "")
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "")
        return {"base_url": base_url, "api_key": admin or api_key}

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

    def _error(self, exc: Exception) -> dict[str, Any]:
        """A failure as the card shows it: a refusal in Omnia's words, else the reason."""
        from omnia.core.intelligence.providers.infer import (
            InferRefusedError,
            ServerTooOldError,
        )

        if isinstance(exc, InferRefusedError):
            logger.info("ai_settings: the server refused [%s]: %s", exc.code, exc)
            return {"error": message_of(exc), "error_code": exc.code}
        if isinstance(exc, ServerTooOldError):
            return {"error": message_of(exc), "too_old": True}
        if not isinstance(exc, ProviderError):
            logger.exception("ai_settings: the endpoint call failed", exc_info=exc)
        return {
            "error": self._ctx.friendly(
                exc, t("Could not reach the server", "Không kết nối được server")
            )
        }

    def _push(self, hook: str, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.{hook}({json.dumps(provider)}, {json.dumps(payload)});"
        )

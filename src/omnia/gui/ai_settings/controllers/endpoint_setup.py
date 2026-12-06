"""The AI settings window's endpoint model rows controller: one path, local or remote.

An omnia-infer server says what it can run (``GET /capabilities``) and lets an admin key change
it (``PUT /setup``, ``GET /setup``, ``DELETE /setup/job``). Each model row of the endpoint's card
in 🔑 Keys (Text, Image, Speech) is a model list beside a CPU | GPU control, drawn from the
report (ADR-067), and this controller is its door to the server — for this computer's managed
omnia-infer and for a remote one alike:

* ``endpoint_capabilities`` reads the report and pushes it to ``window.__snEndpointCapabilities``:
  the models per kind and mode, what is served in which mode, whether this key may change them
  (``control``), and ``{unsupported}`` for a server without ``/capabilities`` (the card keeps its
  plain model lists);
* ``endpoint_models`` lists an endpoint's models of a kind for the page's model pickers
  (:class:`~omnia.core.providers.views.ModelListRequest`, pushed to ``omniaModelSourceLoaded``);
* ``endpoint_setup`` asks for models — each kind with its own mode (``selection``, 0.5+), or
  the older server-wide ``mode`` — ``endpoint_setup_status`` follows the job (the card asks about
  once a second) and ``endpoint_setup_cancel`` cancels its download; each pushes the job to
  ``window.__snEndpointSetup``. When a job a pick in this Anki session started ends, the models
  of the kinds it asked for, and their modes, are written onto the card (``text_model`` /
  ``text_mode``, …), so every feature using the endpoint uses them; the payload's
  ``remembered`` says which (the card's rows follow it). A finished job read merely by opening
  the card changes nothing.

The key: a remote card's optional admin key (``admin_token``) when it has one, else its API key;
the managed endpoint's own key is already an admin one. Every refusal shows its code's words
(:func:`~omnia.core.runtime.omnia_infer.report.setup_error_text`), never a bare status.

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

from omnia.core import anki_compat
from omnia.core.i18n import t, tr
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError
from omnia.gui.ai_settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.providers.endpoints.server_control import ServerControl
    from omnia.core.runtime.omnia_infer import OmniaInferRuntime, ServedSelection

logger = get_logger("ai_settings")

_MODES = ("cpu", "gpu")
#: The kinds a card's rows select a model for, and the card field each is written to.
_KIND_FIELDS = {"text": "text_model", "image": "image_model", "stt": "stt_model"}

#: The states a job ends in: only those settle the learner's pick.
_ENDED = ("done", "failed", "cancelled")


class EndpointSetupController:
    """An endpoint card's model rows: read the server, change it, follow the job.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        runtime: Returns the process-wide omnia-infer runtime; injected by tests.
        control: Builds a :class:`ServerControl` for ``(base_url, key, auto)``; injected by
            tests.
    """

    #: Per provider, the job a pick in this Anki session started: its id (``""`` when the
    #: server sends none) and the kinds the pick asked for (``text``, ``image``, ``stt``). Only
    #: that job
    #: writes onto the card, only those kinds, once; any end of it (done, failed, cancelled)
    #: forgets it. A reopened window still finishes it.
    _asked: ClassVar[dict[str, tuple[str, frozenset[str]]]] = {}
    _asked_lock: ClassVar[threading.Lock] = threading.Lock()

    def __init__(
        self,
        ctx: AiSettingsContext,
        runtime: Optional[Callable[[], OmniaInferRuntime]] = None,
        control: Optional[Callable[[str, str, bool], ServerControl]] = None,
    ) -> None:
        self._ctx = ctx
        self._runtime_factory = runtime
        self._control_factory = control

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "endpoint_capabilities": self.on_endpoint_capabilities,
            "endpoint_setup": self.on_endpoint_setup,
            "endpoint_setup_status": self.on_endpoint_setup_status,
            "endpoint_setup_cancel": self.on_endpoint_setup_cancel,
            "endpoint_models": self.on_endpoint_models,
        }

    def on_endpoint_models(self, data: dict[str, Any]) -> dict[str, Any]:
        """List an endpoint's models of a kind for the page's model pickers (pushed back)."""
        from omnia.core.providers.views import ModelListRequest

        return ModelListRequest(self._ctx.repo.llm_settings, self._ctx.eval_js)(data)

    # --- reading ---------------------------------------------------------------------------
    def on_endpoint_capabilities(self, data: dict[str, Any]) -> None:
        """Ask the card's server what it can run (off-thread; pushed back).

        ``auto`` (the card just drew) gives up fast and never starts the managed server; its
        Try again (offered beside a failure) starts it when the learner left it running.
        """
        provider = str(data.get("provider", ""))
        base_url, key = self._address(provider, data)
        if not base_url or not key:
            self._push("__snEndpointCapabilities", provider, {"unsupported": True})
            return
        auto = bool(data.get("auto"))
        managed = self._is_managed(provider)

        def ask() -> dict[str, Any]:
            from omnia.core.runtime.omnia_infer import ServerCapabilities

            if managed and not self._woken(start=not auto):
                return {"managed": True, "not_running": True}
            report = self._control(base_url, key, auto).capabilities()
            if report is None:
                return {"unsupported": True}
            return {
                **ServerCapabilities.parse(report).payload(),
                "managed": managed,
            }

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

    # --- changing --------------------------------------------------------------------------
    def on_endpoint_setup(self, data: dict[str, Any]) -> None:
        """Ask the server for models (and their modes); pushes the job it started.

        ``selection`` (0.5+): ``{kind: {model, mode}}``, speech a list of them — each kind in
        its own mode. Otherwise the older form: ``mode`` for the whole server, ``text`` and
        ``stt`` as ids.
        """
        provider = str(data.get("provider", ""))
        base_url, key = self._address(provider, data)
        if not base_url:
            self._push("__snEndpointSetup", provider, {"unsupported": True})
            return
        selection = self._selection(data.get("selection"))
        mode = data.get("mode")
        if (mode is not None and mode not in _MODES) or selection == {}:
            self._push("__snEndpointSetup", provider, self._refusal("bad_request"))
            return
        text = data.get("text")
        stt = data.get("stt")
        managed = self._is_managed(provider)
        kinds = (
            frozenset(selection)
            if selection is not None
            else frozenset(
                kind
                for kind, value in (("text", text), ("stt", stt))
                if value is not None
            )
        )

        def request() -> dict[str, Any]:
            from omnia.core.providers.endpoints import EndpointModelLister

            if managed:
                self._woken(start=True)
            control = self._control(base_url, key, False)
            if selection is not None:
                answer = control.select_models(selection)
            else:
                answer = control.request_setup(
                    mode=mode if isinstance(mode, str) else None,
                    text=str(text) if isinstance(text, str) else None,
                    stt=[str(s) for s in stt if s] if isinstance(stt, list) else None,
                )
            if isinstance(answer, dict):
                # A job started: what the server serves is changing, so a model list kept
                # from before must not go on badging the old selection as served.
                EndpointModelLister.forget()
                job = answer.get("job")
                job_id = job.get("id") if isinstance(job, dict) else ""
                with type(self)._asked_lock:
                    type(self)._asked[provider] = (str(job_id or ""), kinds)
            return self._job(provider, answer)

        self._run(provider, request)

    @staticmethod
    def _selection(raw: Any) -> Optional[dict[str, Any]]:
        """A page's per-kind ``selection`` as the server takes it: None when it sent none,
        ``{}`` when what it sent is not one (an unknown kind or mode, a blank model)."""
        if raw is None:
            return None
        if not isinstance(raw, dict) or not raw:
            return {}

        def entry(value: Any) -> Optional[dict[str, str]]:
            if not isinstance(value, dict):
                return None
            model, mode = value.get("model"), value.get("mode")
            if not isinstance(model, str) or mode not in _MODES:
                return None
            return {"model": model, "mode": str(mode)}

        clean: dict[str, Any] = {}
        for kind, value in raw.items():
            if kind not in _KIND_FIELDS:
                return {}
            if kind == "stt":
                entries = (
                    [entry(item) for item in value or []]
                    if isinstance(value, list)
                    else [None]
                )
                if any(item is None for item in entries):
                    return {}
                clean[kind] = [item for item in entries if item and item["model"]]
            else:
                single = entry(value)
                if single is None:
                    return {}
                # A blank model serves none of the kind: the server clears it.
                clean[kind] = single if single["model"] else ""
        return clean

    def on_endpoint_setup_status(self, data: dict[str, Any]) -> None:
        """Read the running (or last) job; a finished one's models go onto the card."""
        provider = str(data.get("provider", ""))
        base_url, key = self._address(provider, data)
        self._run(
            provider,
            lambda: self._job(
                provider, self._control(base_url, key, True).setup_status()
            ),
        )

    def on_endpoint_setup_cancel(self, data: dict[str, Any]) -> None:
        """Cancel the job's download; the server keeps what it served."""
        provider = str(data.get("provider", ""))
        base_url, key = self._address(provider, data)
        self._run(
            provider,
            lambda: self._job(
                provider, self._control(base_url, key, False).cancel_setup()
            ),
        )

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

    def _job(self, provider: str, answer: Optional[dict[str, Any]]) -> dict[str, Any]:
        """The job as the card draws it; a finished job's models written onto the card."""
        from omnia.core.runtime.omnia_infer import SetupJobStatus

        if answer is None:
            return {"unsupported": True}
        from omnia.core.providers.endpoints import EndpointModelLister

        status = SetupJobStatus.parse(answer)
        payload = status.payload()
        if status.running:
            return payload
        if status.state == "done":
            # The server serves other models now: every picker asks it again.
            EndpointModelLister.forget()
        if status.state not in _ENDED:
            # ``idle`` (no job: a restarted server) cannot tell whether the pick ended.
            return payload
        # Polls, a Cancel and the pick run on threads of their own: the check and the take
        # are one step, so exactly one of them settles the pick it read.
        with type(self)._asked_lock:
            asked = type(self)._asked.get(provider)
            if asked is None:
                return payload
            job_id, kinds = asked
            if job_id and status.job_id and job_id != status.job_id:
                # Another job's end (an earlier one, read by a poll still on its way): the
                # learner's pick is still pending.
                return payload
            del type(self)._asked[provider]
        if status.state != "done":
            return payload
        # Only kinds the server actually named: a malformed "done" must not clear the card's
        # models. The values are the parsed ones (a model id is a string).
        from omnia.core.runtime.omnia_infer import ServedSelection

        sent = answer.get("selection")
        if isinstance(sent, dict) and sent:
            named = frozenset(k for k in kinds if ServedSelection.names(sent, k))
            payload["remembered"] = self._remember(provider, status.selection, named)
        return payload

    def _remember(
        self, provider: str, selection: ServedSelection, kinds: frozenset[str]
    ) -> dict[str, str]:
        """Point the card's models (and their modes) at what the server serves now — only
        ``kinds``: those the pick asked for and the server's answer names (the server's whole
        selection is sent: a speech model it serves from its own config never clears the
        card's); the fields set.
        """
        wanted: dict[str, str] = {}
        for kind in sorted(kinds & set(_KIND_FIELDS)):
            served = selection.first(kind)
            field = _KIND_FIELDS[kind]
            wanted[field] = served.model if served else ""
            mode = (served.mode or selection.mode) if served else ""
            wanted[field.replace("_model", "_mode")] = mode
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

    def _address(self, provider: str, data: dict[str, Any]) -> tuple[str, str]:
        """The server's Base URL and the key to change it with: what the card holds now
        (saved or not), else what is saved; the admin key over the API key."""
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(data.get("base_url") or getattr(sub, "base_url", "") or "")
        admin = str(data.get("admin_token") or getattr(sub, "admin_token", "") or "")
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "")
        return base_url, admin or api_key

    def _is_managed(self, provider: str) -> bool:
        """Whether the card is this computer's omnia-infer (an endpoint at its address)."""
        from omnia.core.runtime.omnia_infer import ServedEndpoints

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
        from omnia.core.runtime.omnia_infer import default_runtime

        return default_runtime(self._ctx.repo)

    def _control(self, base_url: str, key: str, auto: bool) -> ServerControl:
        if self._control_factory is not None:
            return self._control_factory(base_url, key, auto)
        from omnia.core.network.http import RetryPolicy, UrllibHttpClient
        from omnia.core.providers.endpoints.server_control import ServerControl

        http = UrllibHttpClient(
            timeout=8 if auto else 30, retry=RetryPolicy(max_attempts=1)
        )
        return ServerControl(base_url, key, http)

    def _error(self, exc: Exception) -> dict[str, Any]:
        """A failure as the card shows it: a refusal's code in words, else the reason."""
        from omnia.core.providers.endpoints.server_control import ServerRefusedError
        from omnia.core.runtime.omnia_infer import setup_error_text

        if isinstance(exc, ServerRefusedError):
            logger.info("ai_settings: the server refused [%s]: %s", exc.code, exc)
            return {
                "error": tr(setup_error_text(exc.code, str(exc))),
                "error_code": exc.code,
            }
        if not isinstance(exc, ProviderError):
            logger.exception("ai_settings: the endpoint call failed", exc_info=exc)
        return {
            "error": self._ctx.friendly(
                exc, t("Could not reach the server", "Không kết nối được server")
            )
        }

    @staticmethod
    def _refusal(code: str) -> dict[str, Any]:
        from omnia.core.runtime.omnia_infer import setup_error_text

        return {"error": tr(setup_error_text(code, "")), "error_code": code}

    def _push(self, hook: str, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.{hook}({json.dumps(provider)}, {json.dumps(payload)});"
        )

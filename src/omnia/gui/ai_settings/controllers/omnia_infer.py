"""The AI settings window's omnia-infer controller: its runtime row, and Mode on the GPU row.

The row lives on Native runtimes (ADR-049): Install with progress and Cancel, Restart and Stop,
the address and the key with Copy, New key, Show log, Uninstall — each button exactly what the
runtime's state machine allows. The GPU row of an endpoint card in 🔑 Keys gains Mode (CPU | GPU)
and the recommended models for that mode, from the server's capability report.

Everything that decides lives in :class:`~omnia.core.runtime.omnia_infer.OmniaInferRuntime`; this
controller is the page's door to it:

* ``omnia_infer_status`` only READS (the lifecycle rule: opening the row never starts, stops or
  restarts anything). The page asks again every second while an operation is in flight.
* An action runs on a daemon thread of its own (an install downloads a gigabyte; a ``QueryOp``
  would put Anki's modal progress over the very Cancel button the learner needs). Its outcome
  reaches the page through the next status read, not a push.
* Copy is Python's: the clipboard API is unreliable inside Anki's webview (the sync page's
  reason), and the key never has to travel back from the page.
* ``endpoint_capabilities`` asks the card's server (off the collection thread) and pushes the
  answer to ``window.__snEndpointCapabilities``: Mode and models for an omnia-infer 0.3+, read-only
  unless the endpoint is this machine's managed one, and ``{unsupported}`` (today's row) for a
  server that has no ``/capabilities``.

Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core import anki_compat
from omnia.core.i18n import message_of, t
from omnia.core.logging import get_logger
from omnia.core.providers.errors import ProviderError
from omnia.gui.ai_settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.runtime.omnia_infer import OmniaInferRuntime

logger = get_logger("ai_settings")

#: The learner's actions the row may send, by the runtime method each one runs.
_ACTIONS = ("install", "restart", "stop", "new_key", "uninstall")


class OmniaInferController:
    """omnia-infer row ops, plus the GPU row's Mode and models.

    Args:
        ctx: The shared AI settings context (the page push, the repository).
        runtime: Returns the process-wide runtime; injected by tests.
    """

    def __init__(
        self,
        ctx: AiSettingsContext,
        runtime: Optional[Callable[[], OmniaInferRuntime]] = None,
    ) -> None:
        self._ctx = ctx
        self._runtime_factory = runtime

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "omnia_infer_status": self.on_status,
            "omnia_infer_action": self.on_action,
            "omnia_infer_switch": self.on_switch,
            "omnia_infer_copy": self.on_copy,
            "omnia_infer_log": self.on_log,
            "endpoint_capabilities": self.on_endpoint_capabilities,
        }

    def _runtime(self) -> OmniaInferRuntime:
        if self._runtime_factory is not None:
            return self._runtime_factory()
        from omnia.core.runtime.omnia_infer import default_runtime

        return default_runtime(self._ctx.repo)

    # --- the row ------------------------------------------------------------------------
    def on_status(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The row's state, read-only (cheap: settings, the state, one loopback connect)."""
        return self._runtime().status().payload()

    def on_action(self, data: dict[str, Any]) -> dict[str, Any]:
        """Run one of the row's buttons; returns at once with the status as it now is.

        Cancel is answered here (it only raises a flag the install polls). The others run on a
        thread of their own; one the row does not offer now — a stale page, a double click — is
        refused with the reason instead of being started.
        """
        runtime = self._runtime()
        action = str(data.get("action", ""))
        if action == "cancel":
            return self._guarded(runtime.cancel, runtime)
        if action not in _ACTIONS:
            return {"error": t("Unknown action.", "Không có thao tác này.")}
        if action not in runtime.status().allowed:
            return {
                "error": t(
                    "That is not possible right now — the row has changed.",
                    "Lúc này không làm được việc đó — trạng thái đã thay đổi.",
                ),
                **runtime.status().payload(),
            }
        self._in_background(getattr(runtime, action), action)
        return runtime.status().payload()

    def on_switch(self, data: dict[str, Any]) -> dict[str, Any]:
        """Change the mode (CPU | GPU) or the model, from the GPU row: a learner action that
        restarts the server. Returns at once; the row reads the outcome."""
        runtime = self._runtime()
        mode = str(data.get("mode", ""))
        if mode not in ("cpu", "gpu"):
            return {"error": t("Unknown mode.", "Không có chế độ này.")}
        if "switch" not in runtime.status().allowed:
            return {
                "error": t(
                    "omnia-infer cannot change mode right now.",
                    "Lúc này omnia-infer không đổi chế độ được.",
                )
            }
        model = str(data.get("model", ""))
        self._in_background(lambda: runtime.switch(mode, model), "switch")
        return runtime.status().payload()

    def on_copy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Put the address or the key on the clipboard — only while the server runs."""
        from aqt.qt import QApplication

        endpoint = self._runtime().endpoint()
        if endpoint is None:
            return {
                "error": t(
                    "omnia-infer is not running.", "omnia-infer không đang chạy."
                )
            }
        address, key = endpoint
        QApplication.clipboard().setText(key if data.get("what") == "key" else address)
        return {"ok": True}

    def on_log(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The last lines of the gateway's and the model's logs, the key masked."""
        try:
            return {"text": self._runtime().log_text()}
        except OSError as exc:
            return {"error": str(exc)}

    # --- the GPU row ----------------------------------------------------------------------
    def on_endpoint_capabilities(self, data: dict[str, Any]) -> None:
        """Ask the card's server what it can run (off-thread; pushed back).

        For this machine's managed endpoint, a server that is not up (stopped, or it failed to
        start in the mode just chosen) is answered by the installed command line instead, so
        the learner can still switch back. A remote omnia-infer is shown read-only; a server
        without ``/capabilities`` answers ``{unsupported}`` and the row stays as it was.
        """
        from omnia.core.runtime.omnia_infer import OmniaInferEndpointLink

        provider = str(data.get("provider", ""))
        sub = self._ctx.repo.llm_settings().subsection(provider)
        base_url = str(data.get("base_url") or getattr(sub, "base_url", "") or "")
        api_key = str(data.get("api_key") or getattr(sub, "api_key", "") or "")
        managed = (
            bool(provider) and provider == OmniaInferEndpointLink(self._ctx.repo).find()
        )
        if not managed and (not base_url or not api_key):
            self._push_capabilities(provider, {"unsupported": True})
            return
        runtime = self._runtime() if managed else None
        auto = bool(data.get("auto"))

        def ask() -> dict[str, Any]:
            from omnia.core.runtime.omnia_infer import ServerCapabilities, SetupState

            try:
                report = self._ask_server(base_url, api_key, auto) if base_url else None
            except ProviderError:
                if runtime is None:
                    raise
                report = None  # this machine's server is down: its command line answers
            if report is None:
                # No answer, and nothing installed here to ask instead: today's row.
                if (
                    runtime is None
                    or runtime.status().state is SetupState.NOT_INSTALLED
                ):
                    return {"unsupported": True}
                return self._managed_payload(runtime, runtime.capabilities())
            caps = ServerCapabilities.parse(report)
            if runtime is not None:
                return self._managed_payload(runtime, caps)
            return {**caps.payload(), "managed": False}

        anki_compat.run_in_background(
            ask,
            on_success=lambda payload: self._push_capabilities(provider, payload),
            on_failure=lambda exc: self._push_capabilities(
                provider,
                {
                    "error": self._ctx.friendly(
                        exc,
                        t(
                            "Could not read what the server can run",
                            "Không đọc được khả năng của server",
                        ),
                    )
                },
            ),
            label=t(
                "Omnia: asking the endpoint what it can run…",
                "Omnia: đang hỏi khả năng của endpoint…",
            ),
            # Network and a short local command: off the single collection thread.
            uses_collection=False,
        )

    @staticmethod
    def _ask_server(
        base_url: str, api_key: str, auto: bool
    ) -> Optional[dict[str, Any]]:
        """The server's report, or None for a server without one.

        Raises:
            ProviderError: The server could not be reached, or refused the key.
        """
        from omnia.core.network.http import RetryPolicy, UrllibHttpClient
        from omnia.core.providers.endpoints.server_control import ServerControl

        http = UrllibHttpClient(
            timeout=8 if auto else 30, retry=RetryPolicy(max_attempts=1)
        )
        return ServerControl(base_url, api_key, http).capabilities()

    @staticmethod
    def _managed_payload(runtime: OmniaInferRuntime, caps: Any) -> dict[str, Any]:
        """The report for this machine's own omnia-infer: switchable when the row allows it."""
        status = runtime.status()
        return {
            **caps.payload(),
            "managed": True,
            "can_switch": "switch" in status.allowed,
            "mode": status.mode,
            "model": status.model,
            "state": status.state.value,
        }

    def _push_capabilities(self, provider: str, payload: dict[str, Any]) -> None:
        self._ctx.eval_js(
            f"window.__snEndpointCapabilities({json.dumps(provider)}, "
            f"{json.dumps(payload)});"
        )

    # --- helpers --------------------------------------------------------------------------
    @staticmethod
    def _guarded(
        action: Callable[[], object], runtime: OmniaInferRuntime
    ) -> dict[str, Any]:
        from omnia.core.runtime.omnia_infer import InvalidTransition

        try:
            action()
        except InvalidTransition:
            return {
                "error": t(
                    "That is not possible right now — the row has changed.",
                    "Lúc này không làm được việc đó — trạng thái đã thay đổi.",
                ),
                **runtime.status().payload(),
            }
        return runtime.status().payload()

    @staticmethod
    def _in_background(action: Callable[[], object], name: str) -> None:
        """Run ``action`` on a thread of its own; anything it raises is logged, never shown
        on stderr (inside Anki, a write there opens its error dialog)."""
        from omnia.core.runtime.omnia_infer import in_background

        def run() -> None:
            try:
                action()
            except ProviderError as exc:
                logger.info("ai_settings: omnia-infer %s: %s", name, message_of(exc))
            # Boundary: a worker thread's last stop; the row shows the state it left.
            except Exception:
                logger.exception("ai_settings: omnia-infer %s failed", name)

        in_background(run, f"omnia-infer {name}")

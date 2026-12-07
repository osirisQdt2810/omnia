"""The AI settings window's omnia-infer controller: its runtime row on Native runtimes.

The row (ADR-049): Install with progress and Cancel, Restart and Stop, the address and the key
with Copy, New key, Show log, Uninstall — each button exactly what the runtime's state machine
allows. Install fetches no model and adds no endpoint (ADR-068): the learner adds one in 🔑 Keys
with the address and the key, and chooses its models on that card
(:class:`~omnia.gui.intelligence.settings.controllers.endpoint_setup.EndpointSetupController`), through the
running server, the same way as for a remote omnia-infer.

Everything that decides lives in :class:`~omnia.core.system.native_runtimes.omnia_infer.OmniaInferRuntime`; this
controller is the page's door to it:

* ``omnia_infer_status`` only READS (the lifecycle rule: opening the row never starts, stops or
  restarts anything). The page asks again every second while an operation is in flight.
* An action runs on a daemon thread of its own (a ``QueryOp`` would put Anki's modal progress
  over the very Cancel button the learner needs). Its outcome reaches the page through the next
  status read, not a push.
* Copy is Python's: the clipboard API is unreliable inside Anki's webview (the sync page's
  reason), and the key never has to travel back from the page.

The ops were ``omnia_llm_*`` before the rename: settings-page ops that ship with this page in the
same build, never stored or sent by a reviewer, so renaming them breaks nothing.

Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import message_of, t
from omnia.gui.intelligence.settings.context import AiSettingsContext

if TYPE_CHECKING:
    from omnia.core.system.native_runtimes.omnia_infer import OmniaInferRuntime

logger = get_logger("ai_settings")

#: The learner's actions the row may send, by the runtime method each one runs.
_ACTIONS = ("install", "update", "restart", "stop", "new_key", "uninstall")


class OmniaInferController:
    """omnia-infer row ops.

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
            "omnia_infer_copy": self.on_copy,
            "omnia_infer_log": self.on_log,
        }

    def _runtime(self) -> OmniaInferRuntime:
        if self._runtime_factory is not None:
            return self._runtime_factory()
        from omnia.core.system.native_runtimes.omnia_infer import default_runtime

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

    def on_copy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Put the address or the key on the clipboard — whenever the row shows them (once
        installed), so they can be pasted into an endpoint in Keys (ADR-068)."""
        from aqt.qt import QApplication

        status = self._runtime().status()
        what = status.key if data.get("what") == "key" else status.address
        if not status.address or not what:
            return {
                "ok": False,
                "error": t(
                    "omnia-infer is not installed.", "omnia-infer chưa được cài."
                ),
            }
        QApplication.clipboard().setText(what)
        return {"ok": True}

    def on_log(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The last lines of the gateway's and the models' logs, the key masked."""
        try:
            return {"text": self._runtime().log_text()}
        except OSError as exc:
            return {"error": str(exc)}

    # --- helpers --------------------------------------------------------------------------
    @staticmethod
    def _guarded(
        action: Callable[[], object], runtime: OmniaInferRuntime
    ) -> dict[str, Any]:
        from omnia.core.system.native_runtimes.omnia_infer import InvalidTransition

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
        from omnia.core.system.native_runtimes.omnia_infer import in_background

        def run() -> None:
            try:
                action()
            except ProviderError as exc:
                logger.info("ai_settings: omnia-infer %s: %s", name, message_of(exc))
            # Boundary: a worker thread's last stop; the row shows the state it left.
            except Exception:
                logger.exception("ai_settings: omnia-infer %s failed", name)

        in_background(run, f"omnia-infer {name}")

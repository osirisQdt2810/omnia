"""The AI settings window's native-runtime controller (ADR-005).

Lists each registered native runtime grouped by section with its on-disk install state, and
installs (venv + pip, viet-tts pulls ~GB) or uninstalls (stop the sidecar + delete the venv,
which on Windows waits for its processes to end and its files to unlock) one runtime, both off
the Qt main thread. The install/uninstall decision lives in the pure
:func:`~omnia.gui.ai_settings.html.set_native_runtime` helper; this controller injects the
off-thread runner + the page push hooks. Progress + the final outcome are pushed through
``window.__snNativeRuntime*``. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat
from omnia.gui.ai_settings.context import AiSettingsContext
from omnia.gui.ai_settings.html import native_runtimes_payload, set_native_runtime

logger = get_logger("ai_settings")


class NativeRuntimeController:
    """Native-runtimes panel ops."""

    def __init__(self, ctx: AiSettingsContext) -> None:
        self._ctx = ctx

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "native_runtimes": self.on_native_runtimes,
            "set_native_runtime": self.on_set_native_runtime,
        }

    def on_native_runtimes(self, _data: dict[str, Any]) -> dict[str, Any]:
        """The Native-runtimes panel data: each registered runtime grouped by section + state.

        Synchronous + main-thread-safe — it only reads the registry and checks each venv's
        install marker on disk (no subprocess/network). Fetched each time the Native runtimes
        subtab is shown.
        """
        return native_runtimes_payload(self._ctx.native_manager)

    def on_set_native_runtime(self, data: dict[str, Any]) -> None:
        """Install (enabled=True) or uninstall (enabled=False) one runtime, OFF-THREAD.

        Delegates the install/uninstall decision to the pure :func:`set_native_runtime` helper,
        injecting the off-thread runner + the page push hooks. Installing creates a venv and
        pip-installs the runtime (viet-tts pulls ~GB); uninstalling stops the sidecar and
        deletes the venv, which on Windows can wait seconds for the processes to end and their
        files to unlock. Either would freeze the dialog on the Qt main thread, so both run
        through :func:`run_in_background` and push progress + the final outcome through
        ``window.__snNativeRuntime*``.
        """
        set_native_runtime(
            self._ctx.native_manager,
            str(data.get("name", "")),
            bool(data.get("enabled", False)),
            run_async=self._run_native_op,
            push_progress=self._push_native_progress,
            push_done=self._push_native_done,
        )

    def _run_native_op(
        self,
        op: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[Exception], None],
        label: Text,
    ) -> None:
        """Run a runtime install/uninstall off the Qt main thread (the helper's ``run_async``)."""

        def failed(exc: Exception) -> None:
            logger.error("ai_settings: a native runtime op failed", exc_info=exc)
            on_failure(exc)

        anki_compat.run_in_background(
            op,
            on_success=on_success,
            on_failure=failed,
            label=label,
            # A venv, pip and processes, never the collection: off its single thread, so a
            # long install or a slow Windows uninstall does not queue every review behind it.
            uses_collection=False,
        )

    def _push_native_progress(self, name: str, message: str) -> None:
        """Send a runtime install progress line to ``window.__snNativeRuntimeProgress``.

        MUST marshal to the Qt main thread: this is invoked from the install op's
        ``on_progress`` callback, which runs on the ``run_in_background`` WORKER thread, and
        touching the WebView (``eval_js`` → ``webview.eval``) off the main thread hard-crashes
        Qt (a native segfault, not a catchable Python exception). ``_push_native_done`` needs no
        such marshalling — it runs from QueryOp's success/failure, already on the main thread.
        """

        # Resolved here: a step the runtime manager reports as a pair would otherwise reach the
        # page as its English.
        line = tr(message)

        def _show() -> None:
            self._ctx.eval_js(
                f"window.__snNativeRuntimeProgress({json.dumps(name)}, {json.dumps(line)});"
            )
            # The same message into the modal covering the page: this install creates a venv
            # and pip-installs a runtime, so a fixed label would sit unchanged for minutes.
            anki_compat.update_progress(line)

        anki_compat.run_on_main(_show)

    def _push_native_done(
        self, name: str, installed: bool, error: str, notice: str
    ) -> None:
        """Send a runtime install/uninstall outcome to ``window.__snNativeRuntimeDone``.

        ``installed`` is what is on disk now (an uninstall that failed leaves it installed);
        ``notice`` names what an uninstall could not delete.
        """
        result: dict[str, Any] = {"installed": installed}
        if error:
            result["error"] = error
        if notice:
            result["notice"] = notice
        self._ctx.eval_js(
            f"window.__snNativeRuntimeDone({json.dumps(name)}, {json.dumps(result)});"
        )

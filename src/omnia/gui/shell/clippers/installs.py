"""Installing, opening and checking each clipper (:class:`ClipperInstalls`).

Moved here from Smart Notes' old Integrations tab: installing a clipper is not a Smart Notes
thing, and the clippers' lookup and Phrase Check work with Smart Notes off. The installer itself
is still the one Smart Notes' clipper package ships (``ClipperInstaller``). Only loaded inside
Anki.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from omnia import addon_user_files_dir
from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t
from omnia.core.system import anki_compat
from omnia.plugins.intelligence.smart_notes.clippers.install import (
    ClipperInstaller,
    InstallError,
    SubprocessCommandRunner,
)
from omnia.plugins.intelligence.smart_notes.clippers.integrations import (
    INTEGRATIONS,
    integration_for_key,
)

logger = get_logger("clippers")


class ClipperInstalls:
    """The install ops of the Clippers page: one-click install, open or reload, and status.

    Args:
        eval_js: Runs a push in the page (``window.clippers.*``).
        repo: The config repository: the loopback token Word Lookup issued is handed over.
        native_manager: Gives the manager that finds a host Python to build the desktop clipper
            with; asked only when an install needs one.
    """

    def __init__(
        self,
        eval_js: Callable[[str], None],
        repo: Any,
        native_manager: Callable[[], Any],
    ) -> None:
        self._eval_js = eval_js
        self._repo = repo
        self._native_manager = native_manager

    def ops(self) -> dict[str, Callable[..., Any]]:
        """The ``{op_name: handler}`` map this controller owns."""
        return {
            "install_integration": self.on_install_integration,
            "launch_integration": self.on_launch_integration,
            "refresh_install_status": self.on_refresh_install_status,
        }

    @staticmethod
    def status_counts() -> dict[str, int]:
        """Per-clipper counts of notes already carrying that clipper's source tag.

        Best-effort — a collection-read failure yields 0 rather than breaking the page, so the
        "N notes so far" line never stops the Clippers page from drawing.
        """
        status: dict[str, int] = {}
        for integration in INTEGRATIONS:
            try:
                status[integration.key] = len(
                    anki_compat.find_note_ids(f"tag:{integration.source_tag}")
                )
            except Exception:  # status is cosmetic; never break the page
                logger.exception(
                    "clippers: could not count notes for integration %s",
                    integration.key,
                )
                status[integration.key] = 0
        return status

    def on_install_integration(self, data: dict[str, Any]) -> dict[str, Any]:
        """Start a one-click install of the integration ``key`` OFF the Qt main thread.

        Cloning + a PyInstaller build (desktop) is a multi-minute, hundreds-of-MB job, so it runs
        via :func:`anki_compat.run_in_background`, pushing step-by-step progress and the final
        outcome to the page through ``window.clippers.install*`` (mirrors the omnia-infer
        installer). Returns immediately with ``{"started": True}``.
        """
        key = str(data.get("key", ""))
        integration = integration_for_key(key)
        if integration is None or not integration.install_kind:
            return {
                "started": False,
                "error": t(
                    "This integration can't be installed.",
                    "Không cài được tích hợp này.",
                ),
            }

        installer = self._build_installer()

        def op() -> None:
            installer.install(
                integration, lambda msg: self._push_install_progress(key, msg)
            )

        anki_compat.run_in_background(
            op,
            on_success=lambda _none: self._push_install_done(key, ok=True),
            on_failure=lambda exc: self._push_install_done(
                key, ok=False, error=self._install_error_text(exc)
            ),
            label=t(
                "Omnia: installing {name}…",
                "Omnia: đang cài {name}…",
                name=integration.name,
            ),
        )
        return {"started": True}

    def on_launch_integration(self, data: dict[str, Any]) -> dict[str, Any]:
        """Open (desktop) or reload (web) an ALREADY-installed integration, off the Qt thread.

        Short where :meth:`on_install_integration` is long: nothing is cloned or built, so this
        finishes in the time it takes to start a process. It still goes to a worker because it
        spawns one and, for the web clipper, reads Chrome's profile files — neither belongs on
        the thread painting the page.

        Reuses the install progress channel, so the row reports success or failure exactly where
        the user is already looking, with no second mechanism to keep working.
        """
        key = str(data.get("key", ""))
        integration = integration_for_key(key)
        if integration is None or not integration.install_kind:
            return {
                "started": False,
                "error": t(
                    "This integration can't be opened.", "Không mở được tích hợp này."
                ),
            }

        # No host-Python probe: launching runs no build, and probing is a main-thread
        # subprocess sweep that would delay the very thing the user wants to be instant.
        installer = self._build_installer(resolve_host_python=False)

        def op() -> str:
            return installer.launch(integration)

        anki_compat.run_in_background(
            op,
            on_success=lambda message: self._push_install_done(
                key, ok=True, message=str(message), action="launch"
            ),
            on_failure=lambda exc: self._push_install_done(
                key, ok=False, error=self._launch_error_text(exc), action="launch"
            ),
        )
        return {"started": True}

    def on_refresh_install_status(self, _data: dict[str, Any]) -> dict[str, Any]:
        """Compute each installable integration's Install/Upgrade/Up-to-date state OFF the Qt main
        thread (a ``git ls-remote`` per integration hits the network) and push the result to
        ``window.clippers.installStatus`` so the buttons reflect it. Returns immediately.
        """
        # No host-Python needed for status (only git ls-remote + the marker), so don't probe for
        # one here — that probing is a main-thread subprocess sweep and is irrelevant to a check.
        installer = self._build_installer(resolve_host_python=False)
        installables = [i for i in INTEGRATIONS if i.install_kind]

        def op() -> dict[str, dict[str, bool]]:
            return {i.key: installer.status(i) for i in installables}

        # NO label: a labelled run pops a modal progress dialog, and this fires automatically as
        # the page opens — a modal-over-the-window that wedges the check (buttons would sit on
        # "Checking…" forever). Status is a silent background check.
        anki_compat.run_in_background(
            op,
            on_success=self._push_install_status,
            # Status is cosmetic; on any failure push an empty map (buttons fall back to "Install").
            on_failure=lambda _exc: self._push_install_status({}),
        )
        return {"started": True}

    def _build_installer(self, *, resolve_host_python: bool = True) -> ClipperInstaller:
        """Construct the installer against ``user_files/clippers`` (+ a real host Python).

        Shared by the install op and the status refresh so both clone/check the same location.
        ``resolve_host_python`` is ``False`` for the status refresh, which never builds anything —
        skipping the (main-thread) interpreter probe keeps the check cheap and side-effect-free.
        """
        return ClipperInstaller(
            clones_dir=addon_user_files_dir() / "clippers",
            host_python=(
                self._native_manager().host_python(min_python=(3, 10))
                if resolve_host_python
                else None
            ),
            runner=SubprocessCommandRunner(),
            # The GUI layer is the only place allowed to know both plugins: the token is
            # word_lookup's, the reload is smart_notes'. Read per call so a token issued after
            # this installer was built is still the one handed over.
            token_provider=self._lookup_token,
        )

    def _lookup_token(self) -> str:
        """The loopback token word_lookup issued, read raw so a shape it cannot parse is fine."""
        try:
            return str(self._repo.raw_section("word_lookup").get("token") or "")
        except Exception:
            return ""

    def _push_install_status(self, states: dict[str, dict[str, bool]]) -> None:
        """Push the per-integration install states to the page (already on the Qt main thread)."""
        self._eval_js(
            f"window.clippers && window.clippers.installStatus({json.dumps(states)});"
        )

    @staticmethod
    def _launch_error_text(exc: Exception) -> str:
        """A user-facing one-liner for a failed Open/Reload (full detail goes to the log).

        Separate from :meth:`_install_error_text` because that one says "Install failed", and
        telling someone who pressed Open that an install failed sends them to look at the wrong
        thing entirely. An :class:`InstallError` here already carries a message written for this
        button — no Chrome, no profile, not installed — so it is shown as-is.
        """
        # Not logger.exception: this runs in the failure callback, outside the except block
        # the exception was caught in, where exception() finds none and logs "NoneType: None".
        logger.error("clippers: clipper launch failed: %s", exc, exc_info=exc)
        if isinstance(exc, InstallError):
            return message_of(exc)
        return t(
            "Could not open it: {error} (see the log).",
            "Không mở được: {error} (xem log).",
            error=exc,
        )

    @staticmethod
    def _install_error_text(exc: Exception) -> str:
        """A user-facing line for a failed install: its reason, whatever raised it.

        The log gets the exception and its traceback, passed explicitly: this runs in the
        failure callback, outside the except block it was caught in, where the logger's
        ``exception()`` finds no exception and logs "NoneType: None" (it did, and two failed
        upgrades left nothing to go on). An :class:`InstallError` already says what failed,
        with the command and the end of its output; anything else is said by its type and
        message.
        """
        logger.error("clippers: clipper install failed: %s", exc, exc_info=exc)
        if isinstance(exc, InstallError):
            return message_of(exc)
        return t(
            "Install failed: {kind}: {error} (see the log).",
            "Không cài được: {kind}: {error} (xem log).",
            kind=type(exc).__name__,
            error=exc,
        )

    def _push_install_progress(self, key: str, message: str) -> None:
        """Send an install progress line to the page AND to the modal covering it (main thread).

        MUST marshal to the Qt main thread: this runs on the ``run_in_background`` worker thread,
        and touching the WebView off-thread hard-crashes Qt (see the native-runtime controller).

        The modal matters as much as the page. ``run_in_background``'s label is fixed for the
        whole run, and a clipper install is minutes of cloning, several hundred MB of pip and a
        PyInstaller freeze — so the user watched one unchanging line, with these very messages
        being written to the page the modal was covering, and reasonably read it as hung.
        """

        def _show() -> None:
            self._eval_js(
                "window.clippers && window.clippers.installProgress("
                f"{json.dumps(key)}, {json.dumps(message)});"
            )
            anki_compat.update_progress(message)

        anki_compat.run_on_main(_show)

    def _push_install_done(
        self,
        key: str,
        *,
        ok: bool,
        error: str = "",
        message: str = "",
        action: str = "install",
    ) -> None:
        """Send the install outcome to ``window.clippers.installDone`` (already on main).

        ``message`` is what a SUCCESS has to say. An install has nothing to add — the button
        flipping to "Up to date" is the whole result — but Open and Reload do: which app was
        launched, or which Chrome profile is being reloaded.

        ``action`` is sent so the page never has to INFER which job finished. Only an install
        may relabel the Install button to "Up to date"; a launch proves nothing about whether
        the clone is current, and inferring the difference from "did it send a message" would
        silently relabel the moment a launch stopped having anything to say.
        """
        result: dict[str, Any] = {"ok": ok} if ok else {"ok": False, "error": error}
        result["action"] = action
        if ok and message:
            result["message"] = message
        self._eval_js(
            "window.clippers && window.clippers.installDone("
            f"{json.dumps(key)}, {json.dumps(result)});"
        )

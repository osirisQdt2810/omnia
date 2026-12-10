"""A reusable webview-hosting dialog seam.

:class:`WebDialog` is a plain ``QDialog`` whose entire surface is an
:class:`aqt.webview.AnkiWebView` rendering caller-supplied, fully self-contained HTML
(inline CSS/JS — a strict CSP forbids external assets). The page talks back to Python
through the webview's ``pycmd`` bridge using Omnia's envelope::

    pycmd('omnia:{"plugin": "<ns>", "op": "<op>", "data": {...}}', cb)

The dialog routes each message to a handler from the ``handlers`` map (``op -> handler``);
the handler's return value (any JSON-serializable object) resolves the JS-side ``cb``.

This is the shared host for the settings UI and, later, the Smart Notes dialog. Pure Qt
glue — only loaded inside Anki; the message parsing lives in the pure
``core.reviewer.web_injector`` module it reuses.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from aqt.qt import (
    QCloseEvent,
    QDialog,
    Qt,
    QTimer,
    QVBoxLayout,
    QWebEngineView,
    QWidget,
)
from aqt.webview import AnkiWebView

from omnia.core.components.logs import get_logger
from omnia.core.reviewer.web_injector import parse_message

logger = get_logger()

# A WebDialog op handler: (data) -> JSON-serializable result returned to the JS callback.
DialogHandler = Callable[[dict[str, Any]], Any]


class WebDialog(QDialog):
    """A ``QDialog`` that hosts an ``AnkiWebView`` and routes its ``pycmd`` messages.

    Args:
        parent: The Qt parent widget (or None).
        title: The window title.
        html: A complete, self-contained HTML document (inline CSS/JS).
        handlers: Map of ``op`` name to ``handler(data) -> result``. The result is returned
            to the JS ``pycmd`` callback (serialized by Anki's bridge). A handler raising is
            logged via the Omnia logger and never crashes the dialog.
        width / height: Minimum dialog size, or with ``minimum`` the size it opens at.
        minimum: The smallest the window may be made, when that is not its opening size.
        save_before_close: For a page that saves as it changes: the script that saves what the
            page still holds and then answers with an op whose handler calls
            :meth:`close_now`. Closing the window any way at all — its title bar, Esc, Close —
            first runs it, so a change made in the last moment before closing is not lost. If
            the page does not answer within :attr:`SAVE_WAIT_MS` the window closes anyway.
            ``""`` (the default): the window closes at once.
    """

    #: How long a window that saves before closing waits for its page to say it has.
    SAVE_WAIT_MS = 2000

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        title: str,
        html: str,
        handlers: dict[str, DialogHandler],
        width: int = 640,
        height: int = 560,
        minimum: Optional[tuple[int, int]] = None,
        save_before_close: str = "",
    ) -> None:
        super().__init__(parent)
        # Delete on close so the dialog + its webview are reclaimed instead of lingering.
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self._web_cleaned = False
        self._handlers = handlers
        self._save_before_close = save_before_close
        # True once the page has saved (or was given up on): closing then really closes.
        self._may_close = not save_before_close
        self._close_timer: Optional[QTimer] = None
        self.setWindowTitle(title)
        if minimum is None:
            self.setMinimumSize(width, height)
        else:
            self.setMinimumSize(*minimum)
            self.resize(width, height)

        self._web = AnkiWebView(self)
        # A standalone settings dialog renders self-contained HTML and needs no collection;
        # without this the webview's bridge guard dereferences ``mw.col`` and crashes.
        self._web.requiresCol = False
        self._web.set_bridge_command(self._on_cmd, self)
        # Diagnostic: log whether the page actually loaded + how much body content it has, so a
        # "blank dialog" report from a real (GPU) Anki — which the offscreen test harness can't
        # reproduce — is diagnosable from omnia.log alone (did it not render, or not paint?).
        self._loading = False
        self._pending_js: list[str] = []
        self._web.loadFinished.connect(self._on_load_finished)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.addWidget(self._web)
        #: The native widget shown in place of the page (:meth:`cover`), if any.
        self._cover: Optional[QWidget] = None

        self.set_html(html)

    def cover(self, widget: Optional[QWidget]) -> None:
        """Show ``widget`` over the whole window in place of the page; None shows the page again.

        The page is hidden, not unloaded: taking the widget away finds it as it was left,
        scrolled where it was. A widget replaced or taken away is deleted with Qt; whatever it
        holds that needs letting go of (a webview of its own) is its owner's to clean up first.
        """
        old, self._cover = self._cover, widget
        if old is not None:
            self._layout.removeWidget(old)
            old.hide()
            old.deleteLater()
        if widget is not None:
            self._layout.addWidget(widget)
            widget.show()
            widget.setFocus()
        self._web.setVisible(widget is None)

    def closeEvent(self, evt: QCloseEvent) -> None:  # noqa: N802 (Qt override name)
        """Tear the hosted webview down on close so it doesn't leak.

        Each :class:`AnkiWebView` allocates a ``QWebEnginePage`` and appends two global
        ``gui_hooks`` callbacks; without ``cleanup()`` every open leaks a page and grows those
        hook lists. Cleanup runs exactly once (guarded), then the dialog schedules its own
        deletion.

        A window that saves before closing (``save_before_close``) first asks its page to, and
        stays open until the page answers.
        """
        if not self._may_close:
            evt.ignore()
            self._save_then_close()
            return
        self._cleanup_web()
        super().closeEvent(evt)
        self.deleteLater()

    def reject(self) -> None:
        """Esc, and Qt's own close: for a window that saves before closing, ask its page first.

        Qt routes Esc straight here, without a close event, so this is the second door the
        save has to stand at.
        """
        if not self._may_close:
            self._save_then_close()
            return
        super().reject()

    def close_now(self) -> None:
        """Close without asking the page again: it has saved what it held, or never answered."""
        self._may_close = True
        if self._close_timer is not None:
            self._close_timer.stop()
        self.close()

    def _save_then_close(self) -> None:
        """Ask the page to save and then close the window, with a deadline in case it cannot.

        Asked once: a second close while the page is saving only waits for the same answer.
        """
        if self._close_timer is not None:
            return
        self._close_timer = QTimer(self)
        self._close_timer.setSingleShot(True)
        self._close_timer.timeout.connect(self._close_unanswered)
        self._close_timer.start(self.SAVE_WAIT_MS)
        self.eval_js(self._save_before_close)

    def _close_unanswered(self) -> None:
        logger.warning(
            "WebDialog %r: the page did not save before closing", self.windowTitle()
        )
        self.close_now()

    def _cleanup_web(self) -> None:
        """Call ``AnkiWebView.cleanup`` exactly once (safe if the webview is missing/gone)."""
        web = getattr(self, "_web", None)
        if web is not None and not self._web_cleaned:
            self._web_cleaned = True
            web.cleanup()

    def _on_load_finished(self, ok: bool) -> None:
        """Log the page-load outcome + rendered body size (real-Anki blank-dialog diagnostic).

        Also runs the scripts that arrived while the page was loading, in order.
        """
        self._loading = False
        pending, self._pending_js = getattr(self, "_pending_js", []), []
        for js in pending:
            self.eval_js(js)
        title = self.windowTitle()
        logger.info("WebDialog %r loadFinished ok=%s", title, ok)

        def _probe(result: Any) -> None:
            logger.info("WebDialog %r body-probe: %s", title, result)

        try:
            self._web.evalWithCallback(
                "(function(){var b=document.body;"
                "return b?(b.innerHTML.length+' chars, '+b.children.length+' children'):"
                "'no body';})()",
                _probe,
            )
        except Exception:  # diagnostic only — never let it affect the dialog
            logger.exception("WebDialog %r body-probe failed", title)

    def set_html(self, html: str) -> None:
        """Render ``html`` in the webview.

        Prefer ``AnkiWebView.setHtml`` (serves via Anki's media server) — that is the ONLY
        path that wires the ``pycmd`` *callback* round-trip, so a handler's return value
        actually reaches the JS ``cb``. A page that populates itself via callbacks
        (``list_note_types``/``load``) is blank without it. Fall back to the base
        ``QWebEngineView.setHtml`` only when there's no media server (e.g. the headless test
        stub), where the page still renders but callbacks are inert.

        Guarded the same way :meth:`eval_js` is, and for the same reason: a dialog that re-renders
        itself from an off-thread callback (the sync panel does, when the other machine answers)
        can have been closed by then, and writing HTML into a deleted C++ webview crashes Anki
        rather than raising anything Python can catch.
        """
        from aqt import mw
        from aqt.qt import sip

        if self._web_cleaned or sip.isdeleted(self._web):
            return
        if getattr(mw, "mediaServer", None) is not None:
            # setHtml is asynchronous: until loadFinished, eval_js would hit the old (or no)
            # document and be lost, so scripts wait in a queue (see eval_js).
            self._loading = True
            self._web.setHtml(html)
        else:
            QWebEngineView.setHtml(self._web, html)

    def eval_js(self, js: str) -> None:
        """Evaluate ``js`` in the hosted webview.

        For pushing a result the page can't receive through the synchronous ``pycmd`` callback
        (e.g. an op whose work runs off the Qt main thread and reports back later).

        A late off-thread callback can fire after the dialog is closed (cleanup +
        ``deleteLater``); calling ``eval`` on the deleted C++ webview would crash. Guard on both
        our cleanup flag and sip's liveness check before touching the webview.
        """
        from aqt.qt import sip

        if self._web_cleaned or sip.isdeleted(self._web):
            return
        if getattr(self, "_loading", False):
            self._pending_js.append(js)
            return
        self._web.eval(js)

    def _on_cmd(self, message: str) -> Any:
        """Bridge entry point: route an ``omnia:`` envelope to its ``op`` handler.

        Returns the handler's result (serialized to the JS callback) or None for messages we
        don't own / can't parse. A handler exception is logged and swallowed so a UI action
        can never crash the dialog.
        """
        parsed = parse_message(message)
        if parsed is None:
            return None
        handler = self._handlers.get(parsed.op)
        if handler is None:
            return None
        try:
            return handler(parsed.data)
        except Exception:  # UI boundary: never let a handler crash the dialog
            logger.exception("WebDialog handler for op %r failed", parsed.op)
            return None

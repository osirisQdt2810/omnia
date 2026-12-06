"""JavaScript in one webview, answered synchronously (:class:`PageScript`).

Qt answers ``runJavaScript`` on a later turn of the event loop. A shot is a straight sequence
(open, act, wait, capture), so every call here spins a local event loop until the answer is in:
the rest of Anki keeps running meanwhile, timers and bridge messages included.

A page drawn in a settings pane's frame (``srcdoc``) shares the settings page's origin, so
:meth:`PageScript.in_frame` reaches it from the settings page's own script.
"""

from __future__ import annotations

import json
import time
from typing import Any

from aqt.qt import QApplication, QEventLoop, QRect, Qt, QTimer

#: The open settings pane's frame, as an expression of the settings page.
OPEN_FRAME = "document.querySelector('.omnia-pane:not([hidden]) .omnia-embed-frame')"


def pump(ms: int) -> None:
    """Let Anki run for ``ms`` milliseconds (paints, timers, bridge messages)."""
    loop = QEventLoop()
    QTimer.singleShot(max(0, ms), loop.quit)
    loop.exec()


def hide_tooltips() -> None:
    """Hide every tooltip window on screen.

    Anki's ``closeTooltip`` only schedules the old label's deletion, which the nested event
    loops of :func:`pump` never run: without this the old tooltip stays painted beside a new
    one (and the camera composes both).
    """
    from aqt.utils import closeTooltip

    closeTooltip()
    for widget in QApplication.topLevelWidgets():
        if widget.isVisible() and widget.windowType() == Qt.WindowType.ToolTip:
            widget.hide()


class PageScript:
    """Runs scripts in one webview's page and waits for their answers."""

    def __init__(self, view: Any, *, frame: bool = False) -> None:
        """Args:
        view: The ``QWebEngineView`` (an ``AnkiWebView``).
        frame: Run in the open settings pane's framed page instead of the page itself.
        """
        self.view = view
        self.frame = frame

    def in_frame(self) -> PageScript:
        """The same webview, its open pane's framed page."""
        return PageScript(self.view, frame=True)

    def run(self, js: str, *, timeout_ms: int = 5000) -> Any:
        """The value of expression ``js`` (JSON-able), evaluated in the page.

        Raises:
            TimeoutError: The page did not answer in time.
        """
        source = js
        if self.frame:
            # The frame's own window evaluates it, so its globals are the page's own.
            source = (
                f"(function(){{var f={OPEN_FRAME};"
                f"if(!f||!f.contentWindow)return null;"
                f"return f.contentWindow.eval({json.dumps(js)});}})()"
            )
        answer: dict[str, Any] = {}
        loop = QEventLoop()

        def done(value: Any) -> None:
            answer["value"] = value
            loop.quit()

        self.view.page().runJavaScript(source, done)
        QTimer.singleShot(timeout_ms, loop.quit)
        loop.exec()
        if "value" not in answer:
            raise TimeoutError(f"the page did not answer: {js[:80]!r}")
        return answer["value"]

    def wait_for(self, predicate: str, *, timeout_ms: int = 8000) -> None:
        """Wait until expression ``predicate`` is truthy in the page.

        Raises:
            TimeoutError: It was not, after ``timeout_ms``.
        """
        deadline = time.monotonic() + timeout_ms / 1000
        while time.monotonic() < deadline:
            try:
                if self.run(f"!!({predicate})", timeout_ms=2000):
                    return
            except TimeoutError:
                pass
            pump(100)
        raise TimeoutError(f"still waiting for: {predicate[:120]}")

    def click(self, selector: str, index: int = 0) -> None:
        """Click the ``index``-th element ``selector`` matches, as a user would.

        Raises:
            LookupError: Nothing matches.
        """
        found = self.run(
            f"(function(){{var e=document.querySelectorAll({json.dumps(selector)})"
            f"[{int(index)}];if(!e)return false;"
            f"e.scrollIntoView({{block:'nearest'}});e.click();return true;}})()"
        )
        if not found:
            raise LookupError(f"nothing to click at {selector!r}[{index}]")

    def box(self, selector: str) -> tuple[float, float, float, float] | None:
        """``(x, y, width, height)`` of the first match, in the webview's CSS pixels.

        For a framed page, the frame's own offset is added, so the box is the webview's.
        """
        frame_offset = (
            f"var f={OPEN_FRAME};var o=f?f.getBoundingClientRect():{{left:0,top:0}};"
            if self.frame
            else "var o={left:0,top:0};"
        )
        root = "f.contentDocument" if self.frame else "document"
        value = PageScript(self.view).run(
            f"(function(){{{frame_offset}var d={root};if(!d)return null;"
            f"var e=d.querySelector({json.dumps(selector)});if(!e)return null;"
            f"var r=e.getBoundingClientRect();"
            f"return [r.left+o.left,r.top+o.top,r.width,r.height];}})()"
        )
        if not value:
            return None
        x, y, width, height = (float(part) for part in value)
        return x, y, width, height

    def rect_in(self, widget: Any, selector: str, pad: int = 0) -> QRect:
        """The first match's box in ``widget``'s own pixels (an ancestor of the view), padded.

        Raises:
            LookupError: Nothing matches.
        """
        box = self.box(selector)
        if box is None:
            raise LookupError(f"nothing matches {selector!r}")
        zoom = self.view.zoomFactor()
        x, y, width, height = (value * zoom for value in box)
        origin = self.view.mapTo(widget, self.view.rect().topLeft())
        return QRect(
            round(origin.x() + x) - pad,
            round(origin.y() + y) - pad,
            round(width) + 2 * pad,
            round(height) + 2 * pad,
        )

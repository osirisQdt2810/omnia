"""The windows a shot's steps open (:class:`WindowCatcher`): dialogs, menus, new windows.

A dialog run with ``exec()`` waits for a click nobody makes, and so does a menu: the step that
opens one would never return. While a shot's steps run (and its picture is taken), ``exec`` on
``QDialog`` (message boxes included) and ``QMenu`` SHOWS the window instead, returns as if it
was cancelled, and the window is kept: the code after it reads "the user closed it", which is
harmless for a picture. The static message boxes (``QMessageBox.question`` and its siblings,
behind Anki's ``askUser``) build the same box, show and keep it, and answer "no button". A window opened with a plain ``show()`` (the Browser, from the
Assistant) is found by comparing the top-level windows before and after the steps.

The last window opened is what an ``opened`` crop frames, whole, at most 960 px wide; when the
shot ends every window it opened is closed again.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Any, Optional

from aqt.qt import (
    QApplication,
    QDialog,
    QMenu,
    QMessageBox,
    QPoint,
    Qt,
    QWebEngineView,
    QWidget,
)

from scripts.dev.guide_shots.driver.camera import Framing
from scripts.dev.guide_shots.driver.page import PageScript, pump
from scripts.dev.guide_shots.shot_list import Step

#: The widest a picture may be, and the tallest an opened window is kept at when narrowed.
_MAX_WIDTH, _MAX_HEIGHT = 960, 720
#: Window types that are not "a window the step opened" (Anki's tooltips).
_NOT_WINDOWS = (Qt.WindowType.ToolTip,)
#: The static message boxes, and the icon each draws.
_STATIC_BOXES = {
    "question": QMessageBox.Icon.Question,
    "information": QMessageBox.Icon.Information,
    "warning": QMessageBox.Icon.Warning,
    "critical": QMessageBox.Icon.Critical,
}


class WindowCatcher:
    """Shows modal windows instead of running them, and remembers what the steps opened."""

    def __init__(self) -> None:
        self._caught: list[Any] = []
        #: The windows open before the steps; None until :meth:`catching` has started.
        self._before: Optional[list[QWidget]] = None
        self._saved: list[tuple[Any, str, Any]] = []
        #: Where the next menu pops up, in global pixels (a surface sets it before opening one).
        self.menu_at: Optional[QPoint] = None

    @contextlib.contextmanager
    def catching(self) -> Iterator[None]:
        """While the block runs, ``exec`` shows dialogs and menus and keeps them."""
        self._before = self._windows()
        self._patch(QDialog, "exec", self._shown)
        self._patch(QMessageBox, "exec", self._shown)
        self._patch(QMenu, "exec", self._popped)
        for name, icon in _STATIC_BOXES.items():
            self._patch_static(QMessageBox, name, icon)
        try:
            yield
        finally:
            for owner, name, real in reversed(self._saved):
                setattr(owner, name, real)
            self._saved.clear()

    def count(self) -> int:
        """How many dialogs, menus and windows the steps have opened so far (a window shown
        with a plain ``show()``, such as Anki's Card Info, counts too; a caught dialog, being a
        visible top-level window as well, counts once)."""
        shown = [w for w in self._fresh() if not any(w is c for c in self._caught)]
        return len(self._caught) + len(shown)

    def opened(self) -> Any:
        """The window the steps opened last.

        Raises:
            LookupError: They opened none.
        """
        caught = [window for window in self._caught if window.isVisible()]
        if caught:
            return caught[-1]
        fresh = self._fresh()
        if not fresh:
            raise LookupError("no window was opened by the steps")
        return fresh[-1]

    def framing(self) -> Framing:
        """The window the steps opened last, whole, its pages and labels checked."""
        window = self.opened()
        if window.width() > _MAX_WIDTH:
            window.resize(_MAX_WIDTH, min(window.height(), _MAX_HEIGHT))
            pump(500)
        pages = [
            PageScript(view)
            for view in window.findChildren(QWebEngineView)
            if view.isVisible()
        ]
        return Framing(widget=window, pages=pages, widgets=[window])

    def run_js(self, step: Step) -> None:
        """The ``opened_js`` step: run ``code`` in the page of the window opened last.

        Raises:
            LookupError: No window was opened, or the one opened has no page.
        """
        views = [
            view
            for view in self.opened().findChildren(QWebEngineView)
            if view.isVisible()
        ]
        if not views:
            raise LookupError("the window the steps opened has no page")
        page = PageScript(views[0])
        wanted = step.arg("wait_for")
        if wanted:
            page.wait_for(str(wanted), timeout_ms=int(step.arg("timeout_ms", 8000)))
        page.run(str(step.arg("code")))
        pump(400)

    def release(self) -> None:
        """Close every window the steps opened."""
        fresh = self._fresh()
        for window in [*reversed(self._caught), *fresh]:
            with contextlib.suppress(RuntimeError):  # already deleted by Qt
                if isinstance(window, QDialog):
                    window.reject()
                window.close()
        if self._caught or fresh:
            pump(300)
        self._caught.clear()
        self._before = None
        self.menu_at = None

    # --- the stand-ins for exec -------------------------------------------------------
    def _shown(self, dialog: Any, *_args: Any) -> int:
        """``exec`` on a dialog: show it, keep it, and answer "cancelled"."""
        self._caught.append(dialog)
        dialog.show()
        pump(400)
        return 0

    def _popped(self, menu: Any, *args: Any) -> None:
        """``exec`` on a menu: pop it up where the surface asked (or where it was asked to)."""
        if not isinstance(menu, QMenu):
            return None  # the static overload (a list of actions): nothing to keep
        where = self.menu_at or next(
            (arg for arg in args if isinstance(arg, QPoint)), QPoint(0, 0)
        )
        self._caught.append(menu)
        menu.popup(where)
        pump(300)
        return None

    def _boxed(
        self,
        icon: Any,
        parent: Any,
        title: str,
        text: str,
        buttons: Any = None,
        default: Any = None,
    ) -> Any:
        """A static message box: the same box, shown and kept; "no button" was pressed."""
        box = QMessageBox(parent)
        box.setIcon(icon)
        box.setWindowTitle(title)
        box.setText(text)
        if buttons is not None:
            box.setStandardButtons(buttons)
        if default is not None:
            box.setDefaultButton(default)
        self._shown(box)
        return QMessageBox.StandardButton.NoButton

    def _patch_static(self, owner: Any, name: str, icon: Any) -> None:
        """Replace the static message box ``owner.name`` with :meth:`_boxed`."""
        if name not in owner.__dict__:
            return
        self._saved.append((owner, name, owner.__dict__[name]))

        def boxed(parent: Any, title: str, text: str, *rest: Any, **named: Any) -> Any:
            buttons = rest[0] if rest else named.get("buttons")
            default = rest[1] if len(rest) > 1 else named.get("defaultButton")
            return self._boxed(icon, parent, title, text, buttons, default)

        setattr(owner, name, staticmethod(boxed))

    def _patch(self, owner: Any, name: str, stand_in: Any) -> None:
        """Replace ``owner.name`` where ``owner`` defines it (a subclass inherits the stand-in)."""
        if name not in owner.__dict__:
            return
        self._saved.append((owner, name, owner.__dict__[name]))
        setattr(owner, name, lambda target, *args: stand_in(target, *args))

    def _fresh(self) -> list[QWidget]:
        """The windows open now that were not before the steps (none before they started)."""
        if self._before is None:
            return []
        before = self._before
        return [w for w in self._windows() if not any(w is old for old in before)]

    @staticmethod
    def _windows() -> list[QWidget]:
        """The visible top-level windows, tooltips aside, in creation order."""
        return [
            window
            for window in QApplication.topLevelWidgets()
            if window.isVisible()
            and not any(window.windowType() == kind for kind in _NOT_WINDOWS)
            and not isinstance(window, QMenu)
        ]

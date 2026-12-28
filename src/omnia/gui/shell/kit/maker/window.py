"""The window that makes notes (:class:`MakerWindow`): one page, one state at a time.

Python holds what is chosen, made and ticked; the page only draws the state it is given
(:meth:`MakerWindow.show_state`) and says what was pressed. So every rule is a class that knows
nothing of Qt or of the page.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any, Optional

from aqt.qt import QCloseEvent, QColor, QEvent, QObject, QWidget

from omnia.core.components import services
from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.maker.document import MakerLook, maker_html
from omnia.gui.shell.kit.maker.run import WorkInHand
from omnia.gui.shell.kit.web_dialog import DialogHandler, WebDialog

#: The settings window's opener (ADR-019: asked by name).
_SETTINGS_WINDOW = "omnia.settings"


class FileDrop(QObject):  # type: ignore[misc]
    """Hears a file dragged onto a webview and dropped there.

    A page is given a dropped file's name and bytes, never where it is; Qt knows the path. The
    page is told only that one is over it.

    Args:
        view: The webview.
        over: Told True when a file comes over it, False when it leaves or is dropped.
        dropped: Given the path.
    """

    def __init__(
        self,
        view: QWidget,
        over: Callable[[bool], None],
        dropped: Callable[[Path], None],
    ) -> None:
        super().__init__(view)
        self._over = over
        self._dropped = dropped
        view.setAcceptDrops(True)
        view.installEventFilter(self)

    def eventFilter(  # noqa: N802 (Qt override name)
        self, _watched: Optional[QObject], event: Optional[QEvent]
    ) -> bool:
        """Take the drag's events; everything else goes on to the page."""
        kind = event.type() if event is not None else None
        if kind == QEvent.Type.DragLeave:
            self._over(False)
            return True
        if kind not in (QEvent.Type.DragEnter, QEvent.Type.DragMove, QEvent.Type.Drop):
            return False
        path = self._file(event)
        if path is None:
            event.ignore()  # type: ignore[union-attr]
            return True
        event.acceptProposedAction()  # type: ignore[union-attr]
        if kind == QEvent.Type.DragEnter:
            self._over(True)
        elif kind == QEvent.Type.Drop:
            self._over(False)
            self._dropped(path)
        return True

    @staticmethod
    def _file(event: Any) -> Optional[Path]:
        """The first file on this computer in what is dragged."""
        for url in event.mimeData().urls():
            path = Path(url.toLocalFile()) if url.isLocalFile() else None
            if path is not None and path.is_file():
                return path
        return None


class MakerWindow(WebDialog):
    """Shows the steps of making notes, and closes only when nothing is lost by it.

    Args:
        parent: The window it opens over.
        title: The window's title.
        look: How it looks.
        handlers: What the page may ask for.
        size: The size it opens at, and ``minimum`` the smallest it may be made.
    """

    def __init__(
        self,
        parent: Any,
        *,
        title: str,
        look: MakerLook,
        handlers: Mapping[str, DialogHandler],
        size: tuple[int, int],
        minimum: tuple[int, int],
    ) -> None:
        super().__init__(
            parent,
            title=title,
            html=maker_html(look),
            handlers=dict(handlers),
            width=size[0],
            height=size[1],
            minimum=minimum,
        )
        #: What is made in the background.
        self.work = WorkInHand()
        self._gone = False
        # A clip starts when its scene is pressed, though it comes a moment after the press.
        gesture = getattr(self._web, "setPlaybackRequiresGesture", None)
        if callable(gesture):
            gesture(False)
        page = self._web.page()
        if page is not None:
            page.setBackgroundColor(QColor(look.ground))

    # --- the page -----------------------------------------------------------------------------
    def show_state(self, state: Mapping[str, Any]) -> None:
        """Have the page show ``state``; ``state["step"]`` names the step it is at."""
        self._call("show", dict(state))

    def tell(self, topic: str, what: Any) -> None:
        """Hand the page something beside its state: a still, a clip, a file over it."""
        self._call("tell", topic, what)

    def _call(self, name: str, *what: Any) -> None:
        if not self._gone:
            said = ", ".join(json.dumps(each) for each in what)
            self.eval_js(f"omniaMaker.{name}({said})")

    def take_files(self, taken: Callable[[Path], None]) -> None:
        """Let a file be dropped on the window; ``taken`` gets it."""
        FileDrop(
            self._web,
            lambda over: self.tell("over", over),
            # Not from inside the drop: it may open a window, and the drag is still going on.
            lambda path: self.later(lambda: taken(path)),
        )

    def later(self, run: Callable[[], None]) -> None:
        """Call ``run`` once the page's own call is over: a window opened inside it is never
        drawn. A window closed by then calls nothing."""
        anki_compat.single_shot(0, lambda: None if self._gone else run())

    def open_settings(self, pane: str, back: Callable[[], None]) -> None:
        """Open the settings window at ``pane``; ``back`` is called once it is closed."""
        opener = services.lookup(_SETTINGS_WINDOW)

        def go() -> None:
            if callable(opener):
                opener(pane)
            if not self._gone:
                back()

        self.later(go)

    # --- closing --------------------------------------------------------------------------------
    def lost(self) -> str:
        """What to ask before closing, because something would be lost; ``""``: nothing.

        By itself the work under way; a window that has made something asks about that.
        """
        if not self.work.busy:
            return ""
        return t(
            "This is not finished. Close and stop it? Nothing has been added yet.",
            "Việc này chưa xong. Đóng và dừng lại? Chưa có gì được thêm.",
        )

    def finish(self, said: str, deck: str) -> None:
        """What was made is in ``deck``: close, say so, and show that deck."""
        self.accept()
        anki_compat.show_tooltip(said, 5000)
        anki_compat.show_deck(deck)

    def let_go(self) -> None:
        """The window is closing: stop what runs. A window that has made something drops it."""
        self.work.stop()

    def _leaves(self) -> bool:
        """Whether the window may close: asked when something would be lost."""
        question = self.lost()
        if question:
            from aqt.utils import askUser

            if not askUser(question, parent=self, defaultno=True):
                return False
        self.let_go()
        return True

    def abandon(self) -> None:
        """Close at once, asking nothing: the profile is closing."""
        self.let_go()
        self.done(0)

    def reject(self) -> None:
        """Close: ask first when something made would be lost."""
        if self._leaves():
            super().reject()

    def closeEvent(self, evt: QCloseEvent) -> None:  # noqa: N802 (Qt override name)
        """The title bar's button: as :meth:`reject`, before the page is taken down."""
        if self._gone or self._leaves():
            super().closeEvent(evt)
        else:
            evt.ignore()

    def done(self, result: int) -> None:
        """Every way the window ends comes here: the page goes with it."""
        self._gone = True
        self._cleanup_web()
        super().done(result)

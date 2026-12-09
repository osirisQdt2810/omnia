"""The Browser's "Fix phrases…" entries: its Notes menu and its right-click menu (:class:`FixPhrasesMenu`).

Installed while Phrase Check is on and taken out again when it is switched off, the entries of
Browser windows already open included: a feature switched off leaves no trace (CONVENTIONS).
"""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any

from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat

#: Fired once per Browser window, when its menu bar is built: the Notes menu gets the entry.
_MENUS_HOOK = "browser_menus_did_init"
#: Fired on every right-click in the Browser's table.
_CONTEXT_HOOK = "browser_will_show_context_menu"

#: The entry, named for the add-on like every Omnia entry in Anki's own menus.
LABEL = Text("🪄 Omnia · Fix phrases…", "🪄 Omnia · Sửa câu…")
TIP = Text(
    "[Omnia] Check the sentences of the selected notes with Phrase Check and write the fixes "
    "where its rules say — one undo step",
    "[Omnia] Kiểm tra các câu trong những note đang chọn bằng Phrase Check và ghi câu đã sửa "
    "vào chỗ các quy tắc của nó chỉ định — hoàn tác bằng một bước",
)


class FixPhrasesMenu:
    """Puts "Fix phrases…" in the Browser and takes it out again.

    Args:
        on_fix: Called with the Browser whose entry was chosen.
    """

    def __init__(self, on_fix: Callable[[Any], None]) -> None:
        self._on_fix = on_fix
        #: The Notes-menu entries added, with their menu, so switching off removes them.
        self._added: list[tuple[Any, Any]] = []

    def install(self) -> None:
        """Add the entry to every Browser opened from now on, and to each right-click."""
        anki_compat.subscribe_hook(_MENUS_HOOK, self._on_menus)
        anki_compat.subscribe_hook(_CONTEXT_HOOK, self._on_context_menu)

    def uninstall(self) -> None:
        """Take every entry out, the ones already in open Browsers too."""
        anki_compat.unsubscribe_hook(_MENUS_HOOK, self._on_menus)
        anki_compat.unsubscribe_hook(_CONTEXT_HOOK, self._on_context_menu)
        added, self._added = self._added, []
        for menu, action in added:
            # A Browser closed meanwhile took its menu with it: nothing left to remove.
            with contextlib.suppress(RuntimeError):
                menu.removeAction(action)

    def _on_menus(self, browser: Any) -> None:
        menu = getattr(getattr(browser, "form", None), "menu_Notes", None)
        if menu is None:
            return
        menu.addSeparator()
        action = self._action(browser, menu)
        menu.addAction(action)
        self._added.append((menu, action))

    def _on_context_menu(self, browser: Any, menu: Any) -> None:
        menu.addSeparator()
        menu.addAction(self._action(browser, menu))

    def _action(self, browser: Any, menu: Any) -> Any:
        from aqt.qt import QAction

        action = QAction(tr(LABEL), menu)
        action.setToolTip(tr(TIP))
        action.setStatusTip(tr(TIP))
        menu.setToolTipsVisible(True)  # QMenu hides action tooltips unless this is on
        action.triggered.connect(lambda: self._on_fix(browser))
        return action

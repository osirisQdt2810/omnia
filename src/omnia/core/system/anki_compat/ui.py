"""Main-window UI: tooltips, file pickers, external links, the browser, the previewer, Tools menu."""

from __future__ import annotations

import contextlib
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import Text, tr
from omnia.core.system import anki_compat


def show_tooltip(text: str, period_ms: Optional[int] = None) -> None:
    """Show Anki's transient tooltip; a no-op outside Anki or if Qt is not up yet.

    ``period_ms`` is how long it stays up; ``None`` keeps Anki's own default (about 3 s), which
    is too short for a summary that names fields and reasons. A :class:`~omnia.core.language.i18n.Text`
    is shown in Omnia's current language.
    """
    with contextlib.suppress(Exception):
        from aqt.utils import tooltip

        if period_ms is None:
            tooltip(tr(text))
        else:
            tooltip(tr(text), period=period_ms)


def open_browser(search: str) -> None:
    """Open Anki's Browse window on ``search`` (a read-only view of the cards it finds)."""
    from aqt import dialogs

    dialogs.open("Browser", anki_compat.main_window(), search=(search,))


def open_card_previewer(card: Any, on_close: Callable[[], None]) -> Any:
    """Open Anki's card previewer (Browse → Preview's window) on ``card`` alone; return it.

    Its arrows turn the card over and back; it shows no other card until
    :func:`previewer_show_card` gives it one. ``on_close`` runs when it closes. Anki's previewer
    never answers a card: nothing is reviewed or scheduled.

    Raises:
        AttributeError, TypeError: The running Anki's previewer has another shape.
    """
    from aqt.browser.previewer import MultiCardPreviewer

    class _OneCardPreviewer(MultiCardPreviewer):  # type: ignore[misc]
        """A previewer of the card it is given, with its sides behind the arrows."""

        shown: Any = None
        changed = True

        def card(self) -> Any:
            return self.shown

        def card_changed(self) -> bool:
            changed, self.changed = self.changed, False
            return changed

        def _render_scheduled(self) -> None:
            super()._render_scheduled()
            self._updateButtons()

    previewer = _OneCardPreviewer(
        parent=None, mw=anki_compat.main_window(), on_close=on_close
    )
    previewer.shown = card
    previewer.open()
    return previewer


def previewer_show_card(previewer: Any, card: Any) -> None:
    """Show ``card`` in a previewer :func:`open_card_previewer` opened, question first."""
    previewer.shown = card
    previewer.changed = True
    # Anki skips a render whose card id and note are unchanged; what changed is Omnia's plan for
    # the card (a form, a pair), so the last render is forgotten as its own open() does.
    previewer._last_state = None
    previewer.render_card()
    previewer.activateWindow()


def previewer_turn_over(previewer: Any) -> None:
    """Turn a previewer's card to its answer side (what its right arrow does)."""
    if previewer.state() == "question":
        previewer._on_next()


def pick_file(
    *,
    title: str = Text("Select a file", "Chọn một tệp"),
    file_filter: str = Text("All files (*)", "Mọi tệp (*)"),
    parent: Optional[Any] = None,
    start_dir: str = "",
) -> str:
    """Open a native file picker and return the chosen path ("" if cancelled).

    Main-thread only (called from a pycmd handler).

    Args:
        title: The dialog title.
        file_filter: Qt filter string.
        parent: Parent widget.
        start_dir: Where the picker opens. Defaulting this to the collection's media folder is
            what makes "test my tool against a file already in my collection" one click instead
            of a hunt through a per-platform profile path the user has never had to know.
    """
    from aqt.qt import QFileDialog

    path, _ = QFileDialog.getOpenFileName(
        parent or anki_compat.main_window(), tr(title), start_dir, tr(file_filter)
    )
    return str(path or "")


def open_external_url(url: str) -> None:
    """Open ``url`` in the user's default browser (for 'manage credit/quota' links)."""
    from aqt.utils import openLink

    openLink(url)


def open_local_path(path: Any) -> None:
    """Open a local file or folder with the OS's default handler.

    A folder opens in the file manager. A file opens with its default handler, which LAUNCHES
    it when it is an installer (``ShellExecute`` on a Windows ``.exe``, Installer.app on a macOS
    ``.pkg``) or an app bundle — the Sync pane's Tailscale row relies on exactly that.

    Qt's ``QDesktopServices`` handles the platform difference (Finder, Explorer, the desktop's
    default handler), so no caller has to branch on ``sys.platform`` — which is exactly the
    kind of branch that ships working on the machine it was written on and broken elsewhere.
    Anki already depends on Qt, so this adds nothing to vendor.
    """
    from aqt.qt import QDesktopServices, QUrl

    QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


# --- Tools-menu action + shortcut (used by auto_flip's Ctrl+J toggle) ------------------
#: Omnia's live Tools-menu actions and the label each was made with (a ``Text`` pair), so a
#: language switch reaches them: the menu relabels them every time it opens.
_tools_labels: dict[Any, str] = {}


#: The Tools menu whose ``aboutToShow`` already relabels them (connected once per menu).
_relabelling_menu: Any = None


def relabel_tools_menu_actions() -> None:
    """Show every Omnia Tools-menu action in the current language."""
    for action, label in list(_tools_labels.items()):
        try:
            action.setText(tr(label))
        except (
            RuntimeError
        ):  # its C++ object is gone (a plugin left without removing it)
            _tools_labels.pop(action, None)


def _relabel_when_shown(menu: Any) -> None:
    global _relabelling_menu
    signal = getattr(menu, "aboutToShow", None)
    if menu is _relabelling_menu or signal is None:
        return
    signal.connect(anki_compat.relabel_tools_menu_actions)
    _relabelling_menu = menu


def add_tools_menu_action(
    label: str,
    callback: Callable[[bool], None],
    *,
    checkable: bool = False,
    checked: bool = False,
    shortcut: Optional[str] = None,
) -> Any:
    """Add a ``QAction`` to Anki's Tools menu and return it (for later removal).

    Args:
        label: The menu item text; a ``Text`` pair follows the interface language (the menu
            relabels its actions as it opens).
        callback: Invoked on trigger with the action's checked state (always ``False`` for
            a non-checkable action).
        checkable: Whether the action is a toggle.
        checked: Initial checked state when ``checkable``.
        shortcut: Optional key sequence (e.g. ``"Ctrl+J"``).

    Returns:
        The created ``QAction`` (pass it to :func:`remove_tools_menu_action` to tear down).
    """
    from aqt.qt import QAction, QKeySequence

    mw = anki_compat.main_window()
    action = QAction(tr(label), mw)
    if checkable:
        action.setCheckable(True)
        action.setChecked(checked)
    if shortcut:
        action.setShortcut(QKeySequence(shortcut))
    action.triggered.connect(lambda *_a: callback(action.isChecked()))
    mw.form.menuTools.addAction(action)
    _tools_labels[action] = label
    _relabel_when_shown(mw.form.menuTools)
    return action


def shortcut_already_taken(shortcut: str) -> list[str]:
    """Return the labels of the main window's actions already bound to ``shortcut``.

    Qt does not resolve a collision, it refuses one: two actions carrying the same key
    sequence in overlapping contexts make the shortcut *ambiguous*, and Qt then fires
    NEITHER. To the user that is not a conflict, it is a dead key — no menu entry reacts, no
    message appears, and nothing in either add-on has said anything. Silence is the worst
    failure a keyboard shortcut can have, so a caller that binds one can ask first and say
    something instead.

    Only ``QAction`` shortcuts are visible here. An add-on that registers its keys through
    ``state_shortcuts_will_change`` — the reviewer's own list of plain key/callable pairs —
    is invisible to this, and its clash is still a dead key with no explanation. The add-on
    that motivated this check happens to do both, which is why it is caught.

    Args:
        shortcut: The key sequence to look for, in Qt's own spelling.

    Returns:
        The other actions' texts, empty when the sequence is free. Never raises: a diagnostic
        that breaks the feature it is diagnosing is worse than no diagnostic.
    """
    try:
        from aqt.qt import QAction, QKeySequence

        wanted = QKeySequence(shortcut)
        if wanted.isEmpty():
            return []
        clashes = []
        for action in anki_compat.main_window().findChildren(QAction):
            if action.shortcut() != wanted:
                continue
            text = str(action.text() or "").replace("&", "").strip()
            clashes.append(text or "an unnamed action")
        return clashes
    except Exception:
        from omnia.core.components.logs import get_logger

        get_logger().debug("could not check whether %r is already bound", shortcut)
        return []


def remove_tools_menu_action(action: Any) -> None:
    """Remove an action created by :func:`add_tools_menu_action`, and dispose of it.

    ``QWidget.removeAction`` detaches an action from the MENU; it does not reparent or destroy
    it. Every action here was created with ``mw`` as its parent, so without the disposal below
    each one outlives its plugin as a child of the main window — a plugin toggled or
    reconfigured ten times leaves seventy of them behind. They hold no active shortcut, so
    nothing misbehaves, but anything that ASKS the window what it contains sees them: the
    clash check in :func:`shortcut_already_taken` reported a plugin's own retired actions as
    the thing holding its keys, and told the user to uninstall the add-on it is part of.
    """
    if action is None:
        return
    _tools_labels.pop(action, None)
    anki_compat.main_window().form.menuTools.removeAction(action)
    action.setParent(None)
    action.deleteLater()

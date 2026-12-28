"""Main-window UI: tooltips, file pickers, external links, the browser, a card view, Tools menu."""

from __future__ import annotations

import contextlib
import json
import re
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


def show_deck(name: str, *, leave_review: bool = False) -> None:
    """Show the deck ``name`` in Anki's main window, ready to study: where new cards went.

    A review under way is not left for it, unless ``leave_review``: the learner asked for the
    deck. Nothing happens when there is no such deck.
    """
    main = anki_compat.main_window()
    deck_id = main.col.decks.id_for_name(name)
    if deck_id is None or (main.state == "review" and not leave_review):
        return
    main.col.decks.select(deck_id)
    main.moveToState("overview")


def open_browser(search: str) -> None:
    """Open Anki's Browse window on ``search`` (a read-only view of the cards it finds)."""
    from aqt import dialogs

    dialogs.open("Browser", anki_compat.main_window(), search=(search,))


#: Anki's typing-box marker in a rendered side (``[[type:Field]]``).
_TYPE_BOX = re.compile(r"\[\[type:[^\]]+\]\]")
#: The rule between a card's front and its answer, as ``{{FrontSide}}`` backs write it.
_ANSWER_RULE = "<hr id=answer>"


def card_webview(
    parent: Any, card_of: Callable[[], Any], on_message: Callable[[str], Any]
) -> Any:
    """A webview to draw cards in, set up as Anki's previewer sets up its own; returned.

    It holds the reviewer's page (its stylesheet, MathJax and ``reviewer.js``), so a card drawn
    in it with :func:`show_card_side` looks and plays as reviewing draws it, and the hook Anki's
    previewer runs for its webview runs for this one. A card's own replay button plays the card
    ``card_of`` names; every other ``pycmd`` message the page sends goes to ``on_message``.
    """
    from aqt import gui_hooks
    from aqt.sound import play_clicked_audio
    from aqt.webview import AnkiWebView, AnkiWebViewKind

    mw = anki_compat.main_window()
    web = AnkiWebView(parent=parent, kind=AnkiWebViewKind.PREVIEWER)
    gui_hooks.card_review_webview_did_init(web, AnkiWebViewKind.PREVIEWER)
    web.stdHtml(
        mw.reviewer.revHtml(),
        css=["css/reviewer.css"],
        js=["js/mathjax.js", "js/vendor/mathjax/tex-chtml-full.js", "js/reviewer.js"],
        context=parent,
    )

    def on_bridge(message: str) -> Any:
        if message.startswith("play:"):
            card = card_of()
            if card is not None:
                play_clicked_audio(message, card)
            return None
        return on_message(message)

    web.set_bridge_command(on_bridge, parent)
    return web


def show_card_side(
    web: Any,
    card: Any,
    *,
    answer: bool,
    typed: Optional[tuple[str, str]] = None,
) -> None:
    """Draw ``card``'s front, or its back, in a :func:`card_webview` as Anki's previewer does.

    The card is rendered afresh (``card_did_render`` runs), its audio plays when its deck plays
    audio by itself, and ``card_will_show`` sees it as ``previewQuestion``/``previewAnswer``.
    The typing box is left out, as the previewer leaves it out; on the back, ``typed``
    (``(expected, given)``) puts Anki's own comparison of a typed answer in its place.
    """
    from aqt import gui_hooks
    from aqt.sound import av_player
    from aqt.theme import theme_manager

    mw = anki_compat.main_window()
    question = card.question(reload=True)
    text = card.answer() if answer else question
    if answer and typed is not None and _TYPE_BOX.search(text):
        compared = f"<div>{mw.col.compare_answer(typed[0], typed[1])}</div>"
        if _ANSWER_RULE in text:
            # As Anki's reviewer does: the rule moves above the comparison, so the scroll
            # to the answer that ``_showAnswer`` makes lands on the comparison.
            text = text.replace(_ANSWER_RULE, "")
            compared = _ANSWER_RULE + compared
        text = _TYPE_BOX.sub(lambda _m: compared, text, count=1)
    text = _TYPE_BOX.sub("", text)
    if card.autoplay():
        web.setPlaybackRequiresGesture(False)
        av_player.play_tags(
            card.answer_av_tags() if answer else card.question_av_tags()
        )
    else:
        web.setPlaybackRequiresGesture(True)
        av_player.stop_and_clear_queue()
    text = mw.prepare_card_text_for_display(text)
    text = gui_hooks.card_will_show(
        text, card, "previewAnswer" if answer else "previewQuestion"
    )
    bodyclass = theme_manager.body_classes_for_card_ord(card.ord)
    if answer:
        web.eval(f"_showAnswer({json.dumps(text)}, {json.dumps(bodyclass)});")
        return
    back = mw.col.media.escape_media_filenames(card.answer())
    web.eval(
        f"_showQuestion({json.dumps(text)}, {json.dumps(back)}, {json.dumps(bodyclass)});"
    )


def read_typed_answer(web: Any, then: Callable[[Optional[str]], None]) -> None:
    """Hand ``then`` what is typed in the card's box in ``web`` (None: the card has none)."""
    web.evalWithCallback(
        "(function () { var b = document.getElementById('typeans');"
        " return b ? b.value : null; })()",
        then,
    )


def stop_card_audio() -> None:
    """Stop a card's audio, and what was queued after it."""
    from aqt.sound import av_player

    av_player.stop_and_clear_queue()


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
    listed: bool = True,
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
        listed: Whether the menu shows it. False keeps only the shortcut: the action belongs to
            the main window, for keys whose list in the menu would be longer than the menu.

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
    if not listed:
        mw.addAction(action)
        return action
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
    mw = anki_compat.main_window()
    if _tools_labels.pop(action, None) is None:
        mw.removeAction(action)
    else:
        mw.form.menuTools.removeAction(action)
    action.setParent(None)
    action.deleteLater()

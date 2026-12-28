"""A key as Qt writes it, as a page hears it (:func:`page_press`), pure."""

from __future__ import annotations

from typing import Optional

#: Qt's names of keys a browser calls otherwise.
_IN_A_PAGE = {
    "Return": "Enter",
    "Backtab": "Tab",
    "Space": " ",
    "Esc": "Escape",
    "Del": "Delete",
    "Ins": "Insert",
    "PgUp": "PageUp",
    "PgDown": "PageDown",
    "Up": "ArrowUp",
    "Down": "ArrowDown",
    "Left": "ArrowLeft",
    "Right": "ArrowRight",
}


def page_press(portable: str) -> Optional[dict[str, object]]:
    """``portable`` ("Ctrl+Return") as the page's ``keydown`` tells it: ``key``, and whether Ctrl / ⌘
    (``command``), ``alt`` and ``shift`` are held. None for ``""`` and for Enter alone, which every
    box knows. Ctrl, ⌘ and Control count as one: Qt names them by platform, a page does not.
    """
    # "Ctrl++" is Ctrl and the plus sign.
    held, _, key = portable.rpartition("+")
    if not key:
        held, key = held.rstrip("+"), "+"
    if not portable:
        return None
    names = set(held.split("+")) if held else set()
    press: dict[str, object] = {
        "key": _IN_A_PAGE.get(key, key),
        "command": bool(names & {"Ctrl", "Meta"}),
        "alt": "Alt" in names,
        "shift": "Shift" in names,
    }
    return None if press["key"] == "Enter" and not names else press

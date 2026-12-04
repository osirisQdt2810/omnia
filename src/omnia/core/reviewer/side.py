"""The two sides of a card in the reviewer, named as the web injector and Anki name them.

``mw.reviewer.state`` reads ``"question"`` or ``"answer"`` while a card is shown, and the web
injector calls its per-side providers by the same words. Every feature that keys anything by
side uses these constants, so there is one vocabulary from the hook to the page.

Pure: no imports beyond the standard library.
"""

from __future__ import annotations

from typing import Any

QUESTION = "question"
ANSWER = "answer"
#: Both sides, question first.
SIDES: tuple[str, ...] = (QUESTION, ANSWER)


def normalize_side(value: Any) -> str:
    """``value`` when it names a side, else :data:`QUESTION`.

    For a side that arrives from outside (a page message): the question side is the safe
    reading, since it is the side that hides the answer.
    """
    return value if value in SIDES else QUESTION

"""A correction as the clippers render it: the one JSON shape both panels and a saved card read.

Pure: no ``aqt``/``anki``. The plugin builds it for every answer it sends a clipper.
"""

from __future__ import annotations

from typing import Any

from omnia.plugins.intelligence.phrase_check.wording.correction import (
    DEFAULT_FIXES_SHOWN,
    Correction,
)


def as_payload(
    correction: Correction, *, shown: int = DEFAULT_FIXES_SHOWN
) -> dict[str, Any]:
    """A correction as the clippers render it.

    The highlighted runs are computed HERE and sent, rather than sending both sentences and
    letting each clipper diff them: two implementations of "which words changed" is two answers
    to a question with one right one, and the web and desktop panels would slowly disagree.

    Every fix travels, and ``shown`` says how many of them a PANEL should list. The list is not
    truncated here on purpose: the same answer is what a saved card is built from, and a card is
    for coming back to — cutting the tail off before it is stored would lose the fixes nobody
    had room for, which are exactly the ones worth a second look.

    Args:
        correction: What the model said.
        shown: How many fixes the panel should list, most important first.
    """
    return {
        "original": correction.original,
        "rewritten": correction.rewritten,
        "mode": correction.mode,
        "already_good": correction.already_good,
        # The phrase was in another language and `rewritten` is its translation.
        "translated": correction.translated,
        "changed": correction.changed,
        # How many of `fixes` a panel should list. A clipper slices; nothing is dropped here.
        "shown": max(1, int(shown)),
        "fixes": [
            {
                "before": fix.before,
                "after": fix.after,
                "why": fix.why,
                "kind": fix.kind,
                "is_deletion": fix.is_deletion,
            }
            for fix in correction.fixes
        ],
        # ``[[text, is_new], …]`` — joined in order it is exactly ``rewritten``, so a panel that
        # renders the runs cannot show a sentence nobody wrote.
        "highlight": [[text, is_new] for text, is_new in correction.highlighted()],
    }
